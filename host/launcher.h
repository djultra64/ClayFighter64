// RecompLauncher environment and external-root log. djultra64.
#pragma once
#include "input.h"
#include <filesystem>
#include <string>
namespace clay::launcher {
// True only when started by RecompLauncher (RECOMPLAUNCHER is exactly 1).
bool active();
bool big_picture();
// Xbox or PlayStation as reported by the launcher; Auto without a usable hint.
input::Family pad_family();
// Release a console window created only for this process. No effect elsewhere.
void detach_console();
// Starts clayfighter64.log and keeps the prior one. Without it log() does nothing.
void open_log(const std::filesystem::path& folder);
void log(const std::string& line);
}
