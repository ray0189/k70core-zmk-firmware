#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/usb/usb_device.h>
#include <zephyr/usb/class/usb_hid.h>

extern const struct device *k70_rgb_hid_device(void);
extern int k70_rgb_set_pwm(const uint8_t *);

static const uint8_t descriptor[] = {
    0x06,0x70,0xff, 0x09,0x70, 0xa1,1, 0x15,0, 0x26,255,0,
    0x75,8, 0x95,64, 0x09,1, 0x91,2, 0xc0
};
static uint8_t staging[396], latest[396], active[396];
static uint8_t seq, next;
#ifdef K70_CONTROLS
static int64_t until;
extern int k70_level(void);
#endif
static struct k_spinlock lock;
K_SEM_DEFINE(rgb_ready, 0, 1);

/* Control OUT only. Keep keyboard interrupt endpoints unchanged.
 * K7, frame number, chunk 0..6, 60 raw channels (36 in final chunk).
 * Chunk 255 releases control. Only complete frames renew the lease. */
static int receive(const struct device *dev, struct usb_setup_packet *setup,
                   int32_t *len, uint8_t **data)
{
    if (setup->wValue != 0x0200 || setup->wLength != 64 || *len != 64 ||
        !data || !*data) return -EINVAL;
    const uint8_t *p = *data;
    if (p[0] != 'K' || p[1] != '7') return -EINVAL;
    uint8_t part = p[3];
    if (part == 255) {
        memset(staging, 255, sizeof(staging));
    } else {
        if (!part) { seq = p[2]; next = 0; }
        if (part > 6 || part != next || seq != p[2]) {
            next = 0;
            return -EINVAL;
        }
        memcpy(staging + part * 60, p + 4, part == 6 ? 36 : 60);
        if (++next < 7) return 0;
    }
    next = 0;
    k_spinlock_key_t key = k_spin_lock(&lock);
    memcpy(latest, staging, sizeof(latest));
#ifdef K70_CONTROLS
    until = k_uptime_get()+1200;
#endif
    k_spin_unlock(&lock, key);
    k_sem_give(&rgb_ready);
    return 0;
}

#ifdef K70_CONTROLS
void k70_redraw(void) { k_sem_give(&rgb_ready); }
static void render(void *a, void *b, void *c)
{
    k_timeout_t wait=K_FOREVER;
    for (;;) {
        k_sem_take(&rgb_ready,wait);
        k_spinlock_key_t k=k_spin_lock(&lock);
        int64_t remaining=until-k_uptime_get();
        if (remaining>0) memcpy(active,latest,sizeof(active));
        k_spin_unlock(&lock,k);
        if (remaining<=0) memset(active,255,sizeof(active));
        int scale=k70_level();
        for (int i=0;i<sizeof(active);i++) active[i]=active[i]*scale/5;
        int rc=k70_rgb_set_pwm(active);
        wait=remaining>0?K_MSEC(remaining):(rc?K_MSEC(1200):K_FOREVER);
        k_sleep(K_MSEC(5));
    }
}
#else
static void render(void *a, void *b, void *c)
{
    k_timeout_t wait = K_FOREVER;
    for (;;) {
        bool expired = k_sem_take(&rgb_ready, wait) != 0;
        if (expired) {
            memset(active, 255, sizeof(active));
        } else {
            k_spinlock_key_t key = k_spin_lock(&lock);
            memcpy(active, latest, sizeof(active));
            k_spin_unlock(&lock, key);
        }
        int rc = k70_rgb_set_pwm(active);
        wait = expired && !rc ? K_FOREVER : K_MSEC(1200);
        k_sleep(K_MSEC(5));
    }
}
#endif
K_THREAD_DEFINE(k70_render, 1536, render, NULL, NULL, NULL, K_LOWEST_APPLICATION_THREAD_PRIO, 0, 0);
static const struct hid_ops ops = {.set_report = receive};
static int register_rgb(void)
{
    const struct device *dev = k70_rgb_hid_device();
    usb_hid_register_device(dev, descriptor, sizeof(descriptor), &ops);
    return usb_hid_init(dev);
}
SYS_INIT(register_rgb, APPLICATION, 94);
