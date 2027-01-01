# ClayFighter 64 2.2.4 installation

Project work by **djultra64**.

## Both USA ROMs are required

ClayFighter 64 combines the 63⅓ gameplay foundation with the four additional Sculptor's Cut characters. Installation therefore requires **both different games**, not two copies of one game. The installer does not obtain ROMs for you.

| Input | SHA-256 after normalization to big-endian z64 |
| --- | --- |
| ClayFighter 63⅓ (USA) | `357f26c6cd72559c5c05e8c2df46369624630dbcb1c02b3b6f3338f6ac79af07` |
| ClayFighter: Sculptor's Cut (USA) | `9ccebc317b7ee892be3bdc0d1c8ae46687995908ed51ebd58d6855e5e25abd7f` |

Other regions, revisions, translations, and modified ROMs are unsupported. `.z64`, byte-swapped `.v64`, word-swapped `.n64`, `.c64`, `.c`, and unencrypted ZIP archives containing exactly one ROM are supported. Paths may contain spaces. ROM identity is checked before any persistent game data is written.

## RecompLauncher

Open **Easy Setup** in [RecompLauncher](https://recomplauncher.com) and select **ClayFighter 63⅓** first, then **Sculptor’s Cut** in the second field. Choose the two unmodified USA ROMs or two separate unencrypted ZIP files, each containing one ROM. If an older launcher hides ZIP files, extract each archive and select the ROM inside. After setup, **Play** opens ClayFighter 64 directly without a second launcher window. Setup keeps private normalized copies of both games in `recompdata/imported/`. Use Easy Setup again if the launcher reports missing or damaged data. A previous standalone installation remains separate and is never migrated automatically.

The launcher supplies `RECOMPLAUNCHER_DATA`. Under that folder, `settings/` holds preferences, `logs/clayfighter64.log` records diagnostics, and `cache/` holds rebuildable graphics data. Preserve `recompdata/` when moving or updating the installation.

In the launcher, adjust display, sound and P1 keyboard settings. **Fight Screen** controls the health, super and stun meters and the character picture. **Button Prompts** follows the active device automatically or lets you choose Xbox, PlayStation or Nintendo Switch. Use the in-game remap screen for controllers and P2.

## Linux

Extract `clayfighter64-2.2.4-linux-x86_64.tar.gz` and open a terminal in its folder:

```sh
./'Install Assets.sh'
./'Play ClayFighter 64.sh'
```

The installer searches the game folder and `ROMs` folders inside or beside it. If a ROM is missing, Zenity or KDialog opens a graphical file selector when available; otherwise, enter the missing path in the terminal.

You can provide both paths directly, in either order:

```sh
./'Install Assets.sh' '/path/to/63-third.zip' '/path/to/sculptors-cut.z64'
```

Use x86-64 Linux with glibc 2.35+, a GCC 12-compatible libstdc++, libgcc, zlib, X11 or XWayland, Vulkan 1.2 drivers and standard desktop and audio libraries. Installation and the launch scripts require Python 3.10+. SDL 2.32.10, D-Bus 1.16.2 and DXC are bundled.

If available, save `ClayFighter64-2.2.4-x86_64.AppImage` in a writable folder. Put both ROMs beside it, or in a `ROMs` folder there, and it finds them on the first start. Otherwise it opens Zenity or KDialog if available. Without either, run it from a terminal to enter the ROM paths.

```sh
chmod +x ClayFighter64-2.2.4-x86_64.AppImage
./ClayFighter64-2.2.4-x86_64.AppImage
```

Standalone AppImage installs use `ClayFighter64-data/` beside the image. Keep that folder when replacing the image. The tarball works independently if your system cannot mount AppImages.

## Windows

Extract `clayfighter64-2.2.4-windows-x86_64.zip`, then double-click **Install Assets.vbs**. The installer searches the game folder and `ROMs` folders inside or beside it. If either verified ROM is missing, select it with the graphical Browse button, then open **Play ClayFighter 64.vbs**. The Python runtime is included; you do not need to install Python.

From a command prompt you can also pass both paths:

```bat
"Install Assets.cmd" "C:\My ROMs\63-third.zip" "C:\My ROMs\sculptors-cut.z64"
```

Use Windows 10/11 x64, an SSSE3/SSE4.1 CPU and current Vulkan 1.2 GPU drivers. Keep all DLLs beside the executable. If the Microsoft runtime is missing, install the [official x64 redistributable](https://aka.ms/vc14/vc_redist.x64.exe).

## Portable archive updates and recovery

With neither `RECOMPLAUNCHER_DATA` nor `CLAY_DATA_ROOT` set, the extractor creates `probe-output/base.z64`, `local/sc_roster/asset-image-roster.z64`, `local/sc_bios/bios.bin` and a local import manifest. These are private game data and are never part of a public package. Both input ROMs are needed for first installation and reinstallation; later launches use the verified imported files.

To update, retain these three generated files and replace the program, scripts, and bundled libraries. Keep your backup ROMs. If a generated file is absent or corrupt, Play opens the installer again. Supply both ROMs to regenerate it. If a file is unreadable, check folder permissions and free space first. For damaged or encrypted ZIP files, choose the original raw dump or a new unencrypted archive.

Original game options (including Music Level, FX Level, Spillits, difficulty and
display toggles), display, control and training settings stay in `local/settings/` inside the portable game folder. Keep `local/` when updating or moving the game. `--data-dir RELATIVE_PATH` selects an isolated profile within the game folder; paths outside it are rejected. `--controls PATH` imports controls, but subsequent edits save inside the game folder. Installation does not change your original ROMs or physical display configuration.

## Optional title announcement

The package includes the latest user-supplied replacement announcement, stored at `local/audio/title64.s16le`. Its provenance is documented in NOTICE. If absent, the executable falls back to the original announcement from your ROM.

## Help

The installer explains the two-ROM requirement in its prompt, `--help`, and failure messages. Run `python3 tools/release/import_assets.py --check` on Linux (or `python\python.exe tools\release\import_assets.py --check` on Windows) to verify installed game data.

The first controller used becomes player 1 and the next becomes player 2. Open Button Remap with the controller whose bindings you want to change. It accepts buttons, triggers and right-stick directions, including C-buttons that a controller reports as its right stick. Buttons the controller mapping does not name, such as Guide, can be bound too and appear as Extra 1 to Extra 8. Each player has a separate portable profile; existing controls are used as the starting point for player 2 until it is customized.
