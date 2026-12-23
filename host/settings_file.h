// Shared syntax of the small text settings files, header-only. djultra64.
// Every reader accepts "key value" and "key=value". Writers use "key=value" only
// under an external data root, where another program may edit the same files.
#pragma once
#include "portable_paths.h"
#include <istream>
#include <sstream>
#include <string>
#include <vector>
namespace clay::settings {
struct Row { std::string key,value;bool assignment=false; }; // assignment: "key=value"
// The characters that formatted extraction treats as separators.
inline constexpr const char* blank=" \t\r\n\v\f";
inline char separator() { return portable::external()?'=':' '; }
inline std::string trim(const std::string& text) {
    const auto first=text.find_first_not_of(blank);
    return first==std::string::npos?std::string():text.substr(first,text.find_last_not_of(blank)-first+1);
}
// False for blank lines and comments. A row without a value keeps it empty.
// "key value" takes precedence: only an "=" inside the first word or directly
// after it makes an assignment, never one further along the value.
inline bool split(const std::string& line,Row& row) {
    const auto text=trim(line);
    if(text.empty()||text[0]=='#')return false;
    const auto word=text.find_first_of(blank),equal=text.find('=');
    const auto next=word==std::string::npos?word:text.find_first_not_of(blank,word);
    row.assignment=equal!=std::string::npos&&(equal<word||equal==next);
    const auto end=row.assignment?equal:word;
    row.key=trim(text.substr(0,end));
    row.value=end==std::string::npos?std::string():trim(text.substr(end+1));
    return true;
}
// The whole value must be one number.
template<class T> bool number(const std::string& text,T& value) {
    std::istringstream input(text);std::string extra;
    return bool(input>>value)&&!(input>>extra);
}
// Reads "MAGIC VERSION" followed by rows. False means another format or version.
// The first two words may be separated by any blanks, including line breaks, and
// the rest of the version's line is ignored, as in every earlier release.
// They may be missing under an external root or before "key=value" rows.
inline bool read_rows(std::istream& input,const std::string& magic,int version,std::vector<Row>& rows) {
    std::string word,line;int found=0;input>>word;
    const bool versioned=word==magic;
    if(versioned) {
        if(!(input>>found)||found!=version)return false;
        std::getline(input,line);
    } else {input.clear();input.seekg(0);}
    Row row;
    while(std::getline(input,line))if(split(line,row))rows.push_back(row);
    return versioned||portable::external()||(!rows.empty()&&rows.front().assignment);
}
inline void note_ignored(std::string& notes,const std::string& name) {
    notes+=(notes.empty()?"Ignored invalid settings: ":", ")+name;
}
// Paths may hold characters that a narrow Windows string cannot represent.
inline std::string display(const std::filesystem::path& path) {
    const auto text=path.u8string();
    return {reinterpret_cast<const char*>(text.data()),text.size()};
}
}
