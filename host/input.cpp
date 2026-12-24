// ClayFighter 64 action input layer by djultra64.
#include "input.h"
#include "settings_file.h"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <sstream>
#include <stdexcept>
#ifdef _WIN32
#include <windows.h>
#endif
namespace clay::input {
static constexpr uint16_t masks[] = {0x8000,0x4000,0x1000,0x2000,0x20,0x10,8,4,2,1,0x800,0x400,0x200,0x100,0,0};
static const char* actions[] = {"Primary action", "Secondary action", "Start", "Z trigger", "L shoulder", "R shoulder", "C up", "C down", "C left", "C right", "Move up", "Move down", "Move left", "Move right", "Restart training", "Training pause"};
static constexpr Physical defaults[] = {Physical::South,Physical::West,Physical::Start,Physical::LeftTrigger,Physical::LeftShoulder,Physical::RightShoulder,Physical::North,Physical::RightTrigger,Physical::Back,Physical::East,Physical::DUp,Physical::DDown,Physical::DLeft,Physical::DRight,Physical::LeftStick,Physical::RightStick};
static const char* keys[] = {"Z","X","Return","Left Shift","Q","E","I","K","J","L","Up","Down","Left","Right","F5","Escape"};
static const char* physical_names[] = {"south","east","west","north","start","back","left_shoulder","right_shoulder","left_trigger","right_trigger","dpad_up","dpad_down","dpad_left","dpad_right","left_stick","right_stick","right_stick_up","right_stick_down","right_stick_left","right_stick_right","extra_1","extra_2","extra_3","extra_4","extra_5","extra_6","extra_7","extra_8"};
static_assert(std::size(physical_names)==physical_count);
// Names used by "button.NAME=" and "key.NAME=" rows, in Action order.
static const char* action_keys[] = {"primary","secondary","start","trigger","left_shoulder","right_shoulder","c_up","c_down","c_left","c_right","up","down","left","right","training_restart","training_pause"};
template<size_t N> static size_t name_index(const char* const (&names)[N],const std::string& name) {size_t i=0;while(i<N&&name!=names[i])i++;return i;}
const char* action_name(Action a) { return actions[size_t(a)]; }
const char* family_name(Family f) { static const char* n[]={"auto","keyboard","xbox","playstation","switch"}; return n[size_t(f)]; }
Family parse_family(const std::string& s) { for(int i=0;i<5;i++) if(s==family_name(Family(i))) return Family(i); throw std::invalid_argument("Unknown controller family: "+s); }
Mapper::Mapper(bool menu) {
    for(size_t i=0;i<action_count;i++) bindings_[i]={defaults[i],keys[i]};
    if(menu){bindings_[size_t(Action::Secondary)].button=Physical::East;bindings_[size_t(Action::CRight)].button=Physical::West;}
}
void Mapper::set_family(Family f) { if(f==Family::Keyboard) throw std::invalid_argument("Manual family must be auto/xbox/playstation/switch"); manual_=f; }
void Mapper::remap(Action a,Physical p) { if(size_t(a)>=action_count||size_t(p)>=physical_count) throw std::invalid_argument("Invalid binding"); for(size_t i=0;i<action_count;i++)if(i!=size_t(a)&&(size_t(a)>=14||i>=14)&&bindings_[i].button==p){if(size_t(a)>=14&&i>=14)bindings_[i].button=bindings_[size_t(a)].button;else throw std::invalid_argument("Training shortcut conflicts with another action");} bindings_[size_t(a)].button=p; }
void Mapper::remap_key(Action a,const std::string& key) { if(key.empty()||size_t(a)>=action_count) throw std::invalid_argument("Invalid keyboard binding"); for(size_t i=0;i<action_count;i++)if(i!=size_t(a)&&(size_t(a)>=14||i>=14)&&bindings_[i].key==key){if(size_t(a)>=14&&i>=14)bindings_[i].key=bindings_[size_t(a)].key;else throw std::invalid_argument("Training shortcut conflicts with another action");} bindings_[size_t(a)].key=key; }
const Binding& Mapper::binding(Action a) const { return bindings_.at(size_t(a)); }
State Mapper::update(const Snapshot& s) {
    if(s.detected!=Family::Auto&&s.detected!=Family::Keyboard) detected_=s.detected;
    // SDL events preserve activity order; callers set at most one activity flag.
    if(s.keyboard_activity) active_=Family::Keyboard;
    else if(s.controller_activity) active_=detected_;
    State out; out.active=family();
    for(size_t i=0;i<action_count;i++) if(s.keys[i]||s.buttons[size_t(bindings_[i].button)]) out.buttons|=masks[i];
    auto down=[&](Action action){auto i=size_t(action);return s.keys[i]||s.buttons[size_t(bindings_[i].button)];};
    out.training_reset=down(Action::TrainingReset);out.training_pause=down(Action::TrainingPause);
    float kx=float(s.keys[size_t(Action::Right)])-float(s.keys[size_t(Action::Left)]);
    float ky=float(s.keys[size_t(Action::Up)])-float(s.keys[size_t(Action::Down)]);
    // Held keys don't erase a pad stick or steal the active-device prompts.
    out.x = active_==Family::Keyboard&&kx!=0 ? kx : s.x;
    out.y = active_==Family::Keyboard&&ky!=0 ? ky : s.y;
    if(out.x==0) out.x=kx;
    if(out.y==0) out.y=ky;
    out.x=std::clamp(out.x,-1.f,1.f);out.y=std::clamp(out.y,-1.f,1.f);
    return out;
}
Prompt Mapper::prompt(Action a) const {
    auto b=binding(a); auto f=family(); std::string glyph,name;
    if(f==Family::Keyboard) return {a,action_name(a),"["+b.key+"]",b.key};
    size_t p=size_t(b.button);
    const char* xbox[]={"A","B","X","Y","Menu","View","LB","RB","LT","RT","D-pad up","D-pad down","D-pad left","D-pad right","LS click","RS click","RS up","RS down","RS left","RS right","Extra 1","Extra 2","Extra 3","Extra 4","Extra 5","Extra 6","Extra 7","Extra 8"};
    const char* ps[]={"Cross","Circle","Square","Triangle","Options","Share","L1","R1","L2","R2","D-pad up","D-pad down","D-pad left","D-pad right","L3","R3","RS up","RS down","RS left","RS right","Extra 1","Extra 2","Extra 3","Extra 4","Extra 5","Extra 6","Extra 7","Extra 8"};
    const char* sw[]={"B","A","Y","X","+","-","L","R","ZL","ZR","D-pad up","D-pad down","D-pad left","D-pad right","L stick","R stick","R stick up","R stick down","R stick left","R stick right","Extra 1","Extra 2","Extra 3","Extra 4","Extra 5","Extra 6","Extra 7","Extra 8"};
    static_assert(std::size(xbox)==physical_count&&std::size(ps)==physical_count&&std::size(sw)==physical_count);
    name=(f==Family::Switch?sw:f==Family::PlayStation?ps:xbox)[p];
    if(f==Family::PlayStation&&p<4) {const char* symbols[]={"×","○","□","△"};glyph=symbols[p];}
    else glyph="["+name+"]";
    return {a,action_name(a),glyph,name};
}
bool Mapper::save(const std::filesystem::path& path,std::string& error) const {
    auto temp=path;temp+=".tmp";
    bool saved=false;std::error_code problem;
    std::filesystem::remove(temp,problem); // Never write through a leftover entry.
    {
        std::ofstream out(temp);if(!out){error="Cannot write controls: "+settings::display(path);return false;}
        out<<"# ClayFighter 64 controls by djultra64\n";
        if(portable::external()) {
            out<<"family="<<family_name(manual_)<<'\n';
            for(size_t i=0;i<action_count;i++) out<<"button."<<action_keys[i]<<'='<<physical_names[size_t(bindings_[i].button)]<<"\nkey."<<action_keys[i]<<'='<<bindings_[i].key<<'\n';
        } else {
            out<<"family "<<family_name(manual_)<<'\n';
            for(size_t i=0;i<action_count;i++) out<<"bind "<<i<<' '<<physical_names[size_t(bindings_[i].button)]<<' '<<bindings_[i].key<<'\n';
        }
        out.flush();out.close();saved=!out.fail();
    }
    if(saved) {
#ifdef _WIN32
        saved=MoveFileExW(temp.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
        std::filesystem::rename(temp,path,problem);saved=!problem;
#endif
    }
    if(!saved){std::filesystem::remove(temp,problem);error="Controls write failed";}
    return saved;
}
bool Mapper::load(const std::filesystem::path& path,std::string& error) {
    std::ifstream in(path);if(!in){error="Cannot read controls: "+settings::display(path);return false;}
    const bool external=portable::external();
    Mapper next=*this; std::string line,ignored;size_t line_no=0;bool assigned=false;
    auto checked_key=[&](const std::string& key) {
        if(!external||!key_name_filter)return key;
        auto name=key_name_filter(key);if(name.empty())throw std::invalid_argument("Unknown key");return name;
    };
    auto read=[&] {
        std::istringstream row(line);std::string op;row>>op;
        // Keys such as "=" may appear in a bind record, so it is recognized first.
        if(op=="bind"&&(row>>std::ws).peek()!='=') {
            size_t index;std::string physical,key;if(!(row>>index>>physical)||index>=action_count)throw std::invalid_argument("Invalid binding record");
            std::getline(row>>std::ws,key);const size_t p=name_index(physical_names,physical);
            if(p==physical_count||key.empty())throw std::invalid_argument("Invalid button/key");
            if(external)next.bindings_[index]={Physical(p),checked_key(key)};
            else {
                // The two shortcuts trade places as in remap; other conflicts are checked at the end.
                const size_t reset=size_t(Action::TrainingReset),pause=size_t(Action::TrainingPause);
                auto& binding=next.bindings_[index];
                if(index==reset||index==pause) {
                    auto& other=next.bindings_[index==reset?pause:reset];
                    if(other.button==Physical(p))other.button=binding.button;
                    if(other.key==key)other.key=binding.key;
                }
                binding={Physical(p),key};assigned=true;
            }
            return;
        }
        settings::Row entry;if(!settings::split(line,entry))return;
        if(entry.key=="family") {if(entry.value.empty())throw std::invalid_argument("Invalid family record");next.set_family(parse_family(entry.value));return;}
        const bool button=entry.key.rfind("button.",0)==0;
        if(!button&&entry.key.rfind("key.",0)!=0)throw std::invalid_argument("Unknown controls record");
        const size_t index=name_index(action_keys,entry.key.substr(button?7:4));
        const size_t p=button?name_index(physical_names,entry.value):0;
        if(index==action_count||p==physical_count||entry.value.empty())throw std::invalid_argument("Invalid button/key");
        // Rows of one swap may collide until all are read, so check them at the end.
        if(button)next.bindings_[index].button=Physical(p);else next.bindings_[index].key=checked_key(entry.value);
        assigned=true;
    };
    auto button_used=[&](size_t action) {for(size_t i=0;i<action_count;i++)if(i!=action&&next.bindings_[i].button==next.bindings_[action].button)return true;return false;};
    auto key_used=[&](size_t action) {for(size_t i=0;i<action_count;i++)if(i!=action&&next.bindings_[i].key==next.bindings_[action].key)return true;return false;};
    try {while(std::getline(in,line)) {line_no++;if(!line.empty()&&line.back()=='\r')line.pop_back();if(line.empty()||line[0]=='#')continue;
        try {read();}catch(const std::invalid_argument&) {if(!external)throw;settings::note_ignored(ignored,"line "+std::to_string(line_no));}
    }
    // The two Training shortcuts must differ from every other action.
    if(external||assigned)for(size_t action=size_t(Action::TrainingReset);action<action_count;action++) {
        if(!external) {if(button_used(action)||key_used(action))throw std::invalid_argument("Training shortcut conflicts with another action");continue;}
        // One name more than the other actions can occupy, so one is always free.
        static const char* spare[]={"F5","F6","F7","F8","F9","F10","F11","F12","F1","F2","F3","F4","Escape","Tab","Backspace","Home"};
        auto& binding=next.bindings_[action];
        if(button_used(action)) {binding.button=defaults[action];for(size_t p=0;p<physical_count&&button_used(action);p++)binding.button=Physical(p);}
        if(key_used(action)) {binding.key=keys[action];for(size_t i=0;i<std::size(spare)&&key_used(action);i++)binding.key=spare[i];}
    }
    }catch(const std::exception& e){error="Controls line "+std::to_string(line_no)+": "+e.what();return false;}
    *this=next;error=ignored;return true;
}
void draw_prompts(const Mapper& mapper,const Hud& hud,const std::vector<Action>& actions) {
    if(!hud.text||actions.empty())return;
    if(hud.panel)hud.panel(hud.context,16,16,420,32+28*actions.size());
    hud.text(hud.context,28,26,family_name(mapper.family()));
    float y=54;for(auto a:actions){auto p=mapper.prompt(a);auto label=p.glyph+"  "+p.action_name;hud.text(hud.context,28,y,label.c_str());y+=28;}
}
}
