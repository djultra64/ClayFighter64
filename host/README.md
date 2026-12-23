# Native host

ClayFighter 64 integration by `djultra64`. Previously named ClayTality 64. RT64, ultramodern, librecomp and their dependencies retain their authentic authors and licenses in the configured read-only SDK.

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCLAY_SDK_ROOT="$CLAY_SDK_ROOT"
cmake --build build -j4
./Jugar.sh
ctest --test-dir build --output-on-failure
```

Prepare the SDK, guest sources and SDL paths as described in [BUILD.md](../docs/BUILD.md). Build products and generated runtime repairs stay in this project. Windows uses its separate project in `tools/windows`.

The normal launcher verifies both locally provided ROM archives, prepares private donor assets, and runs the original 63⅓ CPU/audio code with sixteen native selector slots. The additional right column contains High Five, Lady Liberty, Lockjaw and Zappa. `./Jugar.sh --original` selects the original twelve unlocked characters. The donor definitions and animation layouts are adapted only inside verified donor ranges. Native portraits are extended in both fresh and cached banks. Selector geometry preserves the game's mesh, colors and textures.

First launch defaults to 16:9 and 60 FPS. Native Options → Display controls aspect, resolution, filtering, target refresh, fullscreen and MSAA; the four original display settings follow. Preferences are saved portably in `local/settings/` inside the installation; `--data-dir local/tests/NAME` isolates hidden tests inside the game folder. When set, `RECOMPLAUNCHER_DATA` or, secondarily, `CLAY_DATA_ROOT` selects an external folder for settings, caches, imports and logs. RT64 limits the 120 FPS target to the available display refresh. Simulation stays at 60 Hz. Fighter interpolation tags are bounded by the native display-list/vertex pools and cut at changed bitmap poses and teleports.

SDL input separates logical actions from physical positions. The first two controllers keep independent P1/P2 assignments and keyboard input stays on P1. All mapped controllers are opened so the last active device can drive prompts, with Auto/Xbox/PlayStation/Switch manual fallback. Nintendo's swapped labels are handled explicitly. The native game font renders keyboard prompts, while Kenney Input Prompts Pixel (CC0) supplies controller glyphs. Options → Button Remap affects combat only; menus and pause use fixed default bindings. Real controller verification is pending when hardware is available.

Hidden tests use `--hidden --test-input PATH --seconds N`; `tools/headless_test.py` uses a private Xvfb display and software Vulkan for visual inspection. Hardware validation runs on a hidden native window and records actual output dimensions, target/display refresh and real SDL input. Reports distinguish requested refresh from actual interpolation.

The original game has no cartridge or Controller Pak save requirement, as confirmed by its exact ROM identity in the Mupen64Plus cartridge catalog and absence of EEPROM/PFS guest calls. Unsupported RSP, privileged instructions and raw RDP submissions stop with explicit diagnostics. Host display and input preferences are persisted separately.
