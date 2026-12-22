/* SPDX-License-Identifier: GPL-3.0-only
 * Read-only shooting guide. No camera API, writes, persistence or metering. */
#ifndef ZVP_COACH_H
#define ZVP_COACH_H
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
typedef struct {
    const char *name, *focus, *tip;
    int f10, speed, kelvin, intensity;
} coach_scene;
static const coach_scene scenes[] = {
 {"室内人像","AF-C 人眼","让脸转向窗边，人物离开背景。",18,160,4200,25},
 {"窗边逆光","AF-C 人眼","先保留窗外亮部，再补亮暗侧脸。",20,250,5500,45},
 {"暖光餐厅","AF-C 人眼","避开正上方的灯，让脸朝向亮处。",18,125,3200,15},
 {"夜景人像","AF-C 人眼","先找亮招牌，人物站到光线边缘。",14,160,4000,30},
 {"双人合影","AF-C 人眼","两张脸尽量与镜头保持相同距离。",32,200,4500,40},
 {"日间扫街","AF-C 跟踪","等人物走进光里，移动时提高快门。",40,500,5600,70},
 {"美食静物","AF-S 单点","对焦食物前部，用侧后光表现纹理。",28,125,4500,20},
 {"展馆静物","AF-S 单点","隔玻璃时贴近拍摄，留意禁拍标识。",22,100,4800,20},
 {"飞鸟抓拍","AF-C 跟踪","优先保住翅膀细节，30mm 可拍环境。",28,1600,5600,0}
};
static const int apertures[]={14,16,18,20,22,25,28,32,35,40,45,50,56,63,71,80,90,100,110,130,140,160};
static const int isos[]={0,100,200,400,800,1600,3200,6400};
static const int distances[]={5,6,8,10,12,15,18,20,25,30,40,50};
static const char *const lights[]={"自然光","iM30 直闪","C10 常亮"};
static const char *const issues[]={"试拍前","脸偏暗","脸过亮","人物模糊","背景太暗","肤色偏黄"};
static const char *const advice[][3]={
 {"看脸部亮度和高光，再微调曝光。","关闭静音拍摄，热靴触发，光引闪关。","从侧前方 45 度略高于眼睛的位置打光。"},
 {"自动 ISO 可加 0.3 EV，固定 ISO 可提高一挡。","闪光加一挡，满功率时靠近或开大光圈。","亮度加 10 个百分点，或把灯移近。"},
 {"自动 ISO 减 0.3 EV，固定 ISO 降低或收光圈。","闪光减一挡，最低挡仍过亮就收光圈。","亮度减 10 个百分点，或把灯移远。"},
 {"快门速度提高一倍，再检查合焦位置。","快门可试 1/160 秒，避免环境光拖影。","加亮补光，快门速度提高一倍。"},
 {"先提亮整体，再检查脸部是否过曝。","人物保持不动，快门试 1/80 秒。","先提高 ISO，再把灯调暗一点。"},
 {"降低相机白平衡的 K 值，避开混色灯。","避开暖色顶灯，试自动白平衡。","灯色温先贴近环境，再降低相机白平衡 K 值。"}
};
#define COACH_N(a) ((int)(sizeof(a)/sizeof((a)[0])))
enum { SCENE, LIGHT, APERTURE, ISO_VALUE, DISTANCE, ISSUE, ROWS };
typedef struct { int index[ROWS]; } coach_state;
static void coach_preset(coach_state *s,int scene,int light) {
    if(scene>=7) light=0; /* conservative venue and wildlife presets */
    *s=(coach_state){{scene,light,0,light==1,light==2?1:5,0}};
    for(int i=0;i<COACH_N(apertures);i++)
        if(apertures[i]==scenes[scene].f10) s->index[APERTURE]=i;
}
static void coach_step(coach_state *s,int row,int dir) {
    const int limits[]={COACH_N(scenes),3,COACH_N(apertures),COACH_N(isos),
                        COACH_N(distances),COACH_N(issues)};
    if(row<0 || row>=ROWS || (dir!=1 && dir!=-1)) return;
    int *v=s->index;
    if(row==DISTANCE && !v[LIGHT]) return;
    int min=(row==ISO_VALUE && v[LIGHT]==1);
    int n=limits[row]-min;
    v[row]=min+(v[row]-min+dir+n)%n;
    if(row==SCENE || row==LIGHT) coach_preset(s,v[SCENE],v[LIGHT]);
}
/* GN15 at ISO 100, direct, no modifier. Round to nearest whole stop. */
static int coach_power(int f10,int d10,int iso,int *limit) {
    double a=f10*d10/1500.0;
    double p=a*a*100.0/iso;
    *limit=p>1?1:p<1.0/64?-1:0;
    int den=1;
    while(den<64 && p*den<0.7071067811865476) den*=2;
    return den;
}
static void coach_render(const coach_state *s,char lines[9][128]) {
    const int *v=s->index;
    const coach_scene *c=&scenes[v[SCENE]];
    int light=v[LIGHT],f=apertures[v[APERTURE]],iso=isos[v[ISO_VALUE]],d=distances[v[DISTANCE]];
    int speed=light==1?125:c->speed;
    snprintf(lines[0],128,"场景  %s",c->name);
    snprintf(lines[1],128,"用光  %s",v[SCENE]>=7?"仅自然光":lights[light]);
    snprintf(lines[2],128,"光圈  F%d.%d",f/10,f%10);
    if(iso) snprintf(lines[3],128,"ISO  %d",iso);
    else snprintf(lines[3],128,"ISO  AUTO");
    snprintf(lines[4],128,"灯距  %d.%d m",d/10,d%10);
    if(!light) snprintf(lines[4],128,"灯距  无需设置");
    snprintf(lines[5],128,"反馈  %s",issues[v[ISSUE]]);
    snprintf(lines[6],128,"M   1/%d s   %s   AWB",speed,c->focus);
    if(!light) snprintf(lines[7],128,"%s",c->tip);
    else if(light==1) {
        int limit=0,den=coach_power(f,d,iso,&limit);
        snprintf(lines[7],128,"直闪 1/%d  %s",den,limit<0?"最低挡仍可能过亮":limit>0?"全功率仍可能不足":"关闭静音，先试拍");
    } else {
        int pct=(c->intensity*d*d+18)/36;
        if(pct<1) pct=1;
        snprintf(lines[7],128,"C10  %d K  %d%%  %s",c->kelvin,pct>100?100:pct,
                 pct>100?"请把灯移近":"侧前方 45 度试拍");
    }
    snprintf(lines[8],128,"%s",advice[v[ISSUE]][light]);
}
#endif
