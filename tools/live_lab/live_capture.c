/* SPDX-License-Identifier: GPL-3.0-only
 * No blocking, allocation, device operations or printing on the input path.
 * A collision invalidates the session so stale button state cannot leak. */
#include "live_capture.h"
#include <stdatomic.h>

static atomic_flag busy = ATOMIC_FLAG_INIT;
static atomic_bool active = ATOMIC_VAR_INIT(false);
static live_marker session;

static bool acquire(void) {
    if (!atomic_flag_test_and_set(&busy)) return true;
    atomic_store(&active, false);
    return false;
}
static void release(void) { atomic_flag_clear(&busy); }

void live_reset(void) { atomic_store(&active, false); }

void live_begin(uint64_t now) {
    live_reset();
    if (!acquire()) return;
    live_init(&session);
    live_record_start(&session, now);
    atomic_store(&active, true);
    release();
}

void live_button(uint64_t now, bool down) {
    if (!atomic_load(&active) || !acquire()) return;
    if (atomic_load(&active) && now >= session.start_ms)
        (void)live_shutter(&session, now, down);
    release();
}

size_t live_finish(uint64_t now, uint64_t out[LIVE_MAX_MARKS]) {
    if (!atomic_exchange(&active, false) || !acquire()) return 0;
    size_t count = live_record_stop(&session, now, out);
    release();
    return count;
}
