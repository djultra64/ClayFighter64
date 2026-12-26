# ClayFighter 64 2.2.3 source and builds

Original port work by **djultra64**. The Git checkout and
`clayfighter64-2.2.3-source.tar.gz` contain authored sources, tools, public
configuration, tests, artwork and notices. Generate CPU and RSP translations
locally from your own ROMs. Keep those translations and extracted data private.

## SDK and private generation

Use the exact revisions and nested repositories in
[`config/dependencies-2.2.3.json`](../config/dependencies-2.2.3.json).
Set `CLAY_SDK_ROOT` to an SDK with `deps/N64Recomp`, `deps/N64ModernRuntime`,
`deps/rt64` and `deps/spimdisasm`. The 2.2.3 release reattaches the unchanged
`clayfighter64-2.0-sdk-source.tar.gz`, which holds these same revisions and
can be used instead of assembling the repositories manually. Preserve upstream
licenses and keep source trees read-only during the host build.

Build N64Recomp and RSPRecomp with their upstream CMake instructions. Install
spimdisasm and its Rabbitizer Python dependency. Normalize both [USA cartridge
dumps](INSTALL.md) to big-endian `probe-output/base.z64` and
`probe-output/sc.z64` respectively. From the project root, run the following
with the paths to your tools.

```sh
sdk="$CLAY_SDK_ROOT"
python3 tools/generate_cpu.py --sdk "$sdk" --n64recomp /path/to/N64Recomp
python3 tools/generate_audio.py --rsp-recomp /path/to/RSPRecomp
python3 tools/release/prepare_decoder.py
```

Omitting `--n64recomp` selects `$sdk/toolchain/n64recomp-build/N64Recomp`.
CPU generation reads the public binding map `config/sdk_matches.json`.
Audio generation creates `analysis/` for private evidence.

Build the decoder with the same runtime headers. On Linux, use the release
container described below.

```sh
g++-12 -std=c++20 -O2 -I"$sdk/deps/N64ModernRuntime/N64Recomp/include" \
  -Igenerated/guest generated/release-decoder/guest.cpp \
  tools/release/font_decoder.cpp -o generated/release-decoder/font-decoder
```

On Windows use MSVC x64 with `/O2 /EHsc /std:c++20`, the same include paths
and sources, and `/Fe:local/font-decoder.exe`. The decoder runs locally
generated codec code.

## Linux release host

Use a clean Ubuntu 22.04 x86-64 container with GCC and G++ 12, CMake, Ninja,
pkg-config, Python 3, curl and the development headers for D-Bus, X11,
Wayland, EGL/OpenGL, DRM, GBM, ALSA, PulseAudio, PipeWire, udev and IBus.
Keep the project and SDK under a common build root. Use a fresh build
directory to avoid stale compiler or RPATH settings.

Download the official [SDL 2.32.10 release](https://github.com/libsdl-org/SDL/releases/tag/release-2.32.10)
and build the shared library. Set `CLAY_BUILD_ROOT` to the absolute build
root and keep it free of spaces for the compiler flags below.

```sh
root="$CLAY_BUILD_ROOT"
sdk="$CLAY_SDK_ROOT"
prefix="$root/sdl2-install"
lib=/usr/lib/x86_64-linux-gnu
map="-ffile-prefix-map=$root=/clayfighter64-build"
curl -fsSL -o "$root/SDL2-2.32.10.tar.gz" \
  https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz
echo "5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165  $root/SDL2-2.32.10.tar.gz" | sha256sum -c -
tar -xzf "$root/SDL2-2.32.10.tar.gz" -C "$root"
cmake -S "$root/SDL2-2.32.10" -B "$root/build/sdl2" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc-12 -DCMAKE_CXX_COMPILER=g++-12 \
  "-DCMAKE_C_FLAGS=$map" -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
  -DSDL_RPATH=OFF -DSDL_STATIC=OFF -DSDL_TEST=OFF
cmake --build "$root/build/sdl2" -j4
cmake --install "$root/build/sdl2" --strip
```

Build the pinned RT64 static libraries in `$sdk/rt64-build` with SDL and
Vulkan support. If the DXC invocation needs a path quoting repair, apply it
in a build-local copy as described by the prepared SDK's
`RT64-SOURCE-PATCH.json`.

Use Ubuntu's D-Bus development library for linking. For distribution,
set `CLAY_211_LINUX` to the extracted installation directory from the
published 2.1.1 Linux tarball. Its Homebrew-built D-Bus 1.16.2 avoids
the Ubuntu runtime library's dependency on libsystemd. Check the staged
library against the SHA-256 in `config/dependencies-2.2.3.json`.

```sh
flags="-I$prefix/include/SDL2 -D_REENTRANT -I/usr/include/dbus-1.0 -I$lib/dbus-1.0/include -D_GNU_SOURCE=1 $map"
cmake -S "$sdk/deps/rt64" -B "$sdk/rt64-build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc-12 -DCMAKE_CXX_COMPILER=g++-12 \
  -DRT64_STATIC=ON -DRT64_SDL_WINDOW_VULKAN=ON -DNFD_PORTAL=ON \
  -DSDL2_DIR="$prefix/lib/cmake/SDL2" "-DCMAKE_C_FLAGS=$flags" "-DCMAKE_CXX_FLAGS=$flags"
cmake --build "$sdk/rt64-build" --target rt64 re-spirv nfd libzstd_static plume -j4
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=gcc-12 -DCMAKE_CXX_COMPILER=g++-12 \
  "-DCMAKE_C_FLAGS=$map" "-DCMAKE_CXX_FLAGS=$map" -DCLAY_RELEASE_BUILD=ON \
  -DCLAY_SDK_ROOT="$sdk" -DCLAY_SDL2_INCLUDE_DIR="$prefix/include/SDL2" \
  -DCLAY_HOST_INCLUDE_DIRS= -DCLAY_SDL2_LIBRARY="$prefix/lib/libSDL2.so" \
  -DCLAY_DBUS_LIBRARY="$lib/libdbus-1.so" -DCLAY_HOST_LIBRARY_RPATH=
cmake --build build --target claytality64 -j4
mkdir -p "$root/stage/lib"
cp -L "$prefix/lib/libSDL2-2.0.so.0" "${CLAY_211_LINUX:?}/lib/libdbus-1.so.3" "$root/stage/lib/"
```

`CLAY_HOST_INCLUDE_DIRS` supplies additional header directories and
`CLAY_HOST_LIBRARY_RPATH` selects development library search paths.
`CLAY_RELEASE_BUILD=ON` maps private build paths and sets the release RUNPATH
to `$ORIGIN/lib`. Leave CMake RPATH support enabled. Use the real shared
library copies in `$root/stage/lib` for `--linux-libs`.

## Windows host

Generate the same private CPU and RSP inputs on Linux. Prepare the SDK queue
and graphics observer copies before transferring the build inputs.

```sh
python3 tools/prepare_threadqueue_trace.py "$sdk/deps/N64ModernRuntime" generated/threadqueue_trace.cpp
python3 tools/graphics_interpolation_observer.py "$sdk/deps/rt64" generated/graphics_workload_queue.cpp
```

Use Visual Studio 2022 Build Tools, MSVC x64 and a matching RT64 release ABI.
Configure `tools/windows/CMakeLists.txt` with `CLAY_RUNTIME`, `CLAY_RT64`,
`CLAY_RT64_BUILD` and `CLAY_SDL`. See the [Windows notes](../tools/windows/README.md)
for the remaining fixture preparation and build steps.

## Packaging

See [PACKAGING.md](PACKAGING.md) for separate Linux and Windows commands,
the optional AppImage, dependency source export and release checksums.
Packaging requires Python 3.11+ and can run outside the Ubuntu build
container. Retain the corresponding host and runtime sources, regeneration
scripts and pinned dependencies with the release. Upstream licenses remain
in force.
