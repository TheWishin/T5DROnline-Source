// tests/test_addr_const.py: the constants a static constructor of ANOTHER file reads (addr_order_reader.cpp).
//
// kNew*: as src/ writes them since 1.2.8 -- t5game::Addr, constant-initialised with the US address and
// translated when it is read (src/platform/t5_addr.h "addresses as constants").
// kOld*: as src/ wrote them in 1.2.1 .. 1.2.7 -- a plain value that this file's own static initialiser fills in.
// Whether the reader sees it or a zero depends on which file's initialisers run first, i.e. on the link order:
// rb_icall.cpp's skip lists came after rb_hooks.cpp's and were read as zeros (docs/ROLLBACK.md section 36).
#include "../../src/platform/t5_addr.h"

extern const t5game::Addr kNewList[4] = { T5K(0x1008F070u), T5K(0x0031F778u), T5K(0x002AAD50u), T5KR(0x1074F218u, 0x10C) };
extern const t5game::Addr kNewOne = T5K(0x000AC594u);

extern const uint32_t kOldList[4] = { t5game::addr(0x1008F070u), t5game::addr(0x0031F778u), t5game::addr(0x002AAD50u),
                                      t5game::addr(0x1074F218u, 0x10C) };
extern const uint32_t kOldOne = t5game::addr(0x000AC594u);
