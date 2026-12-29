/* Synthetic visible fight samples; no game program or data required. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "../../src/rumble/rumble_logic.h"
#include "../../src/netplay/netplay.h"

static unsigned checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)

namespace np {
static Mode fake_mode = Mode::Off;
static int fake_slot = 0, fake_port = 0;
static bool fake_replay = false;
Mode mode() { return fake_mode; }
int local_slot() { return fake_slot; }
int local_player_port() { return fake_port; }
bool replaying() { return fake_replay; }
}
extern "C" uint8_t* vm_base = nullptr;
static bool cover = false, practice = false;
extern "C" int t5_df_boot_cover(void) { return cover; }
extern "C" int t5_df_offline_practice(void) { return practice; }
struct Call { unsigned port, small, big, ms; };
static std::vector<Call> calls;
static unsigned stops = 0, shutdowns = 0;
extern "C" void ps3_input_rumble_shutdown(void) { ++shutdowns; }
extern "C" void ps3_input_rumble(uint32_t p, uint8_t s, uint8_t b, uint32_t ms) { calls.push_back({p,s,b,ms}); }
extern "C" void ps3_input_rumble_stop_all(void) { ++stops; }
#include "../../src/rumble/rumble.cpp"

static training::Sample idle()
{
    training::Sample s; s.hp = 150; s.stand = true; s.y = 1100; return s;
}
static void logic()
{
    using rumble::Kind;
    rumble::Observer o;
    training::Sample s[2] = {idle(), idle()};
    rumble::Effect e[2];
    o.frame(s, e); CHECK(e[0].kind == Kind::None && e[1].kind == Kind::None);
    s[1].hp -= 8; s[1].cls = 0x10000; s[1].can_act = false;
    const auto copy0 = s[0], copy1 = s[1];
    o.frame(s, e); CHECK(e[1].kind == Kind::Hit && e[0].kind == Kind::None);
    CHECK(memcmp(&copy0, &s[0], sizeof copy0) == 0 && memcmp(&copy1, &s[1], sizeof copy1) == 0);
    o.frame(s, e); CHECK(e[1].kind == Kind::None);
    s[1].y = 1500;
    o.frame(s, e); CHECK(e[1].kind == Kind::Launch);
    o.frame(s, e); CHECK(e[1].kind == Kind::None);
    o.reset(); s[0] = idle(); s[1] = idle(); s[0].active = true;
    o.frame(s, e); s[1].new_move = true; s[1].can_act = false;
    o.frame(s, e); CHECK(e[1].kind == Kind::Block && e[1].big < rumble::effect(Kind::Hit).big);
    o.reset(); s[0] = idle(); s[1] = idle(); s[1].cls = 12; s[1].can_act = false;
    o.frame(s, e); s[1].hp -= 10; s[1].cls = 0x10000;
    o.frame(s, e); CHECK(e[1].kind == Kind::Counter);
    s[1].hp -= 25;
    o.frame(s, e); CHECK(e[1].kind == Kind::Heavy);
    s[1].hp = 0;
    o.frame(s, e); CHECK(e[1].kind == Kind::KO && e[1].ms >= 500);
    o.frame(s, e); CHECK(e[1].kind == Kind::None);
    s[1] = idle(); o.frame(s, e); CHECK(e[1].kind == Kind::None);
    s[1].hp -= 10; o.frame(s, e); CHECK(e[1].kind == Kind::Hit);
    o.reset(); s[0] = idle(); s[1] = idle(); o.frame(s, e);
    s[0].hp -= 5; s[1].hp -= 9; o.frame(s, e);
    CHECK(e[0].kind == Kind::Hit && e[1].kind == Kind::Hit);
    CHECK(rumble::port_for(0,false,1,5) == 0 && rumble::port_for(1,false,0,5) == 1);
    CHECK(rumble::port_for(0,true,1,5) == -1 && rumble::port_for(1,true,1,5) == 5);
    CHECK(rumble::port_for(1,true,1,7) == -1 && rumble::port_for(1,true,1,-1) == -1);
    CHECK(rumble::native_port_for(1,false,false,17,5,true,1,4) == 4);
    CHECK(rumble::native_port_for(0,false,false,17,5,true,1,4) == -1);
    CHECK(rumble::native_port_for(0,false,false,17,6,false,1,4) == 0);
    CHECK(rumble::native_port_for(0,false,false,17,8,false,1,4) == 0);
    CHECK(rumble::native_port_for(0,true,false,17,5,false,1,4) == -1);
    CHECK(rumble::native_port_for(0,false,true,17,5,false,1,4) == -1);
    CHECK(rumble::native_port_for(0,false,false,16,5,false,1,4) == -1);
    CHECK(rumble::native_port_for(0,false,false,17,9,false,1,4) == -1);
}

static void delayed_reactions()
{
    using rumble::Kind;
    for (int delay = 1; delay <= 3; ++delay) {
        rumble::Observer observer;
        training::Sample s[2] = {idle(),idle()};
        rumble::Effect out[2];
        s[0].active = true; s[1].cls = 12; s[1].can_act = false;
        observer.frame(s,out);
        s[1].hp -= 25;
        observer.frame(s,out); CHECK(out[1].kind == Kind::Heavy);
        for (int n = 1; n < delay; ++n) { observer.frame(s,out); CHECK(out[1].kind == Kind::None); }
        s[1].new_move = true; s[1].cls = 0x10000;
        observer.frame(s,out); CHECK(out[1].kind == Kind::None);
        s[1].y = 1500;
        for (int held = 0; held < 8; ++held) {
            observer.frame(s,out); CHECK(out[1].kind == Kind::None); // held reaction never repeats or downgrades heavy to launch
        }
    }
    rumble::Observer observer;
    training::Sample s[2] = {idle(),idle()}; rumble::Effect out[2];
    s[0].active = true; s[1].cls = 12; s[1].can_act = false;
    observer.frame(s,out); s[1].hp -= 25;
    observer.frame(s,out); CHECK(out[1].kind == Kind::Heavy);
    s[1].hp -= 5; s[1].new_move = true; s[1].cls = 0x10000;
    observer.frame(s,out); CHECK(out[1].kind == Kind::Counter); // genuine new damage is never deduplicated

    observer.reset(); s[0] = idle(); s[1] = idle(); s[0].active = true;
    observer.frame(s,out); s[1].hp -= 8; s[1].cls = 0x10000; s[1].can_act = false;
    observer.frame(s,out); CHECK(out[1].kind == Kind::Hit);
    s[1].new_move = true; s[1].y = 1500;
    observer.frame(s,out); CHECK(out[1].kind == Kind::Launch); // delayed reaction can still upgrade a light impact
    observer.frame(s,out); CHECK(out[1].kind == Kind::None);

    observer.reset(); s[0] = idle(); s[1] = idle(); s[0].active = true;
    observer.frame(s,out); s[1].new_move = true; s[1].cls = 0x10000; s[1].can_act = false;
    observer.frame(s,out); CHECK(out[1].kind == Kind::Hit); // fresh zero-damage stun remains a contact
    for (int held = 0; held < 8; ++held) { observer.frame(s,out); CHECK(out[1].kind == Kind::None); }
}

static void put32(unsigned a, unsigned v) { v = _byteswap_ulong(v); memcpy(vm_base+a, &v, 4); }
static void put16(unsigned a, unsigned v) { uint16_t b = _byteswap_ushort((uint16_t)v); memcpy(vm_base+a, &b, 2); }
static const unsigned fighter[2] = {0x10090030, 0x10090900};
static void hp(int p, unsigned v) { put16(fighter[p]+0x6BC, v); }
static void ready(int p)
{
    put32(fighter[p]+0x220, 0x01000001); put32(fighter[p]+0x21C, 1);
    put32(fighter[p]+0x20C, 0); put32(fighter[p]+0x214, 0); put32(fighter[p]+0x15C, 0);
    put32(fighter[p]+0x168, 0x80010000); put32(fighter[p]+0x734, 0x44898000); hp(p,150);
}
static void boundary_readonly()
{
    unsigned char before[0x6000];
    memcpy(before, vm_base+0x1008E000, sizeof before);
    t5_rumble_frame();
    CHECK(memcmp(before,vm_base+0x1008E000,sizeof before) == 0);
}
static void glue()
{
    vm_base = (uint8_t*)VirtualAlloc(nullptr,0x11000000,MEM_RESERVE,PAGE_NOACCESS);
    CHECK(vm_base != nullptr);
    CHECK(VirtualAlloc(vm_base+0x1008E000,0x6000,MEM_COMMIT,PAGE_READWRITE) != nullptr);
    put32(0x1008F070,17); put32(0x1008EBAC,4); put32(0x1009322C,5);
    ready(0); ready(1); boundary_readonly(); CHECK(calls.empty());
    t5_rumble_shutdown_if_used(); CHECK(shutdowns == 0);
    hp(1,142); boundary_readonly(); CHECK(calls.size() == 1 && calls.back().port == 1 && calls.back().big == 96);
    t5_rumble_shutdown_if_used(); CHECK(shutdowns == 1);
    boundary_readonly(); CHECK(calls.size() == 1);
    for (int n = 0; n < 3; ++n) boundary_readonly(); // a separate block comes after hit recovery, not its delayed flags
    put32(fighter[0]+0x214,0x10000); boundary_readonly();
    put32(fighter[1]+0x20C,0x01000000); put32(fighter[1]+0x220,0); put32(fighter[1]+0x21C,0);
    boundary_readonly(); CHECK(calls.back().big == 24 && calls.back().port == 1);
    ready(0); ready(1); boundary_readonly();
    np::fake_mode = np::Mode::Join; np::fake_slot = 1; np::fake_port = 5;
    size_t n = calls.size(); hp(0,140); boundary_readonly(); CHECK(calls.size() == n);
    hp(1,140); boundary_readonly(); CHECK(calls.back().port == 5);
    np::fake_mode = np::Mode::Local; hp(0,130); boundary_readonly(); CHECK(calls.back().port == 0);
    hp(1,0); put32(0x1009322C,6); boundary_readonly(); CHECK(calls.back().ms == 750);
    n = calls.size(); put32(0x1009322C,9); ready(0); ready(1); boundary_readonly();
    hp(1,100); boundary_readonly(); CHECK(calls.size() == n);
    np::fake_replay = true; put32(0x1009322C,5); hp(1,50); boundary_readonly(); CHECK(calls.size() == n && stops == 1);
    np::fake_replay = false; boundary_readonly(); CHECK(calls.size() == n);
    cover = true; boundary_readonly(); CHECK(stops == 2);
    cover = false; boundary_readonly();
    n = calls.size(); put32(0x10092EA0,1); boundary_readonly(); CHECK(stops == 3);
    hp(1,25); boundary_readonly(); CHECK(calls.size() == n);
    put32(0x10092EA0,0); boundary_readonly(); CHECK(calls.size() == n);
    // Offline Arcade, Ghost, Survival, Practice and unknown modes have no human P2.
    for (unsigned type : {0u, 1u, 9u, 10u, 99u, 4u}) {
        put32(0x1008EBAC,type); ready(0); ready(1); boundary_readonly();
        n = calls.size();
        hp(0,140); hp(1,140); boundary_readonly();
        CHECK(calls.size() == n + (type == 4 ? 2 : 1));
        CHECK(calls[n].port == 0);
        if (type == 4) CHECK(calls[n+1].port == 1);
    }
    VirtualFree(vm_base,0,MEM_RELEASE); vm_base = nullptr;
}

static void native_lifetime()
{
    vm_base = (uint8_t*)VirtualAlloc(nullptr,0x11000000,MEM_RESERVE,PAGE_NOACCESS);
    CHECK(vm_base != nullptr);
    CHECK(VirtualAlloc(vm_base+0x1008E000,0x6000,MEM_COMMIT,PAGE_READWRITE) != nullptr);
    put32(T5A(0x1008F070u),17); put32(T5A(0x10092EA0u),0); put32(T5A(0x1009322Cu),5);
    boundary_readonly(); CHECK(calls.empty() && stops == 0);
    put32(T5A(0x10092EA0u),1); boundary_readonly(); CHECK(calls.empty() && stops == 1);
    put32(T5A(0x10092EA0u),0); boundary_readonly(); CHECK(calls.empty() && stops == 1);
    put32(T5A(0x1009322Cu),8); boundary_readonly(); CHECK(calls.empty() && stops == 1);
    put32(T5A(0x1009322Cu),9); boundary_readonly(); CHECK(calls.empty() && stops == 2);
    put32(T5A(0x1009322Cu),5); boundary_readonly(); CHECK(calls.empty() && stops == 2);
    np::fake_replay = true; boundary_readonly(); CHECK(calls.empty() && stops == 3);
    VirtualFree(vm_base,0,MEM_RELEASE); vm_base = nullptr;
}

int main(int argc,char** argv)
{
    if (argc > 2 && !strcmp(argv[2],"monitor")) { native_lifetime(); }
    else if (argc > 1 && !strcmp(argv[1],"off")) { t5_rumble_frame(); CHECK(calls.empty()); }
    else if (argc > 1 && !strcmp(argv[1],"replay")) { np::fake_replay=true; t5_rumble_frame(); CHECK(calls.empty()); }
    else if (argc > 1 && !strcmp(argv[1],"cover")) { cover=true; t5_rumble_frame(); CHECK(calls.empty()); }
    else if (argc > 1) { t5_rumble_frame(); CHECK(calls.empty()); } // recognized non-US ELF, null VM
    else { logic(); delayed_reactions(); glue(); }
    printf("PASS %u checks\n",checks);
}
