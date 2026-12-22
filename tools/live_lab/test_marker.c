#include "marker.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    live_marker m;
    uint64_t out[LIVE_MAX_MARKS];
    live_init(&m);
    assert(live_shutter(&m, 5000, true) == MARK_NOT_RECORDING);
    assert(live_record_start(&m, 10000));
    assert(!live_record_start(&m, 10500));
    assert(live_shutter(&m, 11000, true) == MARK_TOO_EARLY);
    assert(live_shutter(&m, 11080, false) == MARK_DUPLICATE);
    assert(live_shutter(&m, 12000, true) == MARK_OK);
    assert(live_shutter(&m, 12020, true) == MARK_DUPLICATE);
    assert(live_shutter(&m, 12050, false) == MARK_DUPLICATE);
    assert(live_shutter(&m, 12100, true) == MARK_DUPLICATE);
    assert(live_shutter(&m, 12110, false) == MARK_DUPLICATE);
    assert(live_shutter(&m, 14000, true) == MARK_OK);
    assert(live_shutter(&m, 14050, false) == MARK_DUPLICATE);
    assert(live_shutter(&m, 15900, true) == MARK_OK);
    assert(live_record_stop(&m, 16000, out) == 2);
    assert(out[0] == 2000 && out[1] == 4000);
    puts("PASS: idle, repeated start, early marker, held shutter, debounce, two valid marks, insufficient tail");
    assert(live_record_start(&m, 20000));
    assert(live_shutter(&m, 22000, true) == MARK_OK);
    live_abort(&m);
    assert(live_record_stop(&m, 25000, out) == 0);
    assert(live_record_start(&m, 26000));
    assert(live_shutter(&m, 28000, true) == MARK_OK);
    assert(live_shutter(&m, 27000, false) == MARK_NOT_RECORDING);
    assert(live_record_stop(&m, 30000, out) == 0);
    puts("PASS: aborted recording, non-monotonic timestamps, no stale data");
    assert(live_record_start(&m, 0));
    for (size_t i=0; i<LIVE_MAX_MARKS; ++i) {
        assert(live_shutter(&m, 1500+i*300, true) == MARK_OK);
        assert(live_shutter(&m, 1501+i*300, false) == MARK_DUPLICATE);
    }
    assert(live_shutter(&m, 1500+LIVE_MAX_MARKS*300, true) == MARK_FULL);
    assert(live_record_stop(&m, 1500+LIVE_MAX_MARKS*300+1500, out) == LIVE_MAX_MARKS);
    puts("PASS: fixed memory capacity and bounded marker queue");
    puts("ALL HOST MARKER TESTS PASSED");
}
