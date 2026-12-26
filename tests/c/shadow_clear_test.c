/* Real production clear/snapshot functions; only GPU effects are simulated. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef unsigned char UINT8;
typedef struct { uintptr_t ptr; } D3D12_CPU_DESCRIPTOR_HANDLE;
typedef D3D12_CPU_DESCRIPTOR_HANDLE D3D12_GPU_DESCRIPTOR_HANDLE;
typedef int D3D12_CLEAR_FLAGS;
enum { D3D12_RESOURCE_BARRIER_TYPE_TRANSITION, D3D12_RESOURCE_BARRIER_TYPE_UAV,
 D3D12_RESOURCE_STATE_DEPTH_WRITE, D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE,
 D3D12_RESOURCE_STATE_UNORDERED_ACCESS, D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE,
 GP_DEPTHSNAP, GP_CLEAR, GP_ZCLEAR, DXGI_FORMAT_R16G16B16A16_FLOAT,
 LD_SURFACE_WRITE_CLEAR, M_SCISSOR_HORIZONTAL, M_SCISSOR_VERTICAL,
 M_COLOR_MASK, M_ZSTENCIL_CLEAR };
#define D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES (~0u)
#define D3D12_CLEAR_FLAG_DEPTH 1
#define D3D12_CLEAR_FLAG_STENCIL 2
#define RSX_CLEAR_DEPTH 1
#define RSX_CLEAR_STENCIL 2
#define RSX_CLEAR_COLOR_R 16
#define RSX_CLEAR_COLOR_G 32
#define RSX_CLEAR_COLOR_B 64
#define RSX_CLEAR_COLOR_A 128
#define LD_INVALID_SURFACE (~0u)
#define LD_SWAP_BUFFERS 0
typedef struct {
 int Type;
 struct { void* pResource; u32 Subresource; int StateBefore, StateAfter; } Transition;
 struct { void* pResource; } UAV;
} D3D12_RESOURCE_BARRIER;
typedef struct {
 void *snapshot, *tex;
 int snapshot_state, snapshot_valid, had_write, cleared;
 u32 location, offset, snapshot_w, snapshot_h;
 u64 draws, depth_both_draws;
 float scale;
} zdepth_t;
typedef struct { u32 clear; } rsx_dispatch;
typedef struct { u32 zeta_location, zeta_offset, clip_w, clip_h; } rsx_dsp_surface;
static struct {
 rsx_dispatch rsx;
 zdepth_t zdepths[1];
 struct { u32 offset, pw, ph; int fmt, post_buffer; float scale; } surfaces[1];
 void *depth, *depth_snapshot_rootsig, *depth_snapshot_pso;
 int depth_cleared;
} g;
static struct { u64 clears, clear_drop_surface; } g_ld_stats;
static u64 g_ld_a010_probe_touched;
static u32 g_ld_frames;
static int g_ld_movie_mode, s_csv_gate_open;
static FILE* s_csv_file;
static float live_depth, published_depth;
static u32 dispatches, depth_clears, stencil_clears;
static int descriptors_available = 1;
struct fake_list;
typedef struct {
 void (*ResourceBarrier)(struct fake_list*, u32, const D3D12_RESOURCE_BARRIER*);
 void (*SetPipelineState)(struct fake_list*, void*);
 void (*SetComputeRootSignature)(struct fake_list*, void*);
 void (*SetComputeRootDescriptorTable)(struct fake_list*, u32, D3D12_GPU_DESCRIPTOR_HANDLE);
 void (*Dispatch)(struct fake_list*, u32, u32, u32);
 void (*ClearDepthStencilView)(struct fake_list*, D3D12_CPU_DESCRIPTOR_HANDLE,
                              D3D12_CLEAR_FLAGS, float, UINT8, u32, const void*);
 void (*ClearRenderTargetView)(struct fake_list*, D3D12_CPU_DESCRIPTOR_HANDLE,
                             const float*, u32, const void*);
} fake_vtbl;
typedef struct fake_list { const fake_vtbl* lpVtbl; } fake_list;
static void barrier(fake_list* p, u32 n, const D3D12_RESOURCE_BARRIER* b) { (void)p; (void)n; (void)b; }
static void bind(fake_list* p, void* v) { (void)p; (void)v; }
static void table(fake_list* p, u32 n, D3D12_GPU_DESCRIPTOR_HANDLE h) { (void)p; (void)n; (void)h; }
static void dispatch(fake_list* p, u32 x, u32 y, u32 z) {
 (void)p; (void)x; (void)y; (void)z; published_depth = live_depth; dispatches++;
}
static void clear_depth(fake_list* p, D3D12_CPU_DESCRIPTOR_HANDLE h, D3D12_CLEAR_FLAGS flags,
                        float d, UINT8 s, u32 n, const void* r) {
 (void)p; (void)h; (void)s; (void)n; (void)r;
 if (flags & D3D12_CLEAR_FLAG_DEPTH) { live_depth = d; depth_clears++; }
 if (flags & D3D12_CLEAR_FLAG_STENCIL) stencil_clears++;
}
static void clear_color(fake_list* p, D3D12_CPU_DESCRIPTOR_HANDLE h, const float* c, u32 n, const void* r) {
 (void)p; (void)h; (void)c; (void)n; (void)r;
}
static const fake_vtbl vt = {barrier, bind, bind, table, dispatch, clear_depth, clear_color};
static fake_list list = {&vt};
#define LDL (&list)
static int depth_snapshot_descriptors(u32 s, D3D12_GPU_DESCRIPTOR_HANDLE* a, D3D12_GPU_DESCRIPTOR_HANDLE* b) {
 (void)s; a->ptr = b->ptr = 1; return descriptors_available;
}
static u32 ld_pxs(u32 n, float scale) { return (u32)(n * scale); }
static void ld_gp_mark(int a, u32 b, u32 c, u32 d, u32 e, int f, int h) {
 (void)a; (void)b; (void)c; (void)d; (void)e; (void)f; (void)h;
}
static void ld_bound_invalidate(void) {}
static void ld_set_main_heaps(fake_list* p) { (void)p; }
static void ld_begin_recording(void) {}
static int ld_movie_composite_ui_enabled(void) { return 0; }
static u32 current_surface(void) { return 0; }
static int rsx_live_draw_a010_probe_active(void) { return 0; }
static int ld_target_trace_enabled(void) { return 0; }
static int ld_zeta_trace_enabled(void) { return 0; }
static void ld_trace_target(const char* s, u32 a, u32 b) { (void)s; (void)a; (void)b; }
static u32 rsx_dsp_clear_zstencil(const rsx_dispatch* p) { return p->clear; }
static u32 rsx_dsp_clear_color(const rsx_dispatch* p) { (void)p; return 0; }
static u32 rsx_dsp_reg(const rsx_dispatch* p, int r) { return r == M_ZSTENCIL_CLEAR ? p->clear : 0; }
static D3D12_CPU_DESCRIPTOR_HANDLE rtv_handle(u32 s) { D3D12_CPU_DESCRIPTOR_HANDLE h = {s}; return h; }
static D3D12_CPU_DESCRIPTOR_HANDLE dsv_handle(u32 s) { return rtv_handle(s); }
static void ld_surface_note_write(u32 t, int why) { (void)t; (void)why; }
static void rsx_dsp_get_surface(const rsx_dispatch* p, rsx_dsp_surface* sf) {
 (void)p; memset(sf, 0, sizeof(*sf)); sf->clip_w = sf->clip_h = 16;
}
static u32 zdepth_get(u32 a, u32 b, u32 c, u32 d, float e) {
 (void)a; (void)b; (void)c; (void)d; (void)e; return 1;
}
#include "shadow_clear_functions.inc"
static int checks, failures;
#define CHECK(ok, why) do { checks++; if (!(ok)) { printf("FAIL: %s\n", why); failures++; } } while (0)
static void guest_clear(u32 depth24, u32 mask) {
 g.rsx.clear = (depth24 << 8) | 7u;
 sink_clear_impl(NULL, &g.rsx, mask);
}
int main(void) {
 zdepth_t* z = &g.zdepths[0];
 g.depth = g.depth_snapshot_rootsig = g.depth_snapshot_pso = (void*)1;
 g.surfaces[0].scale = z->scale = 1.0f;
 z->tex = z->snapshot = (void*)1;
 z->snapshot_w = z->snapshot_h = 16;
 z->snapshot_state = D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
 CHECK(!zdepth_snapshot(0), "no zeta does not publish");
 CHECK(!zdepth_snapshot(1), "unwritten zeta does not claim GPU contents");
 guest_clear(0xFFFFFFu, RSX_CLEAR_DEPTH | RSX_CLEAR_STENCIL);
 CHECK(depth_clears == 1 && stencil_clears == 1, "guest depth/stencil clear executes");
 CHECK(zdepth_snapshot(1), "clear-only zeta is available to its first texture reader");
 CHECK(dispatches == 1 && published_depth == 1.0f, "clear-only reader gets far-plane depth");
 CHECK(zdepth_snapshot(1) && dispatches == 1, "repeated reader reuses published clear");
 live_depth = 0.25f; z->had_write = 1; /* a synthetic depth-writing draw */
 CHECK(zdepth_snapshot(1), "drawn zeta is sampleable");
 CHECK(published_depth == 0.25f && dispatches == 2, "draw publishes once");
 CHECK(zdepth_snapshot(1) && dispatches == 2, "draw snapshot caches normally");
 guest_clear(0x7FFFFFu, RSX_CLEAR_DEPTH);
 CHECK(zdepth_snapshot(1), "clear-only pass replaces earlier drawn depth");
 CHECK(published_depth == (float)0x7FFFFFu / 16777215.0f && dispatches == 3,
       "reader sees the guest's new clear value");
 guest_clear(0xFFFFFFu, RSX_CLEAR_STENCIL);
 CHECK(zdepth_snapshot(1) && dispatches == 3, "stencil-only clear preserves depth snapshot");
 CHECK(published_depth == (float)0x7FFFFFu / 16777215.0f, "stencil-only clear leaves depth unchanged");
 guest_clear(0x3FFFFFu, RSX_CLEAR_DEPTH);
 live_depth = 0.125f; z->had_write = 1;
 CHECK(zdepth_snapshot(1) && published_depth == 0.125f && dispatches == 4,
       "clear followed by draw publishes the draw");
 guest_clear(0xBFFFFFu, RSX_CLEAR_DEPTH);
 descriptors_available = 0;
 CHECK(!zdepth_snapshot(1), "failed descriptor allocation does not return invalid old snapshot");
 descriptors_available = 1;
 CHECK(zdepth_snapshot(1) && published_depth == (float)0xBFFFFFu / 16777215.0f,
       "clear publishes after descriptor retry");
 CHECK(dispatches == 5, "one dispatch per modified depth image");
 if (failures) { printf("FAIL %d of %d checks\n", failures, checks); return 1; }
 printf("PASS %d checks\n", checks);
 return 0;
}
