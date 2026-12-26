/* K70 white test. Probe controller family as stock does at 0x1B1D0.
 * Keep the calibrated matrix and external flash bus untouched. */
#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/init.h>
#include <zephyr/drivers/spi.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>
#include <fsl_clock.h>

LOG_MODULE_REGISTER(k70_rgb_boot, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * CRITICAL: Zephyr's lpc55xxx soc.c attaches a clock source to flexcomm5 ONLY
 * when it is a USART (`#if DT_NODE_HAS_COMPAT_STATUS(flexcomm5, nxp_lpc_usart,
 * okay)`). As an SPI, flexcomm5 is left with NO clock source, so the SPI bus
 * cannot clock and the LEDs get nothing. Attach the same source the USART path
 * uses, before the SPI controller driver initialises (PRE_KERNEL_1 runs ahead
 * of the POST_KERNEL SPI init).
 */
static int k70_rgb_clock(void)
{
	CLOCK_AttachClk(kFRO_HF_DIV_to_FLEXCOMM5);
    if (!CLOCK_GetFlexCommClkFreq(5)) {
        CLOCK_AttachClk(kFRO12M_to_FLEXCOMM5);
    }
	return 0;
}
SYS_INIT(k70_rgb_clock, PRE_KERNEL_1, 5);

/* 198 channels per chip = 18 CS x 11 SW (IS31FL3743x matrix). */
#define CHANNELS 198

/* SPI controller = Flexcomm5 (compatible overridden to nxp,lpc-spi in the dts). */
static const struct device *const spi = DEVICE_DT_GET(DT_NODELABEL(flexcomm5));

/* Control GPIOs driven by hand, exactly like the stock firmware. */
static const struct device *const gpio0 = DEVICE_DT_GET(DT_NODELABEL(gpio0));
static const struct device *const gpio1 = DEVICE_DT_GET(DT_NODELABEL(gpio1));
#define PIN_CS1   14  /* P1_14 */
#define PIN_CS2   15  /* P1_15 */
#define PIN_EN    13  /* P1_13 */
#define PIN_RST   10  /* P0_10 (on gpio0) */

static const struct spi_config spicfg = {
	.frequency = 6000000,                 /* <= 12 MHz; stock-safe */
	.operation = SPI_OP_MODE_MASTER | SPI_WORD_SET(8) | SPI_TRANSFER_MSB,
	.slave = 0,
	.cs = { 0 },                          /* CS handled manually below */
};

#define WHITE_MAX 0xff
static unsigned int source_hz, transfers;
static int result;
static uint8_t reply[2][4], after[2][4];
static char family = '?';
static const uint8_t selects[] = {PIN_CS1, PIN_CS2};

static int xfer(uint8_t cs, const uint8_t *data, uint8_t *rx, size_t len)
{
    const struct spi_buf txb = {.buf = (void *)data, .len = len};
    const struct spi_buf rxb = {.buf = rx, .len = len};
    const struct spi_buf_set txset = {.buffers = &txb, .count = 1};
    const struct spi_buf_set rxset = {.buffers = &rxb, .count = 1};
    int rc = gpio_pin_set(gpio1, cs, 0);
    if (rc) {
        return rc;
    }
    rc = spi_transceive(spi, &spicfg, &txset, rx ? &rxset : NULL);
    int release = gpio_pin_set(gpio1, cs, 1);
    if (!rc && !release) {
        transfers++;
    }
    return rc ? rc : release;
}

#define TRY(call) do { int err = (call); if (err) { return err; } } while (0)
static int broadcast(const uint8_t *data, size_t n)
{
    TRY(xfer(PIN_CS1, data, NULL, n));
    return xfer(PIN_CS2, data, NULL, n);
}

static int reg_pair(uint8_t fn, uint8_t reg, uint8_t value)
{
    uint8_t frame[] = {fn, reg, value};
    return broadcast(frame, sizeof(frame));
}

static int block(uint8_t cmd, uint8_t start)
{
    static uint8_t frame[2 + CHANNELS];
    frame[0] = cmd;
    frame[1] = start;
    memset(frame + 2, WHITE_MAX, CHANNELS);
    return broadcast(frame, sizeof(frame));
}

static int lights(void)
{
    if (!device_is_ready(spi) || !device_is_ready(gpio0) || !device_is_ready(gpio1)) {
        return -ENODEV;
    }
    source_hz = CLOCK_GetFlexCommClkFreq(5);
    if (!source_hz) {
        return -EINVAL;
    }
    TRY(gpio_pin_configure(gpio1, PIN_CS1, GPIO_OUTPUT_HIGH));
    TRY(gpio_pin_configure(gpio1, PIN_CS2, GPIO_OUTPUT_HIGH));
    TRY(gpio_pin_configure(gpio1, PIN_EN, GPIO_OUTPUT_LOW));
    TRY(gpio_pin_configure(gpio0, PIN_RST, GPIO_OUTPUT_HIGH));
    TRY(gpio_pin_set(gpio1, PIN_EN, 1));
    k_msleep(5);
    TRY(gpio_pin_set(gpio0, PIN_RST, 0));
    k_msleep(5);
    TRY(gpio_pin_set(gpio0, PIN_RST, 1));
    k_msleep(5);

    const uint8_t probe[] = {0x51, 1, 0xa5, 0x5a};
    const uint8_t read_scale[] = {0xd1, 1, 0, 0};
    for (int i = 0; i < 2; i++) {
        TRY(xfer(selects[i], probe, NULL, sizeof(probe)));
        k_msleep(1);
        TRY(xfer(selects[i], read_scale, reply[i], sizeof(read_scale)));
    }
    /* Stock selects A on the first chip's exact echo. B is a fallback. */
    bool a = reply[0][2] == 0xa5 && reply[0][3] == 0x5a;
    family = a ? 'A' : 'B';
    uint8_t fn = a ? 0x52 : 0xa0;
    TRY(reg_pair(fn, 0x2f, 0xae));
    k_msleep(5);
    TRY(reg_pair(fn, 0, a ? 0x09 : 0xb9));
    k_msleep(5);
    TRY(reg_pair(fn, 1, WHITE_MAX));
    TRY(block(a ? 0x51 : 0xa4, a ? 1 : 0));
    TRY(block(a ? 0x50 : 0xa2, a ? 1 : 0));
    if (a) {
        for (int i = 0; i < 2; i++) {
            TRY(xfer(selects[i], read_scale, after[i], sizeof(read_scale)));
        }
    }
    return 0;
}

#ifdef CONFIG_ZMK_USB_LOGGING
static void report(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(report_work, report);
static void report(struct k_work *work)
{
    static unsigned int count;
    LOG_INF("k70 rgb: hz=%u ready=%u/%u/%u rc=%d transfers=%u",
            source_hz, device_is_ready(spi), device_is_ready(gpio0),
            device_is_ready(gpio1), result, transfers);
    LOG_INF("k70 rgb: probe=%02x%02x/%02x%02x family=%c scale=%02x%02x/%02x%02x",
            reply[0][2],reply[0][3],reply[1][2],reply[1][3],family,
            after[0][2],after[0][3],after[1][2],after[1][3]);
    if (++count < 15) {
        k_work_reschedule(&report_work, K_SECONDS(2));
    }
}
#endif

static int k70_rgb_boot(void)
{
    result = lights();
#ifdef CONFIG_ZMK_USB_LOGGING
    k_work_schedule(&report_work, K_SECONDS(2));
#endif
    return result;
}
SYS_INIT(k70_rgb_boot, APPLICATION, 90);

#ifdef CONFIG_K70_SIGNALRGB
int k70_rgb_set_pwm(const uint8_t *pwm)
{
    if (result || family != 'A') return -ENODEV;
    uint8_t packet[CHANNELS + 2] = {0x50, 1};
    for (int i = 0; i < 2; ++i) {
        memcpy(packet + 2, pwm + i * CHANNELS, CHANNELS);
        TRY(xfer(selects[i], packet, NULL, sizeof(packet)));
    }
    return 0;
}
#endif
