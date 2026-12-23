// Executable-relative portable storage and optional external data root, djultra64.
#pragma once
#include <filesystem>
namespace clay::portable {
struct Layout {
    std::filesystem::path root,data,settings,cache,logs;
    // Defaults for assets not given on the command line. Portable starts have no
    // default roster image; their launcher always passes --sc-assets.
    std::filesystem::path base_rom,roster_image,biographies;
    bool external=false;
};
std::filesystem::path installation_root(const std::filesystem::path& executable_directory);
// Overrides must stay inside the installation, including symlink resolution.
std::filesystem::path settings_directory(const std::filesystem::path& root,
                                        const std::filesystem::path& requested={});
// RECOMPLAUNCHER_DATA, then CLAY_DATA_ROOT, then the portable layout. An external
// root and its settings, cache and logs folders are created.
Layout resolve_layout(const std::filesystem::path& root);
// Creates and returns the cache folder, or a named folder inside it. The portable
// layout requires the working directory to be the installation root.
std::filesystem::path cache_directory(const std::filesystem::path& name={});
// The rest is header-only, so modules reading settings need no extra objects.
namespace detail { inline Layout active; }
// Call once, before any settings are read and before other threads start.
inline void activate(const Layout& layout) { detail::active=layout; }
inline const Layout& current() { return detail::active; }
inline bool external() { return detail::active.external; }
inline bool contains(const std::filesystem::path& base,const std::filesystem::path& target) {
    auto a=base.begin(),b=target.begin();
    for(;a!=base.end();++a,++b)if(b==target.end()||*a!=*b)return false;
    return true;
}
// Accepts a canonical path inside the working installation or the external data root.
inline bool inside(const std::filesystem::path& target) {
    return contains(std::filesystem::canonical(std::filesystem::current_path()),target)||
        (external()&&contains(current().data,target));
}
}
