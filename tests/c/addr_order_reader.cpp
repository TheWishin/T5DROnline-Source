// tests/test_addr_const.py: a static constructor that reads another file's address constants, as rb_hooks.cpp's
// g_register reads rb_icall.cpp's skip lists (docs/ROLLBACK.md section 36). Linked before and after
// addr_order_lists.cpp; started with a stand-in ELF as argv[1] like the runtime (US and EU Online).
// Prints "new R/5 old R/5 zeros Z" and exits 0 when every t5game::Addr constant was right at static init.
#include "../../src/platform/t5_addr.h"
#include <stdio.h>

extern const t5game::Addr kNewList[4];
extern const t5game::Addr kNewOne;
extern const uint32_t kOldList[4];
extern const uint32_t kOldOne;

static uint32_t g_new[5], g_old[5];
static struct Reader {
    Reader()
    {
        for (int i = 0; i < 4; i++) { g_new[i] = kNewList[i]; g_old[i] = kOldList[i]; }
        g_new[4] = kNewOne; g_old[4] = kOldOne;
    }
} g_reader;

int main()
{
    static const uint32_t us[5] = { 0x1008F070u, 0x0031F778u, 0x002AAD50u, 0x1074F218u, 0x000AC594u };
    static const uint32_t len[5] = { 1, 1, 1, 0x10C, 1 };
    int nu = 0, old = 0, zeros = 0, moved = 0;
    for (int i = 0; i < 5; i++) {
        const uint32_t here = t5game::addr(us[i], len[i]);
        nu += g_new[i] == here;
        old += g_old[i] == here;
        zeros += g_old[i] == 0;
        moved += here != us[i];
    }
    printf("game %d new %d/5 old %d/5 zeros %d moved %d us %08X\n", (int)t5game::game(), nu, old, zeros, moved, kNewOne.us());
    return nu == 5 ? 0 : 1;
}
