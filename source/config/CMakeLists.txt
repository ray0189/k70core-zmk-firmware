# SPDX-License-Identifier: Apache-2.0
# Top-level CMake for the config repo (as a Zephyr module). Pulls in the
# out-of-tree driver(s) that live under the board directory.
#
# SKELETON: only the k70core LED driver is wired today.

add_subdirectory_ifdef(CONFIG_K70_RGB_BOOT
	boards/corsair/k70core/drivers/led_strip)

if(K70_CONTROLS_DIR)
  target_sources(app PRIVATE ${K70_CONTROLS_DIR}/controls.c)
  zephyr_compile_definitions(K70_CONTROLS=1)
endif()
