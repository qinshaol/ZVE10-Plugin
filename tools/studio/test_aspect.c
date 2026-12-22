#include "zvp_aspect.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
 zvp_aspect_rect_t r={2,34,636,360},line[4];
 unsigned expected[]={0,0,4,2,3,4};
 assert(ZVP_ASPECT_GUIDE_COUNT==6);
 for(int i=0;i<ZVP_ASPECT_GUIDE_COUNT;i++){
  unsigned n=zvp_aspect_guide_lines((zvp_aspect_guide_t)i,&r,line);assert(n==expected[i]);
  for(unsigned j=0;j<n;j++)assert(line[j].x>=r.x&&line[j].y>=r.y&&line[j].x+line[j].w<=r.x+r.w&&line[j].y+line[j].h<=r.y+r.h);
 }
 r.w=10;assert(!zvp_aspect_guide_lines(ZVP_ASPECT_GUIDE_COUPLE,&r,line));
 zvp_aspect_ctx_t c;zvp_aspect_init(&c);c.guide=ZVP_ASPECT_GUIDE_GOLDEN;zvp_aspect_cycle_guide(&c,1);assert(c.guide==ZVP_ASPECT_GUIDE_NONE);
 puts("PASS: six composition modes and frame bounds");
}
