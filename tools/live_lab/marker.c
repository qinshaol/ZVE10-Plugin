/* Portable experimental marker core. No Sony firmware calls, no camera I/O.
 * The caller supplies a monotonic time and confirmed recording transitions.
 * Serialize calls on one worker thread. The core never intercepts/owns S2. */
#include "marker.h"
#include <string.h>

void live_init(live_marker *m) {
    memset(m, 0, sizeof(*m));
    m->state = LIVE_IDLE;
}
void live_abort(live_marker *m) {
    live_init(m);
    m->state = LIVE_INVALID;
}
bool live_record_start(live_marker *m, uint64_t now_ms) {
    if (m->state == LIVE_RECORDING) return false;
    live_init(m);
    m->state = LIVE_RECORDING;
    m->start_ms = m->last_ms = now_ms;
    return true;
}
live_result live_shutter(live_marker *m, uint64_t now_ms, bool pressed) {
    if (m->state != LIVE_RECORDING) return MARK_NOT_RECORDING;
    if (now_ms < m->last_ms) {
        live_abort(m);
        return MARK_NOT_RECORDING;
    }
    m->last_ms = now_ms;
    if (!pressed) {
        m->s2_down = false;
        return MARK_DUPLICATE;
    }
    if (m->s2_down) return MARK_DUPLICATE;
    m->s2_down = true;
    uint64_t relative_ms = now_ms - m->start_ms;
    if (relative_ms < LIVE_HALF_MS) return MARK_TOO_EARLY;
    if (m->count && relative_ms - m->marks[m->count - 1] < 250u)
        return MARK_DUPLICATE;
    if (m->count >= LIVE_MAX_MARKS) return MARK_FULL;
    m->marks[m->count++] = relative_ms;
    return MARK_OK;
}
size_t live_record_stop(live_marker *m, uint64_t now_ms, uint64_t out[LIVE_MAX_MARKS]) {
    if (m->state != LIVE_RECORDING || now_ms < m->last_ms) {
        live_abort(m);
        return 0;
    }
    uint64_t duration = now_ms - m->start_ms;
    size_t n = 0;
    for (size_t i = 0; i < m->count; ++i)
        if (duration >= m->marks[i] && duration - m->marks[i] >= LIVE_HALF_MS)
            out[n++] = m->marks[i];
    live_init(m);
    return n;
}
