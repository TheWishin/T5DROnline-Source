/*
 * "Arcade 4:3" (PS3_PICTURE=arcade, docs/PICTURE_FORMAT.md "Arcade 4:3"): which screen is up.
 *
 * The picture format is the renderer's business alone (ps3recomp patch 0134, libs/video/rsx_hud43.h): the
 * game draws its 16:9 screen as ever and the renderer places the 2D draws for the middle 4:3. The one thing
 * it cannot always see is which screen it is looking at -- a fight (the top HUD goes to the arcade's
 * places), the character select (the grid has to fit) or anything else. It knows a fight by its life bars
 * and the select by its grid; for the screens without either (the versus screen, intros, replays) the game
 * adds a hint when it knows the mode. t5_hud43_frame() runs at the top of each frame
 * (t5_hooks.cpp on_frame_start, never in a re-simulated frame), reads the mode manager's current mode
 * (guest memory, READ ONLY) and tells the renderer. Nothing is written to guest memory and nothing the
 * simulation or the state hash reads depends on it: two PCs with different picture formats stay in sync.
 */
#include <cstdint>

extern "C" void rsx_live_draw_set_hud43_scene(int scene);   /* ps3recomp patch 0134 (libs/video/rsx_live_draw.c) */
extern "C" uint32_t t5_df_mode_cur(void);                   /* src/directfight/df_fight.cpp: 0 = not known yet */

extern "C" void t5_hud43_frame(void)
{
    static int last = -2;
    const uint32_t mode = t5_df_mode_cur();
    /* the game mode, the select mode (df_fight.cpp); 0 = the mode manager is not known in this process
     * (plain offline play): no hint, the renderer goes by what is drawn */
    const int scene = mode == 4u ? 1 : mode == 6u ? 2 : (mode == 0u || mode == 0xFFFFFFFFu) ? -1 : 0;
    if (scene != last) { last = scene; rsx_live_draw_set_hud43_scene(scene); }
}
