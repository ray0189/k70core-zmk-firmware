/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * ISSI IS31FL3743A RGB matrix LED driver for the Corsair K70 CORE RGB TKL.
 *
 * ============================= SKELETON / TODO =============================
 * This file is a SCAFFOLD. It is wired to compile against the led_strip API
 * but the SPI frame format and exact pin/current values are intentionally
 * left as TODOs (another agent is extracting them from the stock-firmware
 * dump). Do NOT flash this yet.
 *
 * Model (inherited from the sibling I2C part is31fl3733.c):
 *   - Register space is PAGED. To switch pages you first UNLOCK the command
 *     register (write CMD_LOCK_UNLOCK=0xC5 to CMD_LOCK_REG=0xFE), then write
 *     the page index to CMD_SEL_REG=0xFD. The lock auto-relocks after one
 *     page write.
 *   - IS31FL3743A pages:
 *       Page 0 (CMD_SEL_PWM)     : 198 PWM registers (one byte per channel)
 *       Page 1 (CMD_SEL_SCALING) : 198 per-channel scaling/current registers
 *       Page 2 (CMD_SEL_FUNC)    : function regs: Config(0x00, SSD bit),
 *                                  Global Current(0x01), Reset(0x2F)
 *   - Channels: 198 = 18 CS lines x 11 SW lines. A K70 TKL has ~87-105 keys,
 *     so TWO chips are daisy-/parallel-driven (CS1 on P1_14, CS2 on P1_15).
 *
 * KEY DIFFERENCE vs is31fl3733 (I2C):
 *   - Transport is SPI, not I2C. The on-wire frame is NOT a plain
 *     [reg][data] I2C burst. IS31FL3743A SPI frames carry a device-address
 *     field + register + data. EXACT FRAME = TODO (from dump).  See
 *     is31fl3743a_write_reg() / is31fl3743a_write_page().
 *   - 3733 stores on/off as a bitfield LED page; 3743A instead uses a full
 *     per-channel SCALING page (one byte each). "LED enable" == scaling>0.
 */

#define DT_DRV_COMPAT issi_is31fl3743a

#include <errno.h>
#include <zephyr/drivers/led_strip.h>
#include <zephyr/drivers/spi.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>

#include <zephyr/logging/log.h>
LOG_MODULE_REGISTER(is31fl3743a, CONFIG_LED_STRIP_LOG_LEVEL);

/* ---- Command / page registers (same family as IS31FL3733) ---- */
#define CMD_SEL_REG       0xFD /* page select register */
#define CMD_SEL_PWM       0x00 /* Page 0: PWM duty per channel */
#define CMD_SEL_SCALING   0x01 /* Page 1: per-channel scaling (current) */
#define CMD_SEL_FUNC      0x02 /* Page 2: function/config registers */

#define CMD_LOCK_REG      0xFE /* command register write-lock */
#define CMD_LOCK_UNLOCK   0xC5 /* unlock value */

/* ---- Function page (Page 2) registers ---- */
#define FUNC_CONF_REG         0x00 /* configuration register */
#define FUNC_CONF_SSD_MASK    0x01 /* 1 = normal operation, 0 = shutdown */
#define FUNC_GLOBAL_CURRENT   0x01 /* global current control (0x00-0xFF) */
#define FUNC_RESET_REG        0x2F /* write 0xAE to reset to POR (TODO verify) */
#define FUNC_RESET_VALUE      0xAE /* TODO: confirm from datasheet/dump */

/* ---- Geometry ---- */
#define IS31FL3743A_CHANNELS  198          /* 18 CS x 11 SW */
#define IS31FL3743A_MAX_LED   (IS31FL3743A_CHANNELS / 3) /* 66 RGB per chip */

struct is31fl3743a_config {
	struct spi_dt_spec bus;
	struct gpio_dt_spec sdb;      /* hardware shutdown / enable (P1_13?) TODO */
	size_t length;                /* number of RGB pixels this node exposes */
	uint8_t current_limit;        /* global current (devicetree) */
	uint8_t scaling;              /* per-channel scaling value, default 0xFF */
};

struct is31fl3743a_data {
	uint8_t selected_page;
	/* on-wire PWM scratch buffer: [frame-header?][198 bytes]. Size is a
	 * placeholder until the SPI frame format is known. TODO. */
	uint8_t pwm_buf[IS31FL3743A_CHANNELS + 4];
};

/*
 * TODO(dump): Write a single register on the given page.
 * The IS31FL3743A SPI frame is NOT [reg][val]; it includes an address/opcode
 * field. Fill this in once the logic-analyzer / dump extraction lands.
 */
static int is31fl3743a_write_reg(const struct device *dev, uint8_t reg, uint8_t val)
{
	const struct is31fl3743a_config *config = dev->config;

	/* TODO: real frame = { <addr/opcode>, reg, val } per datasheet fig. */
	uint8_t frame[2] = { reg, val };
	const struct spi_buf tx_buf = { .buf = frame, .len = sizeof(frame) };
	const struct spi_buf_set tx = { .buffers = &tx_buf, .count = 1 };

	ARG_UNUSED(config);
	/* return spi_write_dt(&config->bus, &tx); */
	ARG_UNUSED(tx);
	return -ENOSYS; /* SKELETON */
}

static int is31fl3743a_select_page(const struct device *dev, uint8_t page)
{
	struct is31fl3743a_data *data = dev->data;
	int ret;

	if (data->selected_page == page) {
		return 0;
	}
	ret = is31fl3743a_write_reg(dev, CMD_LOCK_REG, CMD_LOCK_UNLOCK);
	if (ret < 0) {
		return ret;
	}
	ret = is31fl3743a_write_reg(dev, CMD_SEL_REG, page);
	if (ret < 0) {
		return ret;
	}
	data->selected_page = page;
	return 0;
}

/*
 * TODO(dump): burst-write the whole PWM page in one SPI transaction.
 * This is the hot path called from update_rgb().
 */
static int is31fl3743a_write_pwm_page(const struct device *dev,
				      const uint8_t *channels, size_t n)
{
	int ret = is31fl3743a_select_page(dev, CMD_SEL_PWM);

	if (ret < 0) {
		return ret;
	}
	/* TODO: prepend real frame header, then 198 PWM bytes, spi_write_dt. */
	ARG_UNUSED(channels);
	ARG_UNUSED(n);
	return -ENOSYS; /* SKELETON */
}

/* ------------------------- led_strip API ------------------------- */

static int is31fl3743a_update_rgb(const struct device *dev,
				  struct led_rgb *pixels, size_t count)
{
	const struct is31fl3743a_config *config = dev->config;
	struct is31fl3743a_data *data = dev->data;
	size_t ch = 0;

	if (count > config->length) {
		return -ERANGE;
	}

	/*
	 * Map each RGB pixel to three consecutive channel bytes.
	 * TODO(dump): the physical channel order per key is not linear R,G,B.
	 * A per-pixel channel LUT (key index -> {r_ch,g_ch,b_ch}) must be
	 * supplied (likely a devicetree property or generated table).
	 */
	for (size_t i = 0; i < count; i++) {
		data->pwm_buf[ch++] = pixels[i].r;
		data->pwm_buf[ch++] = pixels[i].g;
		data->pwm_buf[ch++] = pixels[i].b;
	}

	return is31fl3743a_write_pwm_page(dev, data->pwm_buf, ch);
}

static size_t is31fl3743a_length(const struct device *dev)
{
	const struct is31fl3743a_config *config = dev->config;

	return config->length;
}

static int is31fl3743a_init(const struct device *dev)
{
	const struct is31fl3743a_config *config = dev->config;
	struct is31fl3743a_data *data = dev->data;
	int ret;

	data->selected_page = 0xFF; /* force first select */

	if (!spi_is_ready_dt(&config->bus)) {
		LOG_ERR("SPI bus not ready");
		return -ENODEV;
	}
	if (config->sdb.port != NULL) {
		if (!gpio_is_ready_dt(&config->sdb)) {
			return -ENODEV;
		}
		/* Exit hardware shutdown. */
		ret = gpio_pin_configure_dt(&config->sdb, GPIO_OUTPUT_ACTIVE);
		if (ret < 0) {
			return ret;
		}
	}

	/* ---- MILESTONE 1: static color bring-up ----
	 * 1. (optional) reset: FUNC page, write FUNC_RESET_REG = FUNC_RESET_VALUE
	 * 2. FUNC page: FUNC_GLOBAL_CURRENT = config->current_limit
	 * 3. SCALING page: write config->scaling (0xFF) to all 198 channels
	 * 4. FUNC page: FUNC_CONF_REG = FUNC_CONF_SSD_MASK (leave shutdown)
	 * 5. PWM page: write a constant (e.g. 0x40) to all 198 channels
	 * All of the above are blocked on is31fl3743a_write_reg()/_page() TODOs.
	 */
	ret = is31fl3743a_select_page(dev, CMD_SEL_FUNC);
	if (ret < 0 && ret != -ENOSYS) {
		return ret;
	}

	LOG_WRN("is31fl3743a: SKELETON init - SPI frame format TODO");
	return 0; /* allow boot; LEDs stay dark until frame format is filled in */
}

static DEVICE_API(led_strip, is31fl3743a_api) = {
	.update_rgb = is31fl3743a_update_rgb,
	.length = is31fl3743a_length,
};

#define IS31FL3743A_DEVICE(idx)                                                  \
	static struct is31fl3743a_data is31fl3743a_data_##idx;                   \
	static const struct is31fl3743a_config is31fl3743a_config_##idx = {      \
		.bus = SPI_DT_SPEC_INST_GET(idx,                                 \
			SPI_OP_MODE_MASTER | SPI_TRANSFER_MSB | SPI_WORD_SET(8), \
			0),                                                      \
		.sdb = GPIO_DT_SPEC_INST_GET_OR(idx, sdb_gpios, {}),             \
		.length = DT_INST_PROP(idx, chain_length),                       \
		.current_limit = DT_INST_PROP(idx, current_limit),               \
		.scaling = DT_INST_PROP(idx, scaling),                           \
	};                                                                       \
	DEVICE_DT_INST_DEFINE(idx, is31fl3743a_init, NULL,                       \
			      &is31fl3743a_data_##idx, &is31fl3743a_config_##idx,\
			      POST_KERNEL, CONFIG_LED_STRIP_INIT_PRIORITY,       \
			      &is31fl3743a_api);

DT_INST_FOREACH_STATUS_OKAY(IS31FL3743A_DEVICE)
