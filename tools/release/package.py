#!/usr/bin/env python3
"""Stage public ClayFighter 64 releases without claiming validation. djultra64."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.release.public_files import (
    PAYLOAD_DIRS, SOURCE_DIRS, SOURCE_FILES, TITLE_AUDIO, check_public_file, dependency_record,
    exclusive_archive, public_tree, reject_link, release_version, sha256, source_files, verify_archive,
    write_checksums,
)

COMMON = (
    'README.md', 'LICENSE', 'NOTICE', 'CREDITS.md', 'recomplauncher.json', TITLE_AUDIO,
    'docs/INSTALL.md', 'docs/BUILD.md', 'docs/TRAINING.md', 'docs/PACKAGING.md',
    'docs/VALIDATION_1.0.md', 'docs/releases/2.0-validation.md',
    'tools/release/import_assets.py', 'tools/release/install_assets_gui.ps1',
    'tools/release/launch.py', 'tools/port_assets.py', 'tools/sc_import_assets.py',
)
ICON = 'assets/branding/clayfighter64-icon.png'
SHELL_HEADER = '''#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export LD_LIBRARY_PATH="$here/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
'''
APP_RUN = SHELL_HEADER + '''case "${1-}" in
  */import_assets.py) shift; exec python3 "$here/tools/release/import_assets.py" "$@" ;;
esac
if [ "${RECOMPLAUNCHER-}" = 1 ]; then exec "$here/clayfighter64" "$@"; fi
if [ -n "${APPIMAGE-}" ]; then
  export CLAY_DATA_ROOT="$(dirname -- "$APPIMAGE")/ClayFighter64-data"
fi
exec python3 "$here/tools/release/launch.py" "$@"
'''


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def windows_inputs(args, problems):
    files = {'clayfighter64.exe': args.windows_binary, 'bin/font-decoder.exe': args.windows_font_decoder}
    seen = set()
    for directory in args.windows_dlls:
        if not directory.is_dir():
            problems.append(f'Missing DLL directory: {directory}')
            continue
        dlls = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == '.dll')
        if not dlls:
            problems.append(f'No DLLs in {directory}')
        for path in dlls:
            if path.name.casefold() in seen:
                problems.append(f'Duplicate Windows DLL: {path}')
            seen.add(path.name.casefold())
            files[path.name] = path
    if not args.windows_dlls:
        problems.append('--windows-dlls DIR (at least one DLL is required)')
    return files


def linux_inputs(args, problems):
    files = {'clayfighter64': args.linux_binary, 'bin/font-decoder': args.linux_font_decoder}
    if args.linux_libs:
        for name in ('libSDL2-2.0.so.0', 'libdbus-1.so.3'):
            files['lib/' + name] = args.linux_libs / name
    else:
        problems.append('--linux-libs DIR (libSDL2-2.0.so.0 and libdbus-1.so.3)')
    if args.sdk_root:
        for name in ('libdxcompiler.so', 'libdxil.so'):
            files['lib/' + name] = args.sdk_root / 'deps/rt64/src/contrib/dxc/lib/x64' / name
    else:
        problems.append('--sdk-root DIR (libdxcompiler.so and libdxil.so)')
    return files


def preflight(args, targets, archives):
    problems = []
    dependencies = ROOT / 'config' / f'dependencies-{args.version}.json'
    common = {name: ROOT / name for name in COMMON}
    notes = f'docs/releases/{args.version}-notes.md'
    common[notes] = ROOT / notes
    if args.validation:
        name = 'docs/releases/' + args.validation.name
        if name in common and args.validation.resolve() != common[name]:
            problems.append(f'Validation report would overwrite {name}')
        common[name] = args.validation

    files = {}
    required = [dependencies, ROOT / 'config/controls.cfg', ROOT / 'config/controller_glyphs.json', ROOT / ICON,
                ROOT / 'assets/kenney-input-prompts-pixel/License.txt']
    directories = list(PAYLOAD_DIRS)
    directories.append('assets/kenney-input-prompts-pixel/Tiles')
    if 'linux' in targets:
        files['linux'] = linux_inputs(args, problems)
        required.extend(ROOT / name for name in (*SOURCE_FILES, 'config/sdk_matches.json'))
        directories.extend(('host', 'tests', 'tools'))
        if args.appimage_tool:
            required.append(args.appimage_tool)
            if args.appimage_tool.is_file() and not os.access(args.appimage_tool, os.X_OK):
                problems.append(f'AppImage tool is not executable: {args.appimage_tool}')
            if args.appimage_runtime:
                required.append(args.appimage_runtime)
    if 'windows' in targets:
        files['windows'] = windows_inputs(args, problems)
        required.append(args.python_embed)

    for group in (common, *files.values()):
        required.extend(group.values())
    for path in dict.fromkeys(required):
        if not path.is_file():
            problems.append(f'Missing file: {path}')
    for name in directories:
        if not (ROOT / name).is_dir():
            problems.append(f'Missing directory: {ROOT / name}')
    for path in (*targets.values(), *archives.values()):
        if path.exists() or path.is_symlink():
            problems.append(f'Refusing to overwrite: {path}')
    if problems:
        raise ValueError('Release preflight failed:\n' + '\n'.join(problems))

    record = dependency_record(dependencies, args.version)
    if 'windows' in targets:
        filename = f"python-{record['windows_python']}-embed-amd64.zip"
        verify_archive(args.python_embed, record, filename)
        with zipfile.ZipFile(args.python_embed) as archive:
            missing = {'python.exe', 'pythonw.exe', 'LICENSE.txt'} - set(archive.namelist())
            if missing:
                raise ValueError(f'Incomplete Python runtime: {sorted(missing)}')

    for name, path in common.items():
        if path != args.validation:
            for parent in Path(name).parents:
                reject_link(ROOT / parent)
        check_public_file(path, name, source=name != TITLE_AUDIO)
    for group in files.values():
        for name, path in group.items():
            check_public_file(path, name)
    # Freeze the reviewed inventory before creating any output in the checkout.
    sources = list(source_files(ROOT)) if 'linux' in targets else []
    payload = sources if 'linux' in targets else (
        path for name in PAYLOAD_DIRS for path in public_tree(ROOT, name)
    )
    for path in payload:
        relative = path.relative_to(ROOT)
        if relative.parts[0] in PAYLOAD_DIRS:
            common[relative.as_posix()] = path
    return common, files, sources


def write_manifest(target, platform, version):
    files = {}
    for path in sorted(target.rglob('*')):
        reject_link(path)
        if path.is_file() and path != target / 'manifest.json':
            relative = path.relative_to(target)
            check_public_file(path, relative)
            files[relative.as_posix()] = {'bytes': path.stat().st_size, 'sha256': sha256(path)}
    manifest = {
        'project': 'ClayFighter 64', 'version': release_version(version), 'author': 'djultra64',
        'platform': platform, 'roms_included': False, 'extracted_game_assets_included': False,
        'requires_both_usa_roms': True, 'portable_settings': 'local/settings',
        'portable_cache': 'local/cache', 'files': files,
    }
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


def public_owner(info):
    info.uid = info.gid = 0
    info.uname = 'djultra64'
    info.gname = ''
    return info


def source_archive(destination, sources):
    name = destination.name.removesuffix('.tar.gz')
    with exclusive_archive(destination) as stream, tarfile.open(fileobj=stream, mode='w:gz') as archive:
        for path in sources:
            relative = path.relative_to(ROOT)
            check_public_file(path, relative, source=True)
            archive.add(path, arcname=name + '/' + relative.as_posix(), filter=public_owner, recursive=False)


def executable(path):
    if os.name != 'nt':
        path.chmod(0o755)


def prepare_linux(linux):
    for name, script in [('Install Assets.sh', 'import_assets.py'), ('Play ClayFighter 64.sh', 'launch.py')]:
        text = SHELL_HEADER + f'exec python3 "$here/tools/release/{script}" "$@"\n'
        (linux / name).write_text(text, encoding='utf-8', newline='\n')
        executable(linux / name)
    (linux / 'ClayFighter64.sh').write_text(APP_RUN, encoding='utf-8', newline='\n')
    for name in ('ClayFighter64.sh', 'clayfighter64', 'bin/font-decoder'):
        executable(linux / name)


def build_appimage(linux, destination, args):
    # The external tool writes only in a private temporary directory. Reserve the final file exclusively.
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        appdir = Path(temp) / 'AppDir'
        shutil.copytree(linux, appdir)
        copy(appdir / 'ClayFighter64.sh', appdir / 'AppRun')
        copy(appdir / ICON, appdir / 'clayfighter64.png')
        (appdir / 'clayfighter64.desktop').write_text(
            '[Desktop Entry]\nType=Application\nName=ClayFighter 64\nExec=AppRun\n'
            'Icon=clayfighter64\nCategories=Game;\nTerminal=false\n', encoding='utf-8')
        write_manifest(appdir, 'Linux x86-64', args.version)
        command = [str(args.appimage_tool.resolve())]
        if args.appimage_runtime:
            command.extend(['--runtime-file', str(args.appimage_runtime.resolve())])
        image = Path(temp) / destination.name
        subprocess.run([*command, str(appdir), str(image)], check=True, env=dict(os.environ, ARCH='x86_64'))
        with exclusive_archive(destination) as dst, image.open('rb') as src:
            shutil.copyfileobj(src, dst)
            executable(destination)


def prepare_windows(windows, runtime):
    with zipfile.ZipFile(runtime) as archive:
        archive.extractall(windows / 'python')
    copy(windows / 'python/LICENSE.txt', windows / 'licenses/Python/LICENSE.txt')
    write_windows_launchers(windows)


def write_windows_launchers(windows):
    for name,script in [('Install Assets.cmd','import_assets.py'),('Play ClayFighter 64.cmd','launch.py')]:
        text='@echo off\r\ncd /d "%~dp0"\r\n"python\\python.exe" "tools\\release\\'+script+'" %*\r\nset "clay_exit=%ERRORLEVEL%"\r\nif not "%clay_exit%"=="0" pause\r\nexit /b %clay_exit%\r\n'
        (windows/name).write_bytes(text.encode())

    for name, script in [('Install Assets.vbs','import_assets.py'), ('Play ClayFighter 64.vbs','launch.py')]:
        text = ('Set shell = CreateObject("WScript.Shell")\r\n'
                'Set files = CreateObject("Scripting.FileSystemObject")\r\n'
                'root = files.GetParentFolderName(WScript.ScriptFullName)\r\n'
                'shell.CurrentDirectory = root\r\n'
                'shell.Run Chr(34) & root & "\\python\\pythonw.exe" & Chr(34) & " " & Chr(34) & root & "\\tools\\release\\'+script+'" & Chr(34), 0, False\r\n')
        (windows/name).write_bytes(text.encode('utf-8'))


def build(args):
    output = (args.output or ROOT / 'local/releases' / args.version).resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError('Release staging must remain inside the game folder.')
    if any(output.is_relative_to(ROOT / name) for name in SOURCE_DIRS):
        raise ValueError('Keep release output outside public source and payload directories.')
    stem = f'clayfighter64-{args.version}'
    targets, archives = {}, {}
    if not args.windows_only:
        targets['linux'] = output / (stem + '-linux-x86_64')
        archives['linux'] = output / (targets['linux'].name + '.tar.gz')
        archives['source'] = output / (stem + '-source.tar.gz')
        if args.appimage_tool:
            archives['appimage'] = output / f'ClayFighter64-{args.version}-x86_64.AppImage'
    if not args.linux_only:
        targets['windows'] = output / (stem + '-windows-x86_64')
        archives['windows'] = output / (targets['windows'].name + '.zip')

    common, files, sources = preflight(args, targets, archives)
    for platform, target in targets.items():
        target.mkdir(parents=True)
        for name, source in (common | files[platform]).items():
            copy(source, target / name)
        if platform == 'linux':
            prepare_linux(target)
        else:
            prepare_windows(target, args.python_embed)
        write_manifest(target, platform.title() + ' x86-64', args.version)

    if 'linux' in targets:
        linux = targets['linux']
        with exclusive_archive(archives['linux']) as stream, tarfile.open(fileobj=stream, mode='w:gz') as archive:
            archive.add(linux, arcname=linux.name, filter=public_owner)
        source_archive(archives['source'], sources)
    if 'windows' in targets:
        windows = targets['windows']
        with (exclusive_archive(archives['windows']) as stream,
              zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, compresslevel=6, strict_timestamps=False) as archive):
            for path in sorted(windows.rglob('*')):
                if path.is_file():
                    archive.write(path, windows.name + '/' + path.relative_to(windows).as_posix())
    if 'appimage' in archives:
        build_appimage(targets['linux'], archives['appimage'], args)
    else:
        print('AppImage skipped (requires Linux packaging and --appimage-tool).')
    write_checksums(output)
    print((output / 'SHA256SUMS').read_text(encoding='utf-8'), end='')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True, type=release_version)
    parser.add_argument('--output', type=Path, help='Default local/releases/VERSION inside the game folder.')
    parser.add_argument('--validation', type=Path, help='Include a completed validation report.')
    platforms = parser.add_mutually_exclusive_group()
    platforms.add_argument('--linux-only', action='store_true', help='Linux and authored sources.')
    platforms.add_argument('--windows-only', action='store_true', help='Windows ZIP only.')
    for option, default in (
        ('linux-binary', ROOT / 'build/claytality64'),
        ('linux-libs', None),
        ('sdk-root', None),
        ('linux-font-decoder', ROOT / 'generated/release-decoder/font-decoder'),
        ('windows-binary', ROOT / 'local/releases/windows/claytality64.exe'),
        ('windows-font-decoder', ROOT / 'local/font-decoder.exe'),
        ('python-embed', ROOT / 'local/python-3.13.9-embed-amd64.zip'),
    ):
        env = 'CLAY_' + option.upper().replace('-', '_')
        parser.add_argument('--' + option, type=Path, default=os.getenv(env) or default, help=f'Fallback: {env}')
    parser.add_argument('--windows-dlls', action='append', type=Path, metavar='DIR',
                        help='Repeat for RT64/SDL and MSVC CRT. Fallback: CLAY_WINDOWS_DLLS (path list).')
    parser.add_argument('--appimage-tool', nargs='?' if os.getenv('CLAY_APPIMAGE_TOOL') else None,
                        type=Path, metavar='PATH', const=os.getenv('CLAY_APPIMAGE_TOOL') or None,
                        help='Enable AppImage. A bare flag uses CLAY_APPIMAGE_TOOL.')
    parser.add_argument('--appimage-runtime', type=Path, metavar='PATH',
                        help='Optional runtime file. Fallback: CLAY_APPIMAGE_RUNTIME.')
    args = parser.parse_args()
    if args.windows_dlls is None:
        args.windows_dlls = [Path(p) for p in os.getenv('CLAY_WINDOWS_DLLS', '').split(os.pathsep) if p]
    if args.windows_only and args.appimage_tool:
        parser.error('--appimage-tool requires a Linux package.')
    if args.appimage_runtime and not args.appimage_tool:
        parser.error('--appimage-runtime requires --appimage-tool.')
    if args.appimage_tool and not args.appimage_runtime and os.getenv('CLAY_APPIMAGE_RUNTIME'):
        args.appimage_runtime = Path(os.environ['CLAY_APPIMAGE_RUNTIME'])
    try:
        build(args)
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
