<p align="center">
  <img src="assets/branding/clayfighter64-cover.png" alt="ClayFighter 64 cover artwork" width="820">
</p>

> This project was created with AI assistance. If that's not your cup of tea, feel free to move along.

# ClayFighter 64

**Version 2.2.4 — Linux and Windows x86-64.** [Published releases](https://github.com/djultra64/ClayFighter64/releases/latest).

A community PC port and fusion of **ClayFighter 63⅓** and **ClayFighter: Sculptor's Cut**, built through static recompilation with N64Recomp, N64ModernRuntime, RSPRecomp, and RT64.

This is an independent fan project, with no affiliation with or endorsement from the original developers, publisher, or rights holders. Project direction, original port work and playtesting: **djultra64**.

## Why ClayFighter 64?

I call this project **ClayFighter 64** because I consider this combination a finished version of the game I wanted: the best of ClayFighter 63⅓, with the additional characters from Sculptor's Cut.

For me, **63⅓ has the more complete gameplay**, and I really like **Killer Instinct's combo system**. That preference is why I chose 63⅓ as the gameplay foundation rather than replacing it with Sculptor's Cut's rules. These are my personal design preferences, not a claim that one version is universally better. This project does not import Killer Instinct code or characters.

Sculptor's Cut contributes **High Five, Lady Liberty, Lockjaw, and Zappa**, including their authentic character assets, portraits, and biographies. Combining that expanded cast with the 63⅓ foundation is what makes this my preferred, complete edition. It is a fusion with a deliberate gameplay choice, rather than a wholesale recreation of every difference in Sculptor's Cut.

**Known limitations:** the four Sculptor's Cut characters keep their own move data, which does not include some of the moves the 63⅓ rules rely on. They therefore have no combo breakers, no Killer Instinct-style auto, linker, ender or ultra chains, and no forward dash.

## Why these decisions?

- **Keep the 63⅓ foundation.** The recompiled CPU and RSP audio code, gameplay rules, and combat framework remain based on 63⅓. This preserves the gameplay and combo feel that motivated the project.
- **Bring over the additional cast.** Sculptor's Cut adds the four characters missing from the original roster. Their donor assets are adapted within verified ranges to work with the 63⅓ framework; the native selector expands to sixteen playable slots.
- **Make the complete roster accessible.** Sumo Santa, Dr. Kiln, and Boogerman are unlocked from startup. The additional four characters appear in the right-hand selector column.
- **Preserve the game's presentation.** The native menus, clay artwork, fonts, biographies, and animations remain central. The title reads 64, and the PC options extend the original interface.
- **Require both original games.** Each ROM supplies a different part of the fusion. The installer validates both exact USA revisions and extracts the required data locally.

[Version 2.2.4](docs/releases/2.2.4-notes.md) makes single-ROM ZIP files selectable for both games in Easy Setup. It also checks that both retained ROMs are present before setup counts as complete.

[Version 2.2.3](docs/releases/2.2.3-notes.md) declares **Straight to Game** support in RecompLauncher. After Easy Setup, press **Play** once to open ClayFighter 64 directly.

[Version 2.2.2](docs/releases/2.2.2-notes.md) lets Button Remap use controller buttons it could not read before, such as C-buttons in X-input mode. [Version 2.2.1](docs/releases/2.2.1-notes.md) fixed problems in Training Mode, character select, the Sculptor's Cut characters, the combo announcer text, controller remapping and Linux setup.

Version 2.2 adds RecompLauncher support and improves installation, controller profile handling and release packaging.

Version 2.1 improves ROM installation and starts the Windows game without a console window. Version 2.0 adds Training Mode and portable persistence for the original game options.

## Features

- Native Linux and Windows x86-64 executables, RT64 rendering, and recompiled RSP audio.
- Sixteen-character native selector, authentic portraits, and Sculptor's Cut biographies.
- 4:3 and 16:9 presentation, resolutions up to 2160p, filtering, fullscreen, MSAA, and presentation targets up to 120 fps.
- Original 60 Hz simulation. Actual presentation depends on the GPU and display; interpolation does not generate new clay sprite poses.
- Keyboard and two-controller support, per-action combat remapping, and device-aware prompts.
- Native **Options → Display**, **Game Display**, and **Button Remap**, with saved preferences.
- Native **Exit game** entry and the updated ClayFighter 64 title announcement.
- **Training Mode** with fighter, opponent and stage selection, native pause/options pages, practice resources, restart setup, damage/combo display, input history and Claytality practice. See [Training Mode](docs/TRAINING.md) for the implemented controls and validation limits.

## Requirements

- An x86-64 CPU with SSSE3 and SSE4.1, and a GPU/driver supporting Vulkan 1.2.
- Linux requires glibc 2.35+, X11 or XWayland and Python 3.10+ for installation and launch. SDL 2.32.10 is bundled. See [installation requirements](docs/INSTALL.md).
- Windows: Windows 10/11 x64. The installer includes its own Python runtime and the required release DLLs.
- **BOTH of your own supported USA ROMs: ClayFighter 63⅓ AND ClayFighter: Sculptor's Cut.** One ROM alone cannot install the fusion.

No ROMs, extracted original game assets, or original game recordings are included or downloaded. The package includes the project artwork and the user-supplied replacement title announcement. Keep imported game data private; do not attach it to issues or pull requests.

## RecompLauncher

[![RecompLauncher support](https://img.shields.io/badge/RecompLauncher-supported-blue)](https://recomplauncher.com)

Choose **Easy Setup** and select both USA ROMs. RecompLauncher keeps the prepared game data, settings, cache and logs in its own `recompdata` folder. If you already play a portable copy, run Easy Setup once for the launcher. Your portable data stays in place.

The launcher offers display, sound and P1 keyboard settings. Use **Fight Screen** to toggle meters and the character picture, and **Button Prompts** to choose automatic detection or a controller family. Change controller bindings in the game's **Options → Button Remap** menu.

## Download and play

For standalone play, choose `clayfighter64-2.2.4-linux-x86_64.tar.gz` or `clayfighter64-2.2.4-windows-x86_64.zip`. If offered, [`ClayFighter64-2.2.4-x86_64.AppImage`](docs/INSTALL.md#linux) runs without extraction.

1. Download the Linux or Windows package matching your release from [Releases](https://github.com/djultra64/ClayFighter64/releases/latest), then extract the entire archive into a writable folder.
2. Run **Install Assets.sh** on Linux or **Install Assets.vbs** on Windows.
3. The installer searches the game folder and nearby `ROMs` folders first; if needed, use the graphical file selector to choose missing files. Linux uses Zenity or KDialog when available, and otherwise prompts in the terminal. ROMs are verified by their contents. Supported formats are `.z64`, `.v64`, `.n64`, `.c64`, `.c`, and ZIP files containing exactly one ROM.
4. Run **Play ClayFighter 64.sh** on Linux or **Play ClayFighter 64.vbs** on Windows. First launch also offers installation if the required local data is absent.

The installer creates the base ROM, combined character/portrait image, and biography data locally. Keep the generated `local/` and `probe-output/` folders when updating. Original game options (Music/FX levels, Spillits, difficulty and the other native options), display, control and Training preferences live in `local/settings/` inside the game folder. Keep that folder when updating or moving the portable installation.

For exact ROM hashes, command-line installation, updates, and troubleshooting, see [INSTALL.md](docs/INSTALL.md).

## Controls and options

Actions map to physical button positions. Names and glyphs follow the last active input device, including the swapped A/B and X/Y names on Nintendo Switch controllers.

| Action | Xbox | PlayStation | Nintendo Switch | Keyboard |
| --- | --- | --- | --- | --- |
| Move / navigate | Left stick / D-pad | Left stick / D-pad | Left stick / D-pad | Arrow keys |
| Confirm / primary | A (south) | Cross (south) | B (south) | Z |
| Menu back | B (east) | Circle (east) | A (east) | X |
| Combat secondary | X (west) | Square (west) | Y (west) | X |
| Combat C-right | B (east) | Circle (east) | A (east) | L |
| Start / pause | Menu / Start | Options | + | Enter |

Other keyboard defaults: **Shift** for Z trigger, **Q/E** for L/R, and **I/K/J/L** for C up/down/left/right. **Options → Button Remap** changes combat actions; menu and pause navigation retain their defaults. The first controller used becomes P1; the next becomes P2. The controller that opens Button Remap edits its own player profile, saved independently; keyboard remains on P1. Buttons, triggers and right-stick directions can all be bound, including C-buttons that a controller reports as its right stick or as buttons SDL does not name (shown as **Extra 1** to **Extra 8**).

Use **Auto/Xbox/PlayStation/Switch** in Button Remap, or `--family auto|xbox|playstation|switch`, when automatic detection is ambiguous. Saved remapping overrides combat defaults.

## Validation

See the [2.2.4 release notes](docs/releases/2.2.4-notes.md) for the scope of this release.

The [2.0 validation record](docs/releases/2.0-validation.md) describes the native
checks, portable package installation, Training runs, restart scenarios and
settings persistence checks on Linux and Windows. Release archives include
per-file manifests and SHA-256 checksums. Historical [1.0 results](docs/VALIDATION_1.0.md)
are recorded separately.

## Build and contribute

[Source and build prerequisites](docs/BUILD.md) describe ROM-derived code generation, the pinned SDK, the separate Windows build, and `clayfighter64-2.2.4-source.tar.gz`. ROMs and generated game data remain local. Please report issues with version, OS, GPU/driver, controller family, settings, and reproducible steps.

## AI Disclosure

I used Anthropic Claude and OpenAI models to assist with this release. I direct that work, contribute code reviews and ideas for implementation, evaluate the game's behavior through hands-on testing, and decide which changes and releases to accept. Validation claims remain limited to the recorded builds and scenarios.

The original game and the upstream tools remain the work of their respective creators, credited in [CREDITS.md](CREDITS.md).

## Credits and licensing

See [CREDITS.md](CREDITS.md), [NOTICE](NOTICE), and the `licenses/` inventory for the original games, tools, artwork, supporting libraries, and preserved upstream notices. Newly authored port code is licensed under **GPL-3.0-or-later**; see [LICENSE](LICENSE). Dependencies keep their own licenses. This code license does not grant rights to original game material, trademarks, or project branding images.
