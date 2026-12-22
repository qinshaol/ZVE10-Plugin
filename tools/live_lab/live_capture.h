#ifndef LIVE_LAB_CAPTURE_H
#define LIVE_LAB_CAPTURE_H
#include "marker.h"
/* One camera, one active recording. Only live_button() runs outside the UI thread. */
void live_reset(void);
void live_begin(uint64_t now);
void live_button(uint64_t now, bool down);
size_t live_finish(uint64_t now, uint64_t out[LIVE_MAX_MARKS]);
#endif
