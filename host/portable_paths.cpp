// Portable packages and development builds use only installation-local writes.
// An explicit external data root moves every write there instead.
// djultra64.
#include "portable_paths.h"
#include <cstdlib>
#include <stdexcept>
#include <string>
namespace clay::portable {
namespace fs=std::filesystem;
namespace {
// Data folders may contain characters outside the Windows ANSI code page.
fs::path env_path(const char* name) {
#ifdef _WIN32
    const std::string narrow=name;
    const wchar_t* value=_wgetenv(std::wstring(narrow.begin(),narrow.end()).c_str());
#else
    const char* value=std::getenv(name);
#endif
    return value&&*value?fs::path(value):fs::path();
}
}
fs::path installation_root(const fs::path& executable_directory) {
    auto base=fs::weakly_canonical(executable_directory);
    auto candidate=base;
    for(unsigned depth=0;depth<3;++depth) {
        if(fs::is_regular_file(candidate/"config/controls.cfg"))return candidate;
        candidate=candidate.parent_path();
    }
    return base;
}
fs::path settings_directory(const fs::path& root,const fs::path& requested) {
    const auto base=fs::weakly_canonical(root);
    const auto target=fs::weakly_canonical(requested.empty()?base/"local/settings":
                                        requested.is_absolute()?requested:base/requested);
    if(!contains(base,target))
        throw std::invalid_argument("Portable settings must remain inside the game folder");
    fs::create_directories(target);
    return target;
}
Layout resolve_layout(const fs::path& root) {
    Layout layout;layout.root=root;
    auto data=env_path("RECOMPLAUNCHER_DATA");
    if(data.empty())data=env_path("CLAY_DATA_ROOT");
    if(data.empty()) {
        layout.settings=root/"local/settings";layout.cache=root/"local/cache";
        layout.base_rom="probe-output/base.z64";layout.biographies="local/sc_bios/bios.bin";
        return layout;
    }
    fs::create_directories(data);
    layout.external=true;layout.data=fs::canonical(data);
    layout.settings=layout.data/"settings";layout.cache=layout.data/"cache";layout.logs=layout.data/"logs";
    for(const auto& folder:{layout.settings,layout.cache,layout.logs})fs::create_directories(folder);
    const auto imported=layout.data/"imported";
    layout.base_rom=imported/"base.z64";layout.roster_image=imported/"asset-image-roster.z64";
    layout.biographies=imported/"bios.bin";
    return layout;
}
fs::path cache_directory(const fs::path& name) {
    if(!external()) {
        const fs::path cache="local/cache";
        return settings_directory(fs::current_path(),name.empty()?cache:cache/name);
    }
    const auto target=name.empty()?current().cache:current().cache/name;
    fs::create_directories(target);
    return target;
}
}
