/*
 * The fight's simulation state in guest memory: the state set, its per-frame
 * hash and the undo-log snapshots (docs/ROLLBACK.md sections 1 and 7).
 *
 * All of it is driven from the main thread at the frame boundary. The kernel's
 * write watch (PS3_VM_WRITE_WATCH=1) supplies the pages written since the
 * previous boundary; one pass over them updates the incremental hash, appends
 * each page's pre-image (from a shadow copy of the state set) to the undo log
 * of the frame that just ran and refreshes the shadow. Rolling back k frames
 * applies k undo logs, newest first. No full copies after the initial shadow.
 */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <vector>
#include <string>

namespace rb {

struct Range { uint32_t base, len; };
/* A list of ranges as rb_state.cpp hands it out. Its lists (kSave, kExclude, kKeepLive, kHashExclude, kMask, kGame,
 * kGameSkip) are function-local statics, built the first time one is asked for: the entries that are addresses of
 * the game program (T5REG) are translated then, never by a static constructor, whose turn would depend on the
 * link order (src/platform/t5_addr.h "addresses as constants"). */
template <class T> struct ListOf {
    const T* p; size_t n;
    const T* begin() const { return p; }
    const T* end() const { return p + n; }
    const T& operator[](size_t i) const { return p[i]; }
    size_t size() const { return n; }
};
using Ranges = ListOf<Range>;

/* The state set S (kSave), the exclusions E (kExclude: written asynchronously by other threads, neither restored
 * nor hashed) and the restored-but-not-hashed ranges (kHashExclude). */
Ranges state_save_ranges();
Ranges state_exclude_ranges();
Ranges state_hash_exclude_ranges();
bool excluded_page(uint32_t ea);
uint32_t state_job_pages();        /* heap pages the SPURS jobs fill completely: left out of the state */
bool hash_excluded_page(uint32_t ea);
void state_add_hash_exclude(uint32_t ea, uint32_t len);   /* T5_RB_HASH_EXCLUDE */
/* A range written by another thread (neither saved, restored nor hashed from
 * now on; e.g. a streaming buffer the HLE reports). Returns false if known. */
bool state_add_exclude(uint32_t ea, uint32_t len);
void state_add_mask(uint32_t ea, uint32_t len);           /* a word masked out of the hash */

/* Allocate the tables, the shadow (a copy of S taken now) and the undo ring.
 * Call once at a frame boundary before the first commit. */
void     state_init();
bool     state_ready();

/* At the boundary of logical frame f (frame f-1 has just run): scan the dirty
 * pages, update the hash, record frame f-1's undo log, refresh the shadow.
 * on_page (optional) sees every dirty state page with its new hash.
 * Returns the number of dirty state pages; ms gets the time spent. */
uint32_t state_commit(uint32_t f, void (*on_page)(uint32_t ea, uint64_t h), double* ms);

/* Rehash every page of S (the hash is incremental otherwise). */
void     state_hash_full();
uint64_t state_hash();
uint64_t state_page_hash(uint32_t ea);
/* T5_RB_PAGELOG (tests; docs/ROLLBACK.md section 36): the hash of every page of the saved ranges as guest memory is
 * now, written as { u64 address | 1 when the page is left out of the rollback state, u64 hash } records. Two runs of
 * one scripted match can then be compared page by page -- the whole state, not only what the peers compare. */
uint32_t state_pages_write(void* file);
void state_pages(std::vector<uint64_t>& records);   /* the same records in memory (T5_RB_NET_SELFCHECK) */
/* The gameplay hash: the match state the netplay desync check compares
 * (src/netplay/t5_hooks.cpp kDefaultHash: pad blocks, input ring, frame
 * clock, random generators, round state, both fighters -- ~25 KB), computed
 * on demand. Unlike the full-state hash it is independent of whether a
 * frame was drawn, so it is the verdict of the draw-cut test and what the
 * peers compare. */
uint32_t state_cross_program_unresolved();
void state_set_cross_program_hash(bool on);  /* negotiated live policy, or the policy recorded in format 9 */
uint64_t state_game_hash();
/* The bytes the gameplay hash covers, in region order (for desync dumps);
 * returns the byte count, at most cap. */
uint32_t state_game_bytes(uint8_t* out, uint32_t cap);
std::string state_game_layout(uint32_t bytes, uint64_t hash);  /* sidecar for these exact serialized bytes */
uint64_t hash_page(uint32_t ea);
/* The full-state per-page hash (test mode); off: commits and restores skip it. */
void     state_set_page_hashing(bool on);
/* "N commits: x ms each (write watch, page copies), pages each (per range)"; reset clears the sums. */
void     state_commit_stats(char* out, size_t cap, bool reset);

/* Roll the state back from the current boundary f to the boundary of frame
 * `to` (to < f) by applying the undo logs of frames f-1 .. to. Returns false
 * (and does nothing) when a log that far back is no longer in the ring.
 * Afterwards the hash is the hash the run had at that boundary, and the
 * write watch is reset. pages/ms report the work done. */
bool     state_rollback(uint32_t to, uint32_t* pages, double* ms);
/* The same for the netplay loop when the boundary of `to` will never be a
 * rollback target again (its input is confirmed) -- frame-time branch: the
 * guest pages are put back, the shadow and the write watch are not; the
 * restored pages stay dirty, and the first commit after it must be a refresh
 * (state_refresh) at a boundary no later than the first one a rollback may
 * still target. Saves a page copy per restored page and a watch reset over
 * the whole state set. Falls back to state_rollback when page hashing is on. */
bool     state_rollback_lazy(uint32_t to, uint32_t* pages, double* ms);
/* Bring the shadow up to the guest state now without recording an undo log
 * (the frames since the last commit can never be rolled back to). */
void     state_refresh(double* ms);
/* "N restores: pages each (draw lists, render scratch, the rest)"; reset clears the sums. */
void     state_restore_stats(char* out, size_t cap, bool reset);
uint32_t state_oldest_frame();       /* the oldest boundary a rollback can reach */
/* every undo log from the newest down to boundary `to` is there (a rollback to
 * `to` would succeed); after a lazy re-simulation the boundaries before its
 * refresh are not (state_rollback_lazy) */
bool     state_reachable(uint32_t to);
void     state_drop_logs();          /* forget every undo log (a barrier: no rollback past now) */
void     state_reset();              /* a new netplay session (persistent game): no logs, frame numbers from 0, shadow brought up to date */
uint32_t state_log_pages(uint32_t f); /* pages in frame f's undo log (0 when gone) */

/* Pointer into the shadow copy (the state as of the last commit), or null. */
const uint8_t* state_shadow(uint32_t ea);

/* Full replay checkpoint. Call only on the main thread after draining loaders
 * and geometry workers, at the same frame boundary on capture and restore.
 * Unlike undo logs this includes render/job output: it survives scene barriers.
 * Runtime handles, CPU context, reader semaphores and host driver state belong
 * to the caller's checkpoint. Invalid snapshots never modify guest memory. */
bool state_capture(std::vector<uint8_t>* out);
/* Append the same T5S2 blob directly into an enclosing checkpoint, retaining
 * the destination's capacity. Main thread only, like state_capture. */
size_t state_capture_size();
bool state_capture_append(std::vector<uint8_t>* out);
/* Overwrite an already initialized reusable buffer at offset, then truncate to
 * the snapshot's end. Retaining the buffer's size between captures avoids
 * zero-filling a full state before copying it. */
bool state_capture_at(std::vector<uint8_t>* out, size_t offset);
/* Viewer-only delta producer. begin invalidates its baseline; call again when
 * the worker discards a generation or a submitted capture cannot be consumed.
 * T5S2 is a complete state; T5D2 has the same header/exclusions and a sorted
 * subset of changed pages. Materialize deltas on the worker before compression.
 * Shared rollback watches are observed without resetting them. Lockstep owns
 * its watch and resets it only after a successful capture. */
void state_checkpoint_begin(bool shared_rollback_watch);
bool state_checkpoint_capture_at(std::vector<uint8_t>* out, size_t offset);
bool state_restore(const std::vector<uint8_t>& snapshot);

} // namespace rb
