#!/usr/bin/env python3
"""Launch a ClayFighter 64 installation. djultra64."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if os.environ.get('RECOMPLAUNCHER_DATA') or os.environ.get('CLAY_DATA_ROOT'):
    sys.dont_write_bytecode = True

from tools.release.import_assets import (data_layout, main as install_main, one_line,
                                         report_failure, verified_outputs, windows_message)


def main():
    arguments = sys.argv[1:]
    launcher = os.environ.get('RECOMPLAUNCHER') == '1'
    windowed = os.name == 'nt' and Path(sys.executable).name.lower() == 'pythonw.exe'
    graphical = windowed and not launcher
    asset_args = []
    env = None
    if '--help' not in arguments:
        try:
            layout = data_layout(ROOT)
            ready = verified_outputs(layout)
        except (OSError, ValueError, RuntimeError) as error:
            if launcher:
                print(one_line(error), file=sys.stderr)
                return 74
            return report_failure(error, graphical)
        if not ready:
            if launcher:
                print('Game data is missing or damaged. Run Easy Setup with both USA ROMs.', file=sys.stderr)
                return 74
            print('ClayFighter 64 needs BOTH USA ROMs to install its fused roster.')
            code = install_main([])
            if code:
                return code
        if layout.external:
            # Preserve the resolved directory across cwd changes. On Windows let the
            # host read the wide environment directly instead of using narrow argv.
            env = os.environ.copy()
            env[layout.variable] = str(layout.data)
            if os.name != 'nt':
                asset_args = ['--rom', str(layout.base), '--sc-assets', str(layout.roster)]
        else:
            asset_args = ['--rom', layout.base.relative_to(ROOT).as_posix(),
                          '--sc-assets', layout.roster.relative_to(ROOT).as_posix()]

    binary = ROOT / ('clayfighter64.exe' if os.name == 'nt' else 'clayfighter64')
    try:
        code = subprocess.call([str(binary), *asset_args, *arguments], cwd=ROOT, env=env,
                               creationflags=0x08000000 if windowed else 0)
        if graphical and code:
            windows_message(f'ClayFighter 64 could not start (error {code}).', True)
        return code
    except OSError as error:
        message = f'ClayFighter 64 could not start: {one_line(error)}'
        if graphical:
            windows_message(message, True)
        else:
            print(message, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
