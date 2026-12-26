#define DT_DRV_COMPAT corsair_k70_controls
#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>
#include <drivers/behavior.h>
#include <zmk/behavior.h>
#include <zmk/keymap.h>
#include <zmk/hid_indicators.h>
#include <zmk/endpoints.h>
#include <zmk/events/keycode_state_changed.h>
#include <dt-bindings/zmk/keys.h>

static const struct device *const p0 = DEVICE_DT_GET(DT_NODELABEL(gpio0));
static const struct device *const p1 = DEVICE_DT_GET(DT_NODELABEL(gpio1));
static atomic_t win_lock, mode, level = ATOMIC_INIT(5), pending;
static uint32_t held[2];
extern void k70_redraw(void);
int k70_level(void) { return atomic_get(&level); }
static void brightness(int step) {
    atomic_set(&level, CLAMP(k70_level()+step,0,5));
    k70_redraw();
}
static int key(uint32_t code, bool state) {
    return raise_zmk_keycode_state_changed_from_encoded(code,state,k_uptime_get());
}
static int press(struct zmk_behavior_binding *b,struct zmk_behavior_binding_event e) {
    switch(b->param1) {
    case 1:
        switch (atomic_get(&mode)) {
        case 0: held[0]=C_MUTE; break;
        case 1: atomic_set(&level,k70_level()?0:5); k70_redraw(); return 0;
        case 4: held[0]=LC(N0); break;
        default: held[0]=END; break;
        }
        return key(held[0],true);
    case 2:
        if (!atomic_get(&win_lock)) { held[1]=LGUI; return key(LGUI,true); }
        break;
    case 3: brightness(-1); break;
    case 4: brightness(1); break;
    case 5: atomic_xor(&win_lock,1); break;
    case 6: atomic_set(&mode,(atomic_get(&mode)+1)%5); break;
    }
    return 0;
}
static int release(struct zmk_behavior_binding *b,struct zmk_behavior_binding_event e) {
    unsigned i=b->param1-1;
    if (i<2 && held[i]) { uint32_t code=held[i]; held[i]=0; return key(code,false); }
    return 0;
}
#define VALUE(n,s) {.type=BEHAVIOR_PARAMETER_VALUE_TYPE_VALUE,.display_name=s,.value=n}
static const struct behavior_parameter_value_metadata values[]={
    VALUE(1,"Dial press"),VALUE(2,"Windows key"),VALUE(3,"Dim"),
    VALUE(4,"Brighten"),VALUE(5,"Windows lock"),VALUE(6,"Next dial mode")};
static const struct behavior_parameter_metadata_set sets[]={
    {.param1_values=values,.param1_values_len=ARRAY_SIZE(values)}};
static const struct behavior_parameter_metadata metadata={.sets=sets,.sets_len=1};
static const struct behavior_driver_api api={
    .binding_pressed=press,.binding_released=release,.parameter_metadata=&metadata};
BEHAVIOR_DT_INST_DEFINE(0,NULL,NULL,NULL,NULL,POST_KERNEL,CONFIG_KERNEL_INIT_PRIORITY_DEFAULT,&api);

static void turn(struct k_work *work) {
    int n=atomic_set(&pending,0);
    if (!n) return;
    int m=atomic_get(&mode);
    bool test=zmk_keymap_layer_active(3);
    if (!test && m==1) { brightness(n); return; }
    if (!test && (m==2 || m==3)) {
        zmk_hid_mouse_scroll_set(m==3?n:0,m==2?-n:0);
        zmk_endpoint_send_mouse_report();
        zmk_hid_mouse_scroll_set(0,0);
        return;
    }
    uint32_t code=test?(n>0?F24:F23):m==4?(n>0?LC(EQUAL):LC(MINUS)):(n>0?C_VOL_UP:C_VOL_DN);
    for (int i=0;i<MIN(4,abs(n));i++) { key(code,true); key(code,false); }
}
K_WORK_DEFINE(turn_work,turn);
static void poll_controls(void *a,void *b,void *c) {
    if (!device_is_ready(p0)||!device_is_ready(p1)) return;
    if (gpio_pin_configure(p1,28,GPIO_INPUT|GPIO_PULL_UP) ||
        gpio_pin_configure(p0,13,GPIO_INPUT|GPIO_PULL_UP)) return;
    const int lamps[]={23,17,10};
    for(int i=0;i<3;i++)
        if(gpio_pin_configure(p1,lamps[i],GPIO_OUTPUT_HIGH)) return;
    static const int8_t delta[]={0,1,-1,0,-1,0,0,1,1,0,0,-1,0,-1,1,0};
    int last=-1,sum=0;
    unsigned tick=0;
    for (;;) {
        int x=gpio_pin_get_raw(p1,28),y=gpio_pin_get_raw(p0,13);
        if(x>=0 && y>=0) {
            int now=x|(y<<1);
            if(last>=0) {
                if ((last^now)==3) sum=0;
                else sum+=delta[4*last+now];
                if (sum>=4 || sum<=-4) {
                    atomic_add(&pending,sum>0?1:-1);
                    k_work_submit(&turn_work);
                    sum=0;
                }
            }
            last=now;
        }
        if (!(tick++%25)) {
            int leds=zmk_hid_indicators_get_current_profile();
            gpio_pin_set_raw(p1,23,!(leds&2));
            gpio_pin_set_raw(p1,17,!(leds&4));
            gpio_pin_set_raw(p1,10,zmk_keymap_layer_active(3)?((tick/250)&1):!atomic_get(&win_lock));
        }
        k_sleep(K_MSEC(1));
    }
}
K_THREAD_DEFINE(k70_control_thread,1536,poll_controls,NULL,NULL,NULL,6,0,500);
