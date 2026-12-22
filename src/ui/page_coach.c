/* SPDX-License-Identifier: GPL-3.0-only
 * Phase 1 for the Chinese UI. All changes stay inside the guide. */
#include "zvp_ui_internal.h"
#include "coach.h"
static coach_state state;
static lv_obj_t *buttons[ROWS], *labels[9];

static void draw_guide(void) {
    char lines[9][128];
    coach_render(&state, lines);
    for(int i=0;i<9;i++) zvp_ui_set_label_if_changed(labels[i],lines[i]);
}
static void clicked(lv_event_t *e) {
    int i=(int)(uintptr_t)lv_event_get_user_data(e);
    zvp_runtime_t *rt=zvp_runtime_get();
    if(!rt || i<0 || i>=ROWS) return;
    zvp_ui_set_focus_obj(&rt->ui,buttons[i]);
    coach_step(&state,i,1);
    draw_guide();
}
static void build(zvp_ui_t *ui,lv_obj_t *page) {
    (void)ui;
    coach_preset(&state,0,0);
    for(int i=0;i<ROWS;i++) {
        lv_obj_t *b=buttons[i]=lv_button_create(page);
        lv_obj_set_pos(b,16+309*(i%2),8+62*(i/2));
        lv_obj_set_size(b,299,54);
        zvp_ui_style_m1_card(b,false);
        lv_obj_add_event_cb(b,clicked,LV_EVENT_CLICKED,(void *)(uintptr_t)i);
        labels[i]=zvp_ui_make_label(b,"",&zvp_font_zh20,ZVP_COLOR_WHITE);
        lv_obj_set_pos(labels[i],12,13);
    }
    for(int i=6;i<9;i++){
        labels[i]=zvp_ui_make_label(page,"",&zvp_font_zh20,
                     i==6?ZVP_COLOR_FOCUS_AMBER:ZVP_COLOR_WHITE);
        lv_obj_set_pos(labels[i],16,198+41*(i-6));
        lv_obj_set_width(labels[i],608);
        lv_label_set_long_mode(labels[i],LV_LABEL_LONG_CLIP);
    }
    lv_obj_t *note=zvp_ui_make_label(page,"仅供参考  左右调整  拨轮切换  请手动设置机身与灯具",
                  &zvp_font_zh18,ZVP_COLOR_TEXT_SUB);
    lv_obj_set_pos(note,16,333);
    draw_guide();
}
static lv_obj_t *initial(void) { return buttons[0]; }
static bool key(zvp_ui_t *ui,zvp_runtime_t *rt,uint32_t a) {
    (void)rt;
    int i=0;
    while(i<ROWS && ui->focused_obj!=buttons[i]) i++;
    if(i==ROWS) return false;
    if(a & (ZVP_ACT_NAV_LEFT|ZVP_ACT_NAV_RIGHT|ZVP_ACT_NAV_ENTER)) {
        coach_step(&state,i,(a & ZVP_ACT_NAV_LEFT)?-1:1);
        draw_guide();
        return true;
    }
    int j=i;
    if(a & ZVP_ACT_DIAL_PREV) j--;
    else if(a & ZVP_ACT_DIAL_NEXT) j++;
    else if(a & ZVP_ACT_NAV_UP) j-=2;
    else if(a & ZVP_ACT_NAV_DOWN) j+=2;
    else return false;
    if(j<0) zvp_ui_shell_focus_active_tab(ui);
    else if(j<ROWS) zvp_ui_set_focus_obj(ui,buttons[j]);
    return true;
}
const zvp_ui_page_ops_t g_zvp_ui_page_coach={
    .build=build,.get_initial_focus=initial,.on_key=key
};
