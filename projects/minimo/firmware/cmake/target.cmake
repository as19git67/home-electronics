# Firmware-Abbild für den STM32G474VET6
add_executable(minimo-firmware
  src/target/main.cpp
  src/target/clock.cpp
  src/target/net.cpp
  src/target/sio_uart.cpp
  src/target/hal_target.cpp
  src/target/motor_hw.cpp
  src/target/analog_hw.cpp
  src/target/imu_hw.cpp
  src/target/buzzer_hw.cpp
  ${cmsis_device_g4_SOURCE_DIR}/Source/Templates/system_stm32g4xx.c
  ${cmsis_device_g4_SOURCE_DIR}/Source/Templates/gcc/startup_stm32g474xx.s)

target_include_directories(minimo-firmware PRIVATE include src/target ${OM_SERVICES})
target_link_libraries(minimo-firmware PRIVATE app xbot-service lwip_port freertos_kernel cmsis)
target_compile_options(minimo-firmware PRIVATE $<$<COMPILE_LANGUAGE:CXX>:-Wall -Wextra -Werror>)
target_link_options(minimo-firmware PRIVATE
  -T${CMAKE_CURRENT_SOURCE_DIR}/ld/STM32G474VETx.ld
  -Wl,-Map=$<TARGET_FILE_DIR:minimo-firmware>/minimo-firmware.map
  -Wl,--print-memory-usage)
set_target_properties(minimo-firmware PROPERTIES SUFFIX .elf)

add_custom_command(TARGET minimo-firmware POST_BUILD
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:minimo-firmware> minimo-firmware.bin
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:minimo-firmware>)
