#!/usr/bin/env python3
"""ClayFighter 64 two-ROM installer and launcher preparation. Work by djultra64."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

try:
    from lzma import LZMAError
except ImportError:  # zipfile reports unsupported compression on minimal Python builds.
    LZMAError = RuntimeError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
BASE_SHA = '357f26c6cd72559c5c05e8c2df46369624630dbcb1c02b3b6f3338f6ac79af07'
SC_SHA = '9ccebc317b7ee892be3bdc0d1c8ae46687995908ed51ebd58d6855e5e25abd7f'
ROM_SUFFIXES = ('.z64', '.v64', '.n64', '.c64', '.c')
MAX_ROM_SIZE = 32 * 1024 * 1024
SCHEMA = 2
ASSET_SHA = '26ccae86b452d4bacadf429e0b241751aeef58a41d676e7d6173974414dafd7d'
BIO_SHA = 'd7f85d9be2dd4614923c1c0af0e6b3b27170f02e715edbebca2d4e4e7627bae3'
REQUIRED = ('ClayFighter 64 is a fusion of ClayFighter 63 1/3 and Sculptor\'s Cut.\n'
            'Installation requires BOTH of your own USA ROMs:\n'
            '  1. ClayFighter 63 1/3 (USA)\n'
            '  2. ClayFighter: Sculptor\'s Cut (USA)\n'
            'Supported formats: .z64, .v64, .n64, .c64, .c, or ZIP containing exactly one ROM.\n'
            'No ROMs or extracted original game assets are included or downloaded.')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def portable_path(root, relative):
    root = Path(root).resolve()
    destination = root / relative
    if (not destination.resolve().is_relative_to(root) or
            (destination != root and not destination.parent.resolve().is_relative_to(root))):
        raise ValueError('Imported files must remain inside the game folder.')
    return destination


@dataclass(frozen=True)
class DataLayout:
    root: Path
    data: Path
    base: Path
    roster: Path
    bios: Path
    manifest: Path
    sculptor: Path | None = None
    variable: str | None = None

    @property
    def external(self):
        return self.variable is not None


def data_layout(root):
    root = Path(root).resolve()
    for variable in ('RECOMPLAUNCHER_DATA', 'CLAY_DATA_ROOT'):
        external = os.environ.get(variable)
        if not external:
            continue
        data = Path(external).resolve()
        return DataLayout(root, data,
                          portable_path(data, 'imported/base.z64'),
                          portable_path(data, 'imported/asset-image-roster.z64'),
                          portable_path(data, 'imported/bios.bin'),
                          portable_path(data, 'imported/manifest.json'),
                          portable_path(data, 'imported/sculptor.z64'), variable)
    # Existing portable installs may link to assets on another drive.
    # Enforce containment when writing, so Play and --check can still read them.
    return DataLayout(root, root,
                      root / 'probe-output/base.z64',
                      root / 'local/sc_roster/asset-image-roster.z64',
                      root / 'local/sc_bios/bios.bin',
                      root / 'local/import-manifest.json')


def read_zip_rom(path):
    try:
        with zipfile.ZipFile(path) as archive:
            entries = [i for i in archive.infolist() if not i.is_dir() and
                       Path(i.filename).suffix.lower() in ROM_SUFFIXES]
            if len(entries) != 1:
                raise ValueError(f'{path.name}: ZIP must contain exactly one supported ROM.')
            entry = entries[0]
            if entry.file_size > MAX_ROM_SIZE:
                raise ValueError('ROM is too large for a supported USA revision.')
            if entry.flag_bits & 1:
                raise ValueError(f'{path.name}: choose an unencrypted ZIP or raw ROM.')
            with archive.open(entry) as stream:
                data = stream.read(entry.file_size + 1)
            if len(data) != entry.file_size:
                raise zipfile.BadZipFile('Incorrect ROM entry size.')
            return data
    except (zipfile.BadZipFile, RuntimeError, EOFError, struct.error, UnicodeError,
            zlib.error, LZMAError, OSError) as error:
        raise ValueError(f'{path.name}: unreadable or unsupported ZIP. '
                         'Choose an unencrypted ZIP or raw ROM.') from error


def load_rom(path):
    path = Path(path)
    metadata = path.stat()
    if not stat.S_ISREG(metadata.st_mode):
        raise ValueError(f'{path.name}: choose a regular ROM file.')
    if path.suffix.lower() == '.zip':
        data = read_zip_rom(path)
    else:
        if metadata.st_size > MAX_ROM_SIZE:
            raise ValueError('ROM is too large for a supported USA revision.')
        with path.open('rb') as stream:
            data = stream.read(metadata.st_size + 1)
        if len(data) != metadata.st_size:
            raise ValueError(f'{path.name}: ROM size changed while reading.')
    if len(data) < 4 or len(data) % 4:
        raise ValueError('Invalid N64 ROM size or header.')
    if data[:4] == bytes.fromhex('37804012'):
        data = bytes(v for pair in zip(data[1::2], data[0::2]) for v in pair)
    elif data[:4] == bytes.fromhex('40123780'):
        normalized = bytearray(len(data))
        for byte in range(4):
            normalized[byte::4] = data[3-byte::4]
        data = bytes(normalized)
    if data[:4] != bytes.fromhex('80371240'):
        raise ValueError('Invalid N64 ROM header; select your own supported USA ROM.')
    return data

def rom_directories(root):
    root = Path(root)
    directories, parents = [root], [root, root.parent]
    appimage = os.environ.get('APPIMAGE')
    if appimage:
        # The AppImage mount is read-only. Look first where the user can put files.
        beside = Path(appimage).absolute().parent
        directories = [beside, data_layout(root).data, root]
        parents.insert(0, beside)
    for parent in parents:
        try:
            directories.extend(p for p in parent.iterdir() if p.is_dir() and p.name.casefold() == 'roms')
        except OSError:
            continue
    return list(dict.fromkeys(directories))


def discover_roms(root):
    """Find supported ROMs in the installation and adjacent ROMs folders."""
    found = {}
    for directory in rom_directories(root):
        try:
            candidates = [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in (*ROM_SUFFIXES, '.zip')]
        except OSError:
            continue
        # Prefer likely filenames, but accept any file verified by its content.
        candidates.sort(key=lambda p: ('clay' not in p.stem.casefold(), p.name.casefold()))
        for path in candidates:
            try:
                digest = sha(load_rom(path))
            except (OSError, ValueError):
                continue
            if digest in (BASE_SHA, SC_SHA):
                found.setdefault(digest, path)
            if len(found) == 2:
                return found
    return found


def linux_dialog(found):
    """Select missing ROMs with the desktop's native file picker."""
    zenity = shutil.which('zenity')
    kdialog = shutil.which('kdialog')
    if not zenity and not kdialog:
        return None
    paths = []
    for digest, label in ((BASE_SHA, 'ClayFighter 63 1/3 (USA)'),
                          (SC_SHA, "ClayFighter: Sculptor's Cut (USA)")):
        if digest in found:
            paths.append(found[digest])
            continue
        title = 'Select ' + label + ' ROM'
        if zenity:
            command = [zenity, '--file-selection', '--title=' + title,
                       '--file-filter=N64 ROMs and ZIP archives | *.z64 *.v64 *.n64 *.c64 *.c *.zip *.Z64 *.V64 *.N64 *.C64 *.C *.ZIP',
                       '--file-filter=All files | *']
        else:
            command = [kdialog, '--title', title, '--getopenfilename', '.',
                       'N64 ROMs and ZIP archives (*.z64 *.v64 *.n64 *.c64 *.c *.zip *.Z64 *.V64 *.N64 *.C64 *.C *.ZIP)']
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or not result.stdout.strip():
            return []
        paths.append(Path(result.stdout.rstrip('\r\n')))
    return paths


def windows_dialog(found):
    script = ROOT / 'tools/release/install_assets_gui.ps1'
    env = os.environ.copy()
    env['CLAY_BASE_ROM'] = str(found.get(BASE_SHA, ''))
    env['CLAY_SC_ROM'] = str(found.get(SC_SHA, ''))
    result = subprocess.run(['powershell.exe', '-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass',
                             '-File', str(script)], env=env, capture_output=True, encoding='utf-8', check=True,
                            creationflags=0x08000000)
    try:
        selected = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ValueError('The ROM selection dialog returned an invalid response.') from error
    if selected == []:
        return []
    if (not isinstance(selected, list) or len(selected) != 2 or
            not all(isinstance(p, str) and p.strip() for p in selected)):
        raise ValueError('The ROM selection dialog did not return both paths.')
    return [Path(p) for p in selected]


def windows_message(message, error=False):
    env = os.environ.copy()
    env['CLAY_INSTALL_MESSAGE'] = message
    env['CLAY_INSTALL_ICON'] = 'Error' if error else 'Information'
    try:
        subprocess.run(['powershell.exe', '-NoProfile', '-STA', '-Command',
                        '$ErrorActionPreference="Stop"; Add-Type -AssemblyName System.Windows.Forms; '
                        '[System.Windows.Forms.MessageBox]::Show($env:CLAY_INSTALL_MESSAGE, '
                        '"ClayFighter 64", "OK", $env:CLAY_INSTALL_ICON) | Out-Null'],
                       env=env, check=True, creationflags=0x08000000)
    except (OSError, subprocess.SubprocessError):
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, 'ClayFighter 64', 0x10 if error else 0x40)


def linux_display():
    return bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'))


def linux_message(text):
    """Show a message with the game's own SDL, without any desktop dialog tool."""
    if not linux_display():
        return False
    env = os.environ.copy()
    env['LD_LIBRARY_PATH'] = os.pathsep.join(filter(None, (str(ROOT / 'lib'), env.get('LD_LIBRARY_PATH'))))
    commands = [[str(ROOT / 'clayfighter64'), '--message-box', 'ClayFighter 64', text]]
    # SDL's X11 box needs fonts that a bare X server may lack; xmessage does not.
    xmessage = shutil.which('xmessage')
    if xmessage:
        commands.append([xmessage, '-center', '-title', 'ClayFighter 64', text])
    for command in commands:
        try:
            if subprocess.run(command, env=env).returncode == 0:
                return True
        except (OSError, subprocess.SubprocessError):
            pass
    return False


def linux_unattended():
    """True when started from a desktop, with no terminal to answer questions."""
    return (os.name != 'nt' and os.environ.get('RECOMPLAUNCHER') != '1' and
            (sys.stdin is None or sys.stdin.closed or not sys.stdin.isatty()))


def report_missing_roms(root, found):
    directories = rom_directories(root)
    folder = next((p for p in directories if os.access(p, os.W_OK)), directories[0])
    missing = ' and '.join(title for digest, title in ((BASE_SHA, 'ClayFighter 63 1/3'),
                                                       (SC_SHA, "ClayFighter: Sculptor's Cut"))
                           if digest not in found)
    message = ('ClayFighter 64 needs both of your own USA ROMs to set up: '
               "ClayFighter 63 1/3 and ClayFighter: Sculptor's Cut.\n\n"
               f'Not found yet: {missing}. Only unmodified USA versions are accepted.\n\n'
               f'Put both ROM files (or ZIPs) in {folder}, then start ClayFighter 64 again.\n\n'
               'You can also install zenity or kdialog to choose the files in a window, '
               'or run this program from a terminal.')
    if sys.stderr is not None:
        print(message, file=sys.stderr)
    linux_message(message)
    return 1


def one_line(error):
    return ' '.join(str(error).splitlines()).strip() or f'Asset preparation failed ({type(error).__name__}).'


def prepare_reason(error):
    if isinstance(error, subprocess.SubprocessError):
        return 'The font decoder could not run.'
    if isinstance(error, OSError):
        return one_line(error.strerror or 'Could not access the game files.')
    return one_line(error)


def report_failure(error, graphical):
    message = f'Installation failed: {one_line(error)}'
    if sys.stderr is not None:
        print(message, file=sys.stderr)
    if graphical:
        if os.name == 'nt':
            windows_message(message, True)
        else:
            linux_message(message)
    return 1


def build_bios(base, donor, font):
    u32 = lambda o: struct.unpack_from('>I', font, o)[0]
    chars = font[u32(0)-12:].split(b'\\', 1)[0].decode('ascii')
    width = {c: struct.unpack_from('>H', font, u32(i*8)-12+6)[0]
             for i, c in enumerate(chars, 1)}
    width[' '] = sum(width.values()) // len(width)
    advance = lambda text: sum(width[c.upper()] for c in text)
    if abs(struct.unpack_from('>f', base, 0xF2E14)[0] + .7) >= 1e-6:
        raise ValueError('Unsupported native biography scale.')
    entries = []
    for ident, offset in [(6,0xCA730), (11,0xCA0F0), (12,0xC9F68), (16,0xC9900)]:
        text = donor[offset:donor.index(0, offset)].decode('ascii')
        lines = []
        for paragraph in re.split(r'\r\n\s*\r\n', text.strip()):
            if lines: lines.append('')
            line = ''
            for word in paragraph.split():
                candidate = (line + ' ' + word).strip()
                if len(candidate) > 23 or advance(candidate) > 252:
                    if not line: raise ValueError('Biography word exceeds native line width.')
                    lines.append(line); line = word
                else: line = candidate
            if line: lines.append(line)
        if ' '.join(text.split()) != ' '.join(' '.join(lines).split()):
            raise ValueError('Biography extraction changed the word sequence.')
        payload = b''.join(s.encode('ascii') + b'\0' for s in lines)
        entries.append(struct.pack('<III', ident, len(lines), len(payload)) + payload)
    return b'CFB1' + b''.join(entries)

def build_roster(base, donor):
    from tools.port_assets import build
    image, _ = build(base, donor)
    if sha(image) != ASSET_SHA:
        raise ValueError('Extracted asset verification failed.')
    return image


def extract_bios(layout, base, donor, headless):
    decoder = layout.root / 'bin' / ('font-decoder.exe' if os.name == 'nt' else 'font-decoder')
    work_root = None
    if not layout.external:
        work_root = portable_path(layout.root, 'local/import-work')
        work_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='clayfighter64-import-', dir=work_root) as work:
        work = Path(work)
        (work/'base.z64').write_bytes(base)
        (work/'packet.bin').write_bytes(base[0xB68EEC:0xB68EEC+0x2B9B])
        subprocess.run([str(decoder), 'base.z64', 'packet.bin', 'font.bin'],
                       cwd=work, check=True, timeout=30,
                       stdout=subprocess.DEVNULL if headless else None,
                       creationflags=0x08000000 if os.name == 'nt' else 0)
        bios = build_bios(base, donor, (work/'font.bin').read_bytes())
    if sha(bios) != BIO_SHA:
        raise ValueError('Extracted biography verification failed.')
    return bios


def expected_files(layout, headless):
    """Map each output to its SHA-256 and inclusive size bounds."""
    files = {layout.base: (BASE_SHA, 12582912, 12582912),
             layout.roster: (ASSET_SHA, 15439696, 15439696),
             layout.bios: (BIO_SHA, 4, 0x4000)}
    if headless and layout.external:
        files[layout.sculptor] = (SC_SHA, 16777216, 16777216)
    return files


def import_manifest(layout, files):
    return {'project': 'ClayFighter 64', 'asset_schema': SCHEMA if layout.external else 1,
            'author': 'djultra64',
            'files': {path.relative_to(layout.data).as_posix(): digest
                      for path, (digest, _, _) in files.items()}}


def partial_path(path):
    return path.with_name(path.name + '.importing')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = partial_path(path)
    temp.unlink(missing_ok=True)
    with temp.open('xb') as stream:
        stream.write(data)
    temp.replace(path)


def build_and_save(layout, base, donor, *, headless=False):
    files = expected_files(layout, headless)
    for path in (*files, layout.manifest):
        portable_path(layout.data, path.relative_to(layout.data))
    if headless or layout.external:
        layout.manifest.unlink(missing_ok=True)
    if headless:
        print('progress 0.3 Building the roster')
    image = build_roster(base, donor)
    if headless:
        print('progress 0.7 Extracting biographies')
    bios = extract_bios(layout, base, donor, headless)
    if headless:
        print('progress 0.9 Saving')
    atomic_write(layout.base, base)
    atomic_write(layout.roster, image)
    atomic_write(layout.bios, bios)
    if headless and layout.external:
        atomic_write(layout.sculptor, donor)
    manifest = import_manifest(layout, files)
    text = json.dumps(manifest, indent=2) + '\n'
    atomic_write(layout.manifest, text.replace('\n', os.linesep).encode('utf-8'))


def install(root, paths):
    images = {}
    for path in paths:
        data = load_rom(path)
        digest = sha(data)
        if digest not in (BASE_SHA, SC_SHA):
            raise ValueError(f'Unsupported ROM: {Path(path).name}. Expected the exact USA revision; patched ROMs are not supported.')
        images[digest] = data
    if BASE_SHA not in images or SC_SHA not in images:
        raise ValueError('Both different USA ROMs are required: ClayFighter 63 1/3 AND Sculptor\'s Cut.')
    layout = data_layout(root)
    build_and_save(layout, images[BASE_SHA], images[SC_SHA])
    if not layout.external:
        create_shortcut(layout.root)
    print('Both USA ROMs verified. Characters, portraits and biographies extracted locally.\nInstallation complete. You can now run Play ClayFighter 64.')

def create_shortcut(root):
    """Create a local launcher with the supplied square artwork."""
    try:
        if os.name == 'nt':
            portable_path(root, 'ClayFighter 64.lnk')
            env = os.environ.copy(); env['CLAY_RELEASE_ROOT'] = str(root)
            script = "$r=$env:CLAY_RELEASE_ROOT;$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $r 'ClayFighter 64.lnk'));$s.TargetPath=(Join-Path $r 'Play ClayFighter 64.vbs');$s.WorkingDirectory=$r;$s.IconLocation=(Join-Path $r 'assets\\branding\\clayfighter64.ico');$s.Save()"
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script], env=env, check=True, timeout=15, creationflags=0x08000000)
        else:
            # Desktop-entry escaping is separate from shell quoting.
            escaped = str(root/'Play ClayFighter 64.sh').replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$')
            desktop = portable_path(root, 'ClayFighter 64.desktop')
            desktop.write_text('[Desktop Entry]\nType=Application\nName=ClayFighter 64\nExec="'+escaped+'"\nIcon='+str(root/'assets/branding/clayfighter64-icon.png')+'\nTerminal=true\nCategories=Game;\n')
            desktop.chmod(0o755)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Local shortcut unavailable: {error}. Use the Play launcher directly.')


def verified_outputs(layout, *, headless=False):
    """Play needs the three runtime files. Prepare also checks the copy and manifest."""
    files = expected_files(layout, headless)
    try:
        for path, (digest, minimum, maximum) in files.items():
            metadata = path.stat()
            if not stat.S_ISREG(metadata.st_mode) or not minimum <= metadata.st_size <= maximum:
                return False
            actual = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    actual.update(chunk)
            if actual.hexdigest() != digest:
                return False
        if headless:
            path = layout.manifest
            metadata = path.stat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > 16384:
                return False
            try:
                saved = json.loads(path.read_text(encoding='utf-8'))
            except (ValueError, RecursionError):
                return False
            if saved != import_manifest(layout, files):
                return False
    except FileNotFoundError:
        return False
    except OSError as error:
        if headless:
            raise
        name = path.relative_to(layout.data).as_posix()
        raise OSError(f'Cannot read {name}: {error.strerror or error}') from error
    return True


def installed(root):
    return verified_outputs(data_layout(root))


def clean_partials(layout):
    if layout.external:
        imported = layout.manifest.parent
        imported.mkdir(parents=True, exist_ok=True)
        for partial in imported.glob('*.importing'):
            if partial.is_symlink() or partial.is_file():
                partial.unlink(missing_ok=True)
    else:
        # Portable folders are shared with other tools. Only remove our own leftovers.
        for path in (layout.base, layout.roster, layout.bios, layout.manifest):
            if path.parent.resolve().is_relative_to(layout.root):
                partial_path(path).unlink(missing_ok=True)


def prepare(args):
    layout = data_layout(args.root)
    clean_partials(layout)
    if verified_outputs(layout, headless=True):
        print('progress 1 Already built')
        return 0

    print('progress 0.05 Checking your ROMs')
    images = {}
    for ident, given, kept, digest, other, title in (
            ('game', args.game, layout.base, BASE_SHA, SC_SHA, 'ClayFighter 63 1/3 (USA)'),
            ('sculptor', args.sculptor, layout.sculptor, SC_SHA, BASE_SHA, "Sculptor's Cut (USA)")):
        try:
            if not given and (kept is None or not kept.is_file()):
                raise ValueError(f'Choose your {title} ROM.')
            data = load_rom(given or kept)
            found = sha(data)
            if found == other:
                raise ValueError(f'That is the other game. Choose {title} here.')
            if found != digest:
                raise ValueError(f'This is not the unmodified {title} ROM.')
        except (OSError, ValueError) as error:
            print(f'wrong-input {ident} {prepare_reason(error)}')
            return 2
        images[ident] = data
    build_and_save(layout, images['game'], images['sculptor'], headless=True)
    print('progress 1 Ready')
    return 0


class PrepareParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally writes usage to stderr and reserves exit 2 for syntax.
        raise ValueError(message)


def prepare_main(argv):
    sys.dont_write_bytecode = True
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    try:
        parser = PrepareParser(add_help=False, allow_abbrev=False)
        parser.add_argument('--prepare', action='store_true')
        parser.add_argument('--root', type=Path, default=ROOT)
        parser.add_argument('--game')
        parser.add_argument('--sculptor')
        return prepare(parser.parse_args(argv))
    except Exception as error:
        # This is the process boundary. Even unexpected build failures need a final reason.
        print(prepare_reason(error))
        return 1


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if '--prepare' in argv:
        return prepare_main(argv)
    parser = argparse.ArgumentParser(description=REQUIRED, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('roms', nargs='*', type=Path, help='Paths to BOTH supported USA ROMs (either order).')
    parser.add_argument('--root', type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument('--check', action='store_true', help='Verify previously imported local data.')
    args = parser.parse_args(argv)
    unattended = linux_unattended()
    graphical = (os.name == 'nt' or unattended) and not args.check and not args.roms
    try:
        ready = installed(args.root) if args.check or not args.roms else False
    except (OSError, ValueError, RuntimeError) as error:
        return report_failure(error, graphical)
    if args.check: return 0 if ready else 1
    print(REQUIRED + '\n')
    paths = args.roms
    if not paths:
        if ready:
            print('Local assets already verified. Run Play ClayFighter 64 to start.')
            if os.name == 'nt': windows_message('Local assets are already installed and verified.')
            return 0
        try:
            found = discover_roms(args.root)
            if len(found) == 2:
                paths = [found[BASE_SHA], found[SC_SHA]]
            elif os.name == 'nt':
                paths = windows_dialog(found)
            else:
                paths = linux_dialog(found) if linux_display() else None
                if paths is None and unattended and (sys.stdin is None or sys.stdin.closed):
                    return report_missing_roms(args.root, found)
                if paths is None:
                    paths = []
                    try:
                        for digest, label in ((BASE_SHA, 'Path to ClayFighter 63 1/3 USA ROM: '),
                                              (SC_SHA, "Path to Sculptor's Cut USA ROM: ")):
                            paths.append(found[digest] if digest in found else Path(input(label).strip().strip('"')))
                    except EOFError:
                        # Scripts may pipe both paths. A desktop start has nothing to read.
                        if not unattended:
                            raise
                        return report_missing_roms(args.root, found)
        except (EOFError, KeyboardInterrupt):
            print('\nInstallation cancelled. BOTH ROMs are required.', file=sys.stderr); return 1
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            return report_failure(error, graphical)
        if not paths:
            print('Installation cancelled.', file=sys.stderr)
            return 1
    try:
        if len(paths) != 2: raise ValueError('Provide exactly two ROM paths: 63 1/3 USA AND Sculptor\'s Cut USA.')
        install(args.root.resolve(), paths)
    except Exception as error:
        return report_failure(error, graphical)
    if graphical and os.name == 'nt': windows_message('Installation complete. You can now run Play ClayFighter 64.')
    return 0

if __name__ == '__main__': sys.exit(main())
