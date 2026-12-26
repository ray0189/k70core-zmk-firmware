# SPDX-License-Identifier: Apache-2.0
# Compile the milestone-1 RGB lights-on boot init when its Kconfig is on.
# Pulled in by the config-repo Zephyr module (see C:/zmk/config/zephyr/module.yml
# and C:/zmk/config/CMakeLists.txt).

zephyr_library()        # create this subdirectory's zephyr library
zephyr_library_sources_ifdef(CONFIG_K70_RGB_BOOT k70_rgb_boot.c)

zephyr_library_sources_ifdef(CONFIG_K70_SIGNALRGB k70_signalrgb.c)

zephyr_library_sources_ifdef(CONFIG_SETTINGS_FILE k70_settings.c)
if(CONFIG_SETTINGS_FILE)
  zephyr_library_link_libraries(LITTLEFS)
endif()
