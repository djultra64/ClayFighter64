# Packaging ClayFighter 64 2.2.0

Original port work by **djultra64**. Use Python 3.11+ for packaging, including
CPython 3.13 embeddable on Windows. Installation and launch support Python 3.10+.
Start in the repository root with the matching [builds](BUILD.md), public
assets, config, notices, documentation, `recomplauncher.json` and the supplied
`local/audio/title64.s16le` announcement. Run from a clean public source tree
with private build inputs kept separately.

## Release order

1. Build the Linux and Windows hosts and both platform-specific font decoders.
2. Fill in the pending hashes in `config/dependencies-2.2.0.json` once. Sync
   that identical file to both machines before either packaging command.
3. Run the Windows and Linux packaging commands one after the other. Never
   run packagers concurrently in the same output directory.
4. Assemble the finished downloads with one `SHA256SUMS` covering every
   archive, including the AppImage if produced. Each run refreshes the list
   for its own output directory. Copy the finished Windows ZIP into the Linux
   output directory before the Linux run, or merge both lists after transfer.

## Linux and authored source

Set `CLAY_SDK_ROOT` to the prepared SDK and `CLAY_APPIMAGE_TOOL` to the
appimagetool executable. Set `CLAY_LINUX_LIBS` to the staging directory with
real copies of the newly built SDL 2.32.10 (`libSDL2-2.0.so.0`) and the
Homebrew-built D-Bus 1.16.2 (`libdbus-1.so.3`) retained from the 2.1.1 Linux
release. The SDK supplies `libdxcompiler.so` and
`libdxil.so` under `deps/rt64/src/contrib/dxc/lib/x64/`.

```sh
python3 tools/release/package.py --version 2.2.0 --linux-only \
  --linux-binary build/claytality64 --linux-libs "$CLAY_LINUX_LIBS" \
  --sdk-root "$CLAY_SDK_ROOT" --linux-font-decoder generated/release-decoder/font-decoder \
  --appimage-tool "$CLAY_APPIMAGE_TOOL"
```

This writes `clayfighter64-2.2.0-linux-x86_64.tar.gz`,
`clayfighter64-2.2.0-source.tar.gz` and, when requested,
`clayfighter64-2.2.0-linux-x86_64.AppImage`. Omit the entire
`--appimage-tool` option to skip the AppImage. A bare flag uses
`CLAY_APPIMAGE_TOOL` if set. Supply `--appimage-runtime PATH` or
`CLAY_APPIMAGE_RUNTIME` for a local x86-64 runtime.

The Linux tarball includes the standalone Install and Play scripts and
executable `ClayFighter64.sh`. RecompLauncher can start the ELF directly,
so the release build must set RUNPATH to `$ORIGIN/lib` at link time.
The AppImage uses the same staged files, with a matching `AppRun`, desktop
entry and project icon. Both formats need system Python for preparation.

## Windows ZIP

Use PowerShell with an extracted CPython runtime and set `CLAY_CRT_DIR` to the
x64 Microsoft.VC143.CRT redist directory. The first DLL directory should contain
the matching SDL2, dxcompiler and dxil DLLs. Each directory contributes all of
its top-level DLLs, so select only redistributable release files.

```powershell
& .\python\python.exe tools/release/package.py --version 2.2.0 --windows-only `
  --windows-binary build/Release/claytality64.exe --windows-dlls build/Release `
  --windows-dlls "$env:CLAY_CRT_DIR" --windows-font-decoder local/font-decoder.exe `
  --python-embed local/python-3.13.9-embed-amd64.zip
```

This writes only `clayfighter64-2.2.0-windows-x86_64.zip` and checksums.
The packager verifies the original embeddable ZIP against the dependency
record before extraction and includes both CMD and VBS launchers for Install
and Play. Empty DLL directories and duplicate DLL names are errors.

## Inputs and output

Both commands require `--version`. Without a platform switch the packager
builds both platform archives and the authored source. Explicit paths override
environment settings. The default paths below are relative to the repository.

| Option | Environment | Default |
| --- | --- | --- |
| `--linux-binary` | `CLAY_LINUX_BINARY` | `build/claytality64` |
| `--linux-libs` | `CLAY_LINUX_LIBS` | Required for Linux |
| `--sdk-root` | `CLAY_SDK_ROOT` | Required for Linux or SDK export |
| `--linux-font-decoder` | `CLAY_LINUX_FONT_DECODER` | `generated/release-decoder/font-decoder` |
| `--windows-binary` | `CLAY_WINDOWS_BINARY` | `local/releases/windows/claytality64.exe` |
| `--windows-dlls` | `CLAY_WINDOWS_DLLS` | Required for Windows. Separate paths with `;` on Windows or `:` on Linux |
| `--windows-font-decoder` | `CLAY_WINDOWS_FONT_DECODER` | `local/font-decoder.exe` |
| `--python-embed` | `CLAY_PYTHON_EMBED` | `local/python-3.13.9-embed-amd64.zip` |

Output defaults to `local/releases/VERSION/`. Keep `--output DIR` inside the
project and outside public source directories. Existing staging directories
and archives block a rerun. Choose a fresh output directory for a retry.
`--validation PATH` adds an explicitly supplied completed report to each
binary package. Packaging makes no claims about tests.

Preserve executable modes when transferring Linux files.

## Dependency sources

Release 2.2.0 has no new SDK export. It reattaches the unchanged
`clayfighter64-2.0-sdk-source.tar.gz` with the same pinned revisions. The Linux
SDL source is the official
[SDL 2.32.10 archive](https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz)
(SHA-256 `5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165`).

If a future release needs a separate SDK export, assemble the four pinned source trees and
`RT64-SOURCE-PATCH.json` in the SDK. Put the two SDL2 source archives and
`dbus-1.16.2.tar.xz` listed in
[`dependencies-2.2.0.json`](../config/dependencies-2.2.0.json) in one cache.

```sh
python3 tools/release/sdk_source.py --version 2.2.0 --sdk-root "$CLAY_SDK_ROOT" \
  --source-dir local/shared-source
```

`--source-dir` defaults to `CLAY_SOURCE_DIR` or `local/`. The SDK command
accepts `--dependencies PATH` and `--output FILE`. It requires the selected
version and a matching SHA-256 for each shared source archive. The default
file is `local/releases/2.2.0/clayfighter64-2.2.0-sdk-source.tar.gz`.
The release engineer records final hashes in the versioned record after the
builds. Never substitute historical binary hashes for pending values.

## Public and private files

`recomplauncher.json` sits at the root of each staged installation and the
authored source tree. The separate `manifest.json` records the platform,
version, author and per-file SHA-256 values. The source export includes
`config/sdk_matches.json`, `Jugar.sh` and its two probe files. Keep ROMs,
extracted game data, generated guest translations and local settings private.
Only the supplied title announcement ships under `local/`.

The portable installer writes to `probe-output/` and `local/`. RecompLauncher
sets `RECOMPLAUNCHER_DATA` to its `recompdata` folder. Otherwise
`CLAY_DATA_ROOT`, when set, selects the external folder. Standalone AppImages
use `ClayFighter64-data/` beside the image. External data lives in
`settings/`, `cache/`, `imported/` and `logs/`. Never ship these data folders.
