/* Minimal host doubles: tests the actual UI callbacks without LVGL or a camera. */
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#define ZVP_UI_INTERNAL_H
typedef struct { void *user_data; } lv_event_t;
typedef struct { int x,y,w,h; char text[128]; void (*click)(lv_event_t *); lv_event_t event; } lv_obj_t;
typedef struct { lv_obj_t *focused_obj; } zvp_ui_t;
typedef struct { zvp_ui_t ui; } zvp_runtime_t;
typedef struct {
 void (*build)(zvp_ui_t*,lv_obj_t*);
 lv_obj_t *(*get_initial_focus)(void);
 bool (*on_key)(zvp_ui_t*,zvp_runtime_t*,uint32_t);
} zvp_ui_page_ops_t;
enum {ZVP_ACT_NAV_LEFT=1,ZVP_ACT_NAV_RIGHT=2,ZVP_ACT_NAV_ENTER=4,
      ZVP_ACT_DIAL_PREV=8,ZVP_ACT_DIAL_NEXT=16,ZVP_ACT_NAV_UP=32,ZVP_ACT_NAV_DOWN=64};
enum {LV_EVENT_CLICKED, ZVP_COLOR_WHITE, ZVP_COLOR_FOCUS_AMBER,
      ZVP_COLOR_TEXT_SUB, LV_LABEL_LONG_CLIP};
static int zvp_font_zh18, zvp_font_zh20;
static zvp_runtime_t fake;
static lv_obj_t pool[20];
static size_t used;
static zvp_runtime_t *zvp_runtime_get(void){return &fake;}
static lv_obj_t *lv_button_create(lv_obj_t *p){(void)p;assert(used<20);return &pool[used++];}
static void lv_obj_set_pos(lv_obj_t *b,int x,int y){b->x=x;b->y=y;}
static void lv_obj_set_size(lv_obj_t *b,int w,int h){b->w=w;b->h=h;}
static void lv_obj_set_width(lv_obj_t *b,int w){b->w=w;}
static void lv_label_set_long_mode(lv_obj_t *b,int m){(void)b;(void)m;}
static void zvp_ui_style_m1_card(lv_obj_t *b,bool x){(void)b;(void)x;}
static void *lv_event_get_user_data(lv_event_t *e){return e->user_data;}
static void lv_obj_add_event_cb(lv_obj_t *b,void (*fn)(lv_event_t *),int code,void *d){
 (void)code;b->click=fn;b->event.user_data=d;
}
static void zvp_ui_set_label_if_changed(lv_obj_t *b,const char *s){
 assert(strlen(s)<sizeof(b->text));strcpy(b->text,s);
}
static lv_obj_t *zvp_ui_make_label(lv_obj_t *p,const char *s,int *f,int c){
 (void)f;(void)c;lv_obj_t *b=lv_button_create(p);zvp_ui_set_label_if_changed(b,s);return b;
}
static void zvp_ui_set_focus_obj(zvp_ui_t *u,lv_obj_t *b){u->focused_obj=b;}
static void zvp_ui_shell_focus_active_tab(zvp_ui_t *u){u->focused_obj=NULL;}
#include "../../src/ui/page_coach.c"
int main(void) {
    lv_obj_t root={0};
    zvp_ui_t *ui=&fake.ui;
    const zvp_ui_page_ops_t *ops=&g_zvp_ui_page_coach;
    ops->build(ui,&root);
    ui->focused_obj=ops->get_initial_focus();
    assert(ui->focused_obj==buttons[0]);
    assert(ops->on_key(ui,&fake,ZVP_ACT_NAV_ENTER));
    assert(strstr(labels[0]->text,"窗边逆光"));
    assert(ops->on_key(ui,&fake,ZVP_ACT_DIAL_NEXT));
    assert(ui->focused_obj==buttons[1]);
    buttons[1]->click(&buttons[1]->event);
    assert(strstr(labels[1]->text,"iM30") && strstr(labels[6]->text,"1/125"));
    assert(ops->on_key(ui,&fake,ZVP_ACT_NAV_RIGHT));
    assert(strstr(labels[7]->text,"C10"));
    assert(ops->on_key(ui,&fake,ZVP_ACT_NAV_UP) && !ui->focused_obj);
    for(int i=0;i<ROWS;i++){
        assert(buttons[i]->x+buttons[i]->w<=640 && buttons[i]->y+buttons[i]->h<=372);
        for(int j=0;j<24;j++)buttons[i]->click(&buttons[i]->event);
        assert(ui->focused_obj==buttons[i]);
    }
    puts("PASS: mock focus, touch, dial, return, scene and lighting transitions");
}
