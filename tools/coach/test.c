#include "../../src/ui/coach.h"
#include <assert.h>
#include <string.h>
int main(void){
    coach_state s;
    int lim, count=0;
    assert(coach_power(28,20,100,&lim)==8 && !lim);
    assert(coach_power(28,20,400,&lim)==32 && !lim);
    assert(coach_power(14,5,100,&lim)==64 && lim==-1);
    assert(coach_power(80,40,100,&lim)==1 && lim==1);
    for(int i=0;i<COACH_N(scenes);i++) for(int l=0;l<3;l++){
        coach_preset(&s,i,l);
        assert(apertures[s.index[APERTURE]]==scenes[i].f10);
        if(i>=7) assert(!s.index[LIGHT]);
        for(int row=0;row<ROWS;row++) for(int j=0;j<55;j++){
            coach_step(&s,row,j<27?1:-1);
            char lines[9][128];
            coach_render(&s,lines);
            for(int n=0;n<9;n++) assert(lines[n][0] && strlen(lines[n])<127);
            if(s.index[LIGHT]==1) assert(s.index[ISO_VALUE] && strstr(lines[6],"1/125 "));
            count++;
        }
    }
    printf("PASS %d navigation steps, presets and power limits\n",count);
}
