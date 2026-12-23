// RecompLauncher environment and external-root log. djultra64.
#include "launcher.h"
#include "version.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <mutex>
#include <system_error>
#ifdef _WIN32
#include <io.h>
#include <windows.h>
#endif
namespace clay::launcher {
namespace {
std::mutex log_mutex;
std::ofstream log_file;
std::string variable(const char* name) {
    const char* value=std::getenv(name);
    return value?value:"";
}
}
bool active() {
    static const bool value=variable("RECOMPLAUNCHER")=="1";
    return value;
}
bool big_picture() { return active()&&variable("RECOMPLAUNCHER_MODE")=="bigpicture"; }
input::Family pad_family() {
    if(!active())return input::Family::Auto;
    const auto pad=variable("RECOMPLAUNCHER_PAD");
    return pad=="xbox"?input::Family::Xbox:pad=="playstation"?input::Family::PlayStation:input::Family::Auto;
}
void detach_console() {
#ifdef _WIN32
    DWORD processes[2]{};
    if(!active()||GetConsoleProcessList(processes,2)!=1)return;
    // Streams still bound to the console must not keep its handles after it closes.
    // Streams the launcher redirected to files or pipes stay as they are.
    FILE* ignored=nullptr;
    if(_isatty(_fileno(stdout)))freopen_s(&ignored,"NUL","w",stdout);
    if(_isatty(_fileno(stderr)))freopen_s(&ignored,"NUL","w",stderr);
    FreeConsole();
#endif
}
void open_log(const std::filesystem::path& folder) {
    {
        std::lock_guard lock(log_mutex);
        const auto path=folder/"clayfighter64.log";std::error_code problem;
        std::filesystem::rename(path,folder/"clayfighter64.previous.log",problem);
        // Without a rotation the existing log is the only record of earlier starts.
        const bool keep=problem&&problem!=std::errc::no_such_file_or_directory;
        if(keep)std::fprintf(stderr,"Log: cannot keep the previous file separately (error %d); appending\n",problem.value());
        log_file.open(path,keep?std::ios_base::app:std::ios_base::out);
    }
    const auto mode=variable("RECOMPLAUNCHER_MODE"),pad=variable("RECOMPLAUNCHER_PAD");
    log("ClayFighter 64 " CLAY_VERSION);
    log(std::string("launcher: ")+(active()?"yes":"no")+", mode: "+(mode.empty()?"none":mode)+", pad hint: "+(pad.empty()?"none":pad));
}
// The host leaves through _Exit, so every line is flushed here.
void log(const std::string& line) {
    std::lock_guard lock(log_mutex);
    if(log_file.is_open())log_file<<line<<std::endl;
}
}
