#!/usr/bin/env python3
"""Shared public archive policy by djultra64."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re

PRIVATE_PARTS = {'analysis', 'local', 'probe-output', 'generated', 'build', '.git', '__pycache__',
                 '.pytest_cache', 'recompdata', 'clayfighter64-data', 'roms', 'chats de codex', '.superpowers'}
ROM_SUFFIXES = {'.z64', '.v64', '.n64', '.c64', '.rom'}
ROM_HEADERS = {bytes.fromhex(x) for x in ('80371240', '37804012', '40123780')}
PAYLOAD_DIRS = ('assets', 'config', 'licenses')
SOURCE_DIRS = ('host', 'include', 'tools', 'tests', 'docs', *PAYLOAD_DIRS)
SOURCE_FILES = ('CMakeLists.txt', 'README.md', 'LICENSE', 'NOTICE', 'CREDITS.md', '.gitignore',
                'recomplauncher.json', 'Jugar.sh', 'probes/feasibility.py', 'probes/native_lookup.c')
PRIVATE_SUFFIXES = {'.bin', '.decoded', '.pcm', '.wav', '.s16le', '.exe', '.dll', '.o', '.a', '.so',
                    '.lib', '.pdb', '.pyc', '.pyo', '.pyd', '.log', '.zip', '.gz', '.xz', '.7z', '.rar',
                    '.tar', '.tgz', '.bz2', '.zst', '.importing', '.appimage', '.tmp'}
TITLE_AUDIO = 'local/audio/title64.s16le'


def private_path(relative):
    parts = Path(relative).parts
    # Authentic notices retain upstream paths such as zstd/build/LICENSE.
    blocked = PRIVATE_PARTS - {'build'} if parts and parts[0] == 'licenses' else PRIVATE_PARTS
    return any(part.casefold() in blocked for part in parts)


def release_version(value):
    if not re.fullmatch(r'[0-9]+\.[0-9]+(?:\.[0-9]+)?(?:-[a-zA-Z0-9.-]+)?', value):
        raise ValueError('Release version must look like 2.2.0 or 2.2.0-rc1.')
    return value


def dependency_record(path, version):
    record = json.loads(path.read_text(encoding='utf-8'))
    if record.get('version') != release_version(version):
        raise ValueError(f'Dependency record does not match {version}: {path}')
    return record


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_archive(path, record, filename):
    inputs = record.get('verification', {}).get('selected_source_and_installer_archives', {})
    expected = inputs.get(filename, {}).get('sha256')
    if not expected:
        raise ValueError(f'Missing SHA-256 for {filename}')
    if sha256(path) != expected.lower():
        raise ValueError(f'SHA-256 mismatch for {filename}: {path}')


def reject_link(path):
    if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()):
        raise ValueError(f'Public archives cannot contain symlinks or junctions: {path}')


def check_public_file(path, relative, *, source=False):
    path, relative = Path(path), Path(relative)
    reject_link(path)
    suffix = relative.suffix.lower()
    if suffix in ROM_SUFFIXES or path.suffix.lower() in ROM_SUFFIXES:
        raise ValueError(f'ROM excluded from public archive: {relative}')
    if (source or relative.parts[0] in PAYLOAD_DIRS) and (
            suffix in PRIVATE_SUFFIXES or re.search(r'\.so(?:\.\d+)+$', relative.name, re.I)):
        raise ValueError(f'Unexpected public payload: {relative}')
    if private_path(relative) and (source or relative.as_posix() != TITLE_AUDIO):
        raise ValueError(f'Private state excluded from public archive: {relative}')
    with path.open('rb') as stream:
        if stream.read(4) in ROM_HEADERS:
            raise ValueError(f'ROM header found in public archive: {relative}')


def walk_error(error):
    raise error


def public_tree(root, name):
    """Inspect directory links before descending, including on Windows."""
    base = root / name
    reject_link(base)
    for parent, dirs, files in os.walk(base, onerror=walk_error):
        parent = Path(parent)
        dirs.sort()
        for item in dirs.copy():
            path = parent / item
            relative = path.relative_to(root)
            reject_link(path)
            if private_path(relative) or relative.parts[:2] == ('docs', 'superpowers'):
                dirs.remove(item)
        for item in sorted(files):
            path = parent / item
            relative = path.relative_to(root)
            reject_link(path)
            if item in {'.DS_Store', 'Thumbs.db', 'AGENTS.md', 'imgui.ini', 'LEEME.txt'}:
                continue
            if relative.as_posix() == 'tools/windows_remote.py':
                continue
            if name not in PAYLOAD_DIRS and path.suffix.lower() in PRIVATE_SUFFIXES:
                continue
            if not path.is_file():
                raise ValueError(f'Expected a regular file: {path}')
            if relative.as_posix() == 'licenses/RT64/src/contrib/zstd/build/LICENSE' and not path.stat().st_size:
                continue
            check_public_file(path, relative, source=True)
            yield path


def source_files(root):
    """Only authored source, public assets, recipes and authentic notices."""
    root = Path(root)
    for name in SOURCE_FILES:
        path = root / name
        reject_link(path.parent)
        reject_link(path)
        if path.is_file():
            check_public_file(path, name, source=True)
            yield path
    for name in SOURCE_DIRS:
        if (root / name).exists():
            yield from public_tree(root, name)


@contextmanager
def exclusive_archive(destination):
    """Remove only the file this writer created if writing or closing fails."""
    stream = destination.open('xb')
    try:
        with stream:
            yield stream
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def write_checksums(output):
    """Refresh sums after packaging either binary/authored or dependency sources."""
    output = Path(output)
    archives = sorted(path for path in output.iterdir()
                      if path.is_file() and path.name.endswith(('.tar.gz', '.zip', '.AppImage')))
    lines = [f'{sha256(path)}  {path.name}\n' for path in archives]
    sums = output / 'SHA256SUMS'
    reject_link(sums)
    sums.write_text(''.join(lines), encoding='utf-8', newline='\n')
