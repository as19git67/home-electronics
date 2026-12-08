# Minimo-Firmware für den STM32G474VET6 der Hauptplatine.
#   cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
#   cmake --build build
# Die Herstellerdateien (CMSIS, Apache-2.0) holt CMake beim Konfigurieren
# in fester Version von GitHub; im Repo liegen nur eigene Dateien.
cmake_minimum_required(VERSION 3.22)
project(minimo_firmware C CXX ASM)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)

include(FetchContent)
set(FETCHCONTENT_QUIET ON)
FetchContent_Declare(cmsis_core
  GIT_REPOSITORY https://github.com/STMicroelectronics/cmsis-core.git
  GIT_TAG v5.9.0_20250520
  GIT_SHALLOW TRUE)
FetchContent_Declare(cmsis_device_g4
  GIT_REPOSITORY https://github.com/STMicroelectronics/cmsis-device-g4.git
  GIT_TAG v1.2.6
  GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(cmsis_core cmsis_device_g4)

add_executable(minimo-firmware
  src/main.cpp
  src/systime.cpp
  ${cmsis_device_g4_SOURCE_DIR}/Source/Templates/system_stm32g4xx.c
  ${cmsis_device_g4_SOURCE_DIR}/Source/Templates/gcc/startup_stm32g474xx.s)

target_include_directories(minimo-firmware PRIVATE
  include
  ${cmsis_core_SOURCE_DIR}/Include
  ${cmsis_device_g4_SOURCE_DIR}/Include)

target_compile_definitions(minimo-firmware PRIVATE STM32G474xx)
target_compile_options(minimo-firmware PRIVATE
  $<$<COMPILE_LANGUAGE:CXX>:-Wall -Wextra -Werror>)
target_link_options(minimo-firmware PRIVATE
  -T${CMAKE_CURRENT_SOURCE_DIR}/ld/STM32G474VETx.ld
  -Wl,-Map=$<TARGET_FILE_DIR:minimo-firmware>/minimo-firmware.map
  -Wl,--print-memory-usage)
set_target_properties(minimo-firmware PROPERTIES SUFFIX .elf)

add_custom_command(TARGET minimo-firmware POST_BUILD
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:minimo-firmware> minimo-firmware.bin
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:minimo-firmware>)

# Tests der reinen Logik laufen auf dem PC (eigener Build ohne Toolchain-Datei,
# siehe test/CMakeLists.txt).
