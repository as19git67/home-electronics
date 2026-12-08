# Fremdcode nur für den STM32: CMSIS (Apache-2.0), FreeRTOS (MIT), lwIP (BSD)
include(FetchContent)
FetchContent_Declare(cmsis_core
  GIT_REPOSITORY https://github.com/STMicroelectronics/cmsis-core.git
  GIT_TAG v5.9.0_20250520
  GIT_SHALLOW TRUE)
FetchContent_Declare(cmsis_device_g4
  GIT_REPOSITORY https://github.com/STMicroelectronics/cmsis-device-g4.git
  GIT_TAG v1.2.6
  GIT_SHALLOW TRUE)
FetchContent_Declare(freertos_kernel
  GIT_REPOSITORY https://github.com/FreeRTOS/FreeRTOS-Kernel.git
  GIT_TAG V11.1.0
  GIT_SHALLOW TRUE)
FetchContent_Declare(lwip
  GIT_REPOSITORY https://github.com/lwip-tcpip/lwip.git
  GIT_TAG STABLE-2_2_1_RELEASE
  GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(cmsis_core cmsis_device_g4)

set(TARGET_CONFIG_DIR ${CMAKE_CURRENT_SOURCE_DIR}/src/target/config)

# CMSIS als Schnittstellenbibliothek für alle, die Register brauchen
add_library(cmsis INTERFACE)
target_include_directories(cmsis INTERFACE
  ${cmsis_core_SOURCE_DIR}/Include ${cmsis_device_g4_SOURCE_DIR}/Include)
target_compile_definitions(cmsis INTERFACE STM32G474xx)

# FreeRTOS
add_library(freertos_config INTERFACE)
target_include_directories(freertos_config SYSTEM INTERFACE ${TARGET_CONFIG_DIR})
set(FREERTOS_PORT GCC_ARM_CM4F CACHE STRING "" FORCE)
set(FREERTOS_HEAP 4 CACHE STRING "" FORCE)
FetchContent_MakeAvailable(freertos_kernel)

# lwIP: Kern (IPv4, UDP), Sockets-API, SLIP, FreeRTOS-Anbindung aus contrib
FetchContent_GetProperties(lwip)
if(NOT lwip_POPULATED)
  FetchContent_Populate(lwip)
endif()
set(LWIP_DIR ${lwip_SOURCE_DIR})
include(${LWIP_DIR}/src/Filelists.cmake)
add_library(lwip_port STATIC
  ${lwipcore_SRCS} ${lwipcore4_SRCS} ${lwipapi_SRCS}
  ${LWIP_DIR}/src/netif/slipif.c
  ${LWIP_DIR}/contrib/ports/freertos/sys_arch.c)
target_include_directories(lwip_port PUBLIC
  ${TARGET_CONFIG_DIR}
  ${LWIP_DIR}/src/include
  ${LWIP_DIR}/contrib/ports/freertos/include)
target_link_libraries(lwip_port PUBLIC freertos_kernel cmsis)
