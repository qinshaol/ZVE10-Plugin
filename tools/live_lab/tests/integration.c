#include "zvp_runtime.h"
#include "live_capture.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
zvp_shoot_state_t input;
static char saved[ZVM_JSON_CAP];
static unsigned writes;
static zvp_video_meta_ctx_t ctx;
int zvp_hal_write_sd_file(const char *dir,const char *path,const char *data,size_t len) {
    (void)dir;
    if (strstr(path,".JSON")) return ZVP_FSYS_ERR_INVALID_PATH;
    assert(strstr(path,".JSN") && len<sizeof(saved));
    memcpy(saved,data,len);
    saved[len]=0;
    ++writes;
    return 0;
}
static void tick(uint64_t ms,bool valid,bool rec) {
    input=(zvp_shoot_state_t){valid,rec};
    (void)zvp_video_meta_tick(&ctx,ms,NULL,0);
}
int main(void) {
    ctx.enabled=true;
    ctx.cfg_loaded=true;
    tick(400,true,false);
    zvp_video_meta_note_mp4_write("A:/PRIVATE/M4ROOT/CLIP/C0001.MP4",2);
    tick(1000,true,true);
    live_button(3000,true);
    live_button(3550,true);
    live_button(3600,false);
    live_button(5100,true);
    live_button(5170,false);
    live_button(8500,true);
    tick(9000,true,false);
    assert(writes==1 && strstr(saved,"C0001"));
#if ZVP_LIVE_LAB
    assert(strstr(saved,"\"marks_ms\":[2000,4100]"));
#else
    assert(!strstr(saved,"live_lab"));
#endif
    puts(saved);
    char small[40];
    assert(!zvp_video_meta_build_json(&ctx,small,sizeof(small)));
    tick(9300,true,false);
    zvp_video_meta_note_mp4_write("A:/C0002.MP4",2);
    tick(9600,true,true);
    live_button(12000,true);
    tick(13000,false,false);
    assert(writes==2 && !strstr(saved,"live_lab"));
    tick(14600,true,false);
    assert(writes==2 && !strstr(saved,"live_lab"));
    tick(15000,true,false);
    tick(15500,true,true);
    live_button(17600,true);
    zvp_video_meta_note_mp4_write("A:/C0003.MP4",2);
    tick(20000,true,false);
    assert(writes==3 && strstr(saved,"C0003") && !strstr(saved,"live_lab"));
    /* A note left over from before the latest idle poll must not arm Live. */
    zvp_video_meta_note_mp4_write("A:/C0004.MP4",2);
    tick(20300,true,false);
    tick(20600,true,true);
    live_button(22600,true);
    live_button(22700,false);
    tick(24600,true,false);
    assert(writes==4 && strstr(saved,"C0004") && !strstr(saved,"live_lab"));
    /* A repeated stem is also ambiguous. */
    tick(24900,true,false);
    zvp_video_meta_note_mp4_write("A:/C0004.MP4",2);
    tick(25200,true,true);
    live_button(27200,true);
    live_button(27300,false);
    tick(29200,true,false);
    assert(writes==5 && !strstr(saved,"live_lab"));
#if ZVP_LIVE_LAB
    ctx.live_count=LIVE_MAX_MARKS;
    for(size_t i=0;i<LIVE_MAX_MARKS;i++)ctx.live_ms[i]=100000+i*300;
    char buf[ZVM_JSON_CAP];
    size_t n=zvp_video_meta_build_json(&ctx,buf,sizeof(buf));
    assert(n && n==strlen(buf) && !zvp_video_meta_build_json(&ctx,buf,n));
    assert(zvp_video_meta_build_json(&ctx,buf,n+1)==n);
#endif
    return 0;
}
