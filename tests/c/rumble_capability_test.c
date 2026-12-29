/* Exercise the actual cellPad HLE capability writers on synthetic host devices
 * and a private guest-memory buffer. No device enumeration or output threads. */
#include "pad_host_win32.c"
#include "pad_rumble_win32.c"
#include "cellPad.c"
#include <stddef.h>
#include <assert.h>
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "winmm.lib")
volatile int g_lat_log_on = 0;
int lat_log_init(void) { return 0; }
void lat_log_(char kind, const char* fmt, ...) { (void)kind; (void)fmt; }
static uint8_t guest[8192];
uint8_t* vm_base = guest;
int g_resv_store_active;
uint32_t g_ww_lo, g_ww_hi;
void ppu_resv_break_store(uint64_t ea) { (void)ea; }
int spu_coh_is_reserved(uint32_t ea) { (void)ea; return 0; }
void spu_lockline_lock(void) {}
void spu_lockline_unlock(void) {}
void spu_coh_notify_write(uint32_t ea) { (void)ea; }
void spu_coh_notify_write_from_ppu(uint32_t ea) { (void)ea; }
void ps3_ww_report_inline(uint32_t a, uint64_t v, int w) { (void)a; (void)v; (void)w; }
int ps3_sysui_pad_swallow(uint32_t port, uint32_t buttons) { (void)port; (void)buttons; return 0; }
static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static BOOL CALLBACK no_devices(PINIT_ONCE once, PVOID p, PVOID* context)
{ (void)once; (void)p; (void)context; return TRUE; }
static void add_device(int index, int kind, int port, int analog, int mapped)
{
    PadDev* d = &g_dev[index];
    d->kind = kind; d->port = port; d->analog_axes = analog;
    d->xi = 0;
    memset(d->bind.axis, -1, sizeof d->bind.axis);
    if (mapped) d->bind.axis[0] = 0;
}

static unsigned char first[8192];
static void query_all(void)
{
    memset(guest, 0xA5, sizeof guest);
    for (unsigned p = 0; p < 7; ++p) {
        assert(cellPadGetCapabilityInfo(p, (CellPadCapabilityInfo*)(uintptr_t)(0x100 + p * 256)) == CELL_OK);
        vm_write32(0x1E00 + p * 4, cellPadInfoPressMode(p));
    }
    assert(cellPadGetInfo2((CellPadInfo2*)(uintptr_t)0x1000) == CELL_OK);
    assert(cellPadPeriphGetInfo((CellPadPeriphInfo*)(uintptr_t)0x1200) == CELL_OK);
}
int main(void)
{
    CHECK(InitOnceExecuteOnce(&g_init_once, no_devices, NULL, NULL));
    LARGE_INTEGER f; QueryPerformanceFrequency(&f); g_qpf = f.QuadPart;
    s_pad_initialized = 1; s_max_connect = 7;
    g_cfg.devices = 1; g_cfg.kb_port = 0; g_cfg.kb2_port = -1; g_cfg.background = 1;
    /* Keep the same connected guest ports; change only physical controllers. */
    for (int p = 1; p < 7; ++p) add_device(p-1, DEV_XINPUT, p, 1, 1);
    assign_ports(); query_all(); memcpy(first, guest, sizeof first);
    /* Drivers can leave XINPUT_CAPABILITIES entirely zero on a working
     * slot. Route every slot on the port, without changing the virtual DS3. */
    add_device(0, DEV_XINPUT, 1, 0, 0);
    add_device(1, DEV_XINPUT, 1, 0, 0);
    g_dev[0].xi = 1; g_dev[1].xi = 3;
    assign_ports();
    CHECK(routes[1] == ((1 << 1) | (1 << 3)));
    CHECK(!routes[2]);
    g_dev[1].kind = 0;
    assign_ports();
    CHECK(routes[1] == (1 << 1));
    for (int p = 1; p < 7; ++p) {
        int kind = p % 3 == 0 ? DEV_HID : DEV_DINPUT;
        add_device(p-1, kind, p, p % 2, p % 2);
    }
    assign_ports(); query_all();
#ifdef RUMBLE_EXPECT_DIFFERENT
    CHECK(memcmp(first, guest, sizeof first) != 0);
    printf("BEFORE: guest answers differ for different hardware\n");
#else
    CHECK(memcmp(first, guest, sizeof first) == 0);
    for (unsigned p = 0; p < 7; ++p) {
        CHECK(vm_read32(0x100 + p * 256) == 31);
        for (unsigned i = 1; i < CELL_PAD_MAX_CODES; ++i) CHECK(vm_read32(0x100 + p * 256 + i * 4) == 0);
        CHECK(vm_read32(0x1E00 + p * 4) == 1);
        CHECK(vm_read32(0x1000 + offsetof(CellPadInfo2, device_capability) + p * 4) == 31);
        CHECK(vm_read32(0x1200 + offsetof(CellPadPeriphInfo, device_capability) + p * 4) == 31);
    }
    /* Capability queries report the same virtual DS3 for an absent host port. */
    g_dev[5].kind = 0; assign_ports();
    CHECK(cellPadGetCapabilityInfo(6, (CellPadCapabilityInfo*)(uintptr_t)0x100) == CELL_OK);
    CHECK(vm_read32(0x100) == 31 && cellPadInfoPressMode(6) == 1);
    CHECK(cellPadSetPressMode(0, 1) == CELL_OK);
    CHECK(cellPadInfoPressMode(0) == 1);
    CHECK(cellPadGetCapabilityInfo(7, (CellPadCapabilityInfo*)(uintptr_t)0x100) == CELL_PAD_ERROR_INVALID_PARAMETER);
    CHECK(cellPadGetCapabilityInfo(0, NULL) == CELL_PAD_ERROR_INVALID_PARAMETER);
    CHECK(!worker && !wake_event && !worker_done);
    printf("AFTER: byte-identical guest answers, all seven ports, mixed hardware\n");
#endif
    printf("PASS %u checks\n", checks);
    return 0;
}
