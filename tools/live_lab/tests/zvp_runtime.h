#pragma once
#include "zvp_video_meta.h"
typedef struct { bool guard_cleared; } zvp_runtime_t;
typedef struct { bool valid, recording; } zvp_shoot_state_t;
typedef struct { int mode, kelvin, shift_ab, shift_gm; } zvp_wb_state_t;
extern zvp_shoot_state_t input;
static inline zvp_runtime_t *zvp_runtime_get(void) { return NULL; }
static inline void zvp_bridge_read_shoot_state(zvp_shoot_state_t *s) { *s=input; }
static inline bool zvp_bridge_wb_read(zvp_wb_state_t *s) { (void)s; return false; }
static inline bool zvp_bridge_picture_profile_read(int *p) { (void)p; return false; }
static inline bool zvp_bridge_pp_value_read(int i, int *p) { (void)i; (void)p; return false; }
static inline void zvp_logf(const char *fmt, ...) { (void)fmt; }
#define ZVP_FSYS_ERR_INVALID_PATH (-9)
int zvp_hal_write_sd_file(const char *,const char *,const char *,size_t);
static inline void zvp_hal_m4root_baseline_mark(zvp_clip_baseline_t *b,const char *p) {
 (void)b; (void)p;
}
static inline int zvp_hal_scan_m4root_clips(zvp_clip_baseline_t *b,char *s,size_t n,
                                      char *d,size_t k,uint32_t *t) {
 (void)b; (void)s; (void)n; (void)d; (void)k; (void)t; return -1;
}
