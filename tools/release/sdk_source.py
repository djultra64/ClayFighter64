#!/usr/bin/env python3
"""Archive prepared third-party sources and recipes for an explicit version. djultra64."""
import argparse
import os
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.release.public_files import (
    ROM_SUFFIXES, dependency_record, exclusive_archive, public_tree, reject_link, release_version,
    verify_archive, write_checksums,
)


def clean(info):
    # Upstream analysis/ packages and build/cmake directories contain required source recipes.
    path = Path(info.name)
    if any(part in ('.git', '__pycache__', 'CMakeFiles') for part in path.parts):
        return None
    if path.name == 'CMakeCache.txt' or info.issym() or info.islnk() or path.suffix.lower() in ROM_SUFFIXES:
        return None
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    return info


def shared_sources(record, directory, problems):
    linux = record['linux_shared']
    dbus = linux['dbus']
    names = (
        f"SDL2-{linux['SDL2']}.tar.gz",
        f"SDL2-{record['windows_shared']['SDL2']}.tar.gz",
        f'dbus-{dbus}.tar.xz',
    )
    sources = []
    for name in dict.fromkeys(names):
        if Path(name).name != name:
            raise ValueError(f'Invalid dependency filename: {name}')
        path = directory / name
        if not path.is_file():
            problems.append(f'Missing matching dependency source: {path}')
            continue
        try:
            reject_link(path)
            verify_archive(path, record, name)
        except ValueError as error:
            problems.append(str(error))
        sources.append(path)
    return sources


def build(version, sdk, source_dir, output=None, dependencies=None):
    version = release_version(version)
    output = (output or ROOT / 'local/releases' / version / f'clayfighter64-{version}-sdk-source.tar.gz')
    output = output.parent.resolve() / output.name
    if not output.is_relative_to(ROOT):
        raise ValueError('SDK staging must remain inside the game folder.')
    dependencies = dependencies or ROOT / 'config' / f'dependencies-{version}.json'
    problems = []
    if output.exists() or output.is_symlink():
        problems.append(f'Refusing to overwrite SDK archive: {output}')
    trees = [sdk / 'deps' / name for name in ('N64ModernRuntime', 'N64Recomp', 'rt64', 'spimdisasm')]
    for directory in (*trees, ROOT / 'licenses'):
        if not directory.is_dir():
            problems.append(f'Missing directory: {directory}')
    patch = sdk / 'RT64-SOURCE-PATCH.json'
    for path in (patch, dependencies):
        if not path.is_file():
            problems.append(f'Missing file: {path}')
    sources = []
    if dependencies.is_file():
        record = dependency_record(dependencies, version)
        sources = shared_sources(record, source_dir, problems)
    if problems:
        raise ValueError('SDK preflight failed:\n' + '\n'.join(problems))

    for path in (*trees, dependencies, patch):
        reject_link(path)
    notices = list(public_tree(ROOT, 'licenses'))
    output.parent.mkdir(parents=True, exist_ok=True)
    with exclusive_archive(output) as stream, tarfile.open(fileobj=stream, mode='w:gz') as archive:
        for source in trees:
            archive.add(source, arcname='sdk/deps/' + source.name, filter=clean)
        archive.add(patch, arcname='sdk/RT64-SOURCE-PATCH.json', filter=clean)
        archive.add(dependencies, arcname=f'sdk/dependencies-{version}.json', filter=clean)
        for notice in notices:
            archive.add(notice, arcname='sdk/' + notice.relative_to(ROOT).as_posix(), filter=clean)
        for source in sources:
            archive.add(source, arcname='sdk/shared-source/' + source.name, filter=clean)
    write_checksums(output.parent)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True, type=release_version)
    parser.add_argument('--sdk-root', type=Path, default=os.getenv('CLAY_SDK_ROOT') or None,
                        required=not os.getenv('CLAY_SDK_ROOT'), help='Prepared SDK (default CLAY_SDK_ROOT).')
    parser.add_argument('--source-dir', type=Path, default=os.getenv('CLAY_SOURCE_DIR') or ROOT / 'local',
                        help='Shared source archive cache (CLAY_SOURCE_DIR or local/).')
    parser.add_argument('--output', type=Path, help='New archive path inside the game folder.')
    parser.add_argument('--dependencies', type=Path, help='Exact dependency record for the selected version.')
    args = parser.parse_args()
    try:
        archive = build(args.version, args.sdk_root, args.source_dir, args.output, args.dependencies)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    print(archive, archive.stat().st_size)
