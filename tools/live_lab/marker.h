#ifndef LIVE_LAB_MARKER_H
#define LIVE_LAB_MARKER_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define LIVE_HALF_MS 1500u
#define LIVE_MAX_MARKS 32u
typedef enum { LIVE_IDLE, LIVE_RECORDING, LIVE_INVALID } live_state;
typedef enum { MARK_OK, MARK_NOT_RECORDING, MARK_TOO_EARLY, MARK_DUPLICATE, MARK_FULL } live_result;
typedef struct {
    live_state state;
    uint64_t start_ms, last_ms;
    uint64_t marks[LIVE_MAX_MARKS];
    size_t count;
    bool s2_down;
} live_marker;
void live_init(live_marker *m);
bool live_record_start(live_marker *m, uint64_t now_ms);
live_result live_shutter(live_marker *m, uint64_t now_ms, bool pressed);
size_t live_record_stop(live_marker *m, uint64_t now_ms, uint64_t out[LIVE_MAX_MARKS]);
void live_abort(live_marker *m);
#endif
