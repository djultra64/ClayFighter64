# ClayFighter 64 Windows integration

Original port work by **djultra64**. Use Visual Studio 2022 Build Tools, MSVC
x64, CMake and the pinned N64ModernRuntime, RT64 and SDL2 2.26.3 inputs.
Build the RT64 static libraries with the matching source revision and MSVC ABI.

## Prepare on Linux

Follow [BUILD.md](../../docs/BUILD.md) for CPU, audio, decoder, queue and
graphics observer generation. Set `CLAY_SDK_ROOT` to the prepared SDK.
Keep existing private analysis and portrait fixtures available. In particular,
`prepare_final.py` reads `local/sc_portraits/guest.cpp` produced by
`tools/sc_portrait_native.py` from the private loader fixture.

```sh
python3 tools/windows/prepare_wait.py
python3 tools/windows/prepare_contracts.py
python3 tools/windows/prepare_interpolation.py
python3 tools/windows/prepare_final.py --sdk-root "$CLAY_SDK_ROOT"
python3 tools/windows/prepare_training.py --sdk-root "$CLAY_SDK_ROOT"
```

Both SDK options default to `CLAY_SDK_ROOT`. Transfer the current `generated/`
tree, including `windows_training_guest.cpp`, private fixtures referenced by
CMake, and matching `host/`, `tests/`, `config/` and `tools/windows/` together.
Regenerate the wait fixture when the source poll or VI actor changes. Keep all
generated guest code and game data out of public source archives.

## Build on Windows

From the project root, set the four paths for your local SDK and library build.

```powershell
.\tools\windows\build.ps1 -Runtime "$env:CLAY_RUNTIME" -RT64 "$env:CLAY_RT64" `
  -RT64Build "$env:CLAY_RT64_BUILD" -SDL "$env:CLAY_SDL"
```

The scripts derive the root from their location. Override it with `-Root`.
If the tools are outside PATH, pass `-CMake` to `build.ps1` and `-CTest` to
`test.ps1` with the path to each executable. The build creates a private copy
of the original OS Start/Stop translations and renames them, preserving the lifecycle wrappers
in `host/runtime.cpp`. The SDK stays read-only. Build the decoder separately
and follow [PACKAGING.md](../../docs/PACKAGING.md) for the Windows ZIP.

## Development fixtures

`test.ps1 -Version 2.2.2` runs CTest and checks that the original framebuffer
caller with the cooperative yield removed times out. The suite includes
original/SC dispatch, sprite writers, two-controller routing and scripted
virtual pads. See the release record for actual results. Fixture preparation
alone provides no validation.

`boot.ps1` records the retained process exit code for a bounded hidden boot.
Check `graphics_effective` and interpolation evidence for actual presentation
rates. For portable profiles use `--data-dir local/windows-tests/NAME`.
RecompLauncher keeps settings and caches under `RECOMPLAUNCHER_DATA`.
