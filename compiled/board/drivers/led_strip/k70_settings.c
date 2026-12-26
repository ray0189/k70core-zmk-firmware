#include <zephyr/kernel.h>
#include <zephyr/fs/fs.h>
#include <zephyr/fs/littlefs.h>
#include <zephyr/storage/flash_map.h>
BUILD_ASSERT(FIXED_PARTITION_OFFSET(storage_partition) == 0x30000);
BUILD_ASSERT(FIXED_PARTITION_SIZE(storage_partition) == 0x8000);
FS_LITTLEFS_DECLARE_DEFAULT_CONFIG(k70_fs);
static struct fs_mount_t storage = {
    .type = FS_LITTLEFS,
    .mnt_point = "/settings",
    .fs_data = &k70_fs,
    .storage_dev = (void *)FIXED_PARTITION_ID(storage_partition),
};
static int k70_mount(void)
{
    /* Four 512-byte flash pages per logical block, sixteen blocks total. */
    k70_fs.cfg.block_size = 2048;
    return fs_mount(&storage);
}
SYS_INIT(k70_mount, APPLICATION, 85);
