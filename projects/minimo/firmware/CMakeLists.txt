# Minimo-Firmware für den STM32G474VET6 der Hauptplatine.
#
# Ziel (STM32):
#   cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
#   cmake --build build
# Simulation auf dem PC (dieselben Dienste, Linux-Port des xbot_framework):
#   cmake -B build-sim && cmake --build build-sim
#
# Fremdcode (CMSIS, FreeRTOS, lwIP, xbot_framework, Dienstdefinitionen) holt
# CMake beim Konfigurieren in fester Version; im Repo liegen nur eigene Dateien.
cmake_minimum_required(VERSION 3.22)
project(minimo_firmware C CXX ASM)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
if(CMAKE_VERSION VERSION_GREATER_EQUAL "3.24.0")
  cmake_policy(SET CMP0135 NEW)
endif()

if(CMAKE_CROSSCOMPILING)
  include(cmake/target_deps.cmake)
  set(XBOT_CUSTOM_PORT_PATH ${CMAKE_CURRENT_SOURCE_DIR}/src/target/xbot_port)
  set(XBOT_CUSTOM_PORT_LIBS freertos_kernel lwip_port cmsis)
  set(XBOT_BUFFER_BLOCK_COUNT 2)
endif()
include(cmake/xbot.cmake)

# Dienste und hardwareunabhängige Logik, für Ziel und Simulation gleich
add_library(app OBJECT
  src/app/emergency_service.cpp
  src/app/diff_drive_service.cpp
  src/app/mower_service.cpp
  src/app/motors.cpp
  src/app/sensors.cpp
  src/app/power_service.cpp
  src/app/imu_service.cpp
  src/app/sound_service.cpp
  src/app/input_service.cpp
  src/app/high_level_service.cpp)
target_include_directories(app PUBLIC include src/app)
target_add_service(app EmergencyService ${OM_SERVICES}/emergency_service.json)
target_add_service(app DiffDriveService ${OM_SERVICES}/diff_drive_service.json)
target_add_service(app MowerService ${OM_SERVICES}/mower_service.json)
target_add_service(app ImuService ${OM_SERVICES}/imu_service.json)
target_add_service(app PowerService ${OM_SERVICES}/power_service.json)
target_add_service(app SoundService ${OM_SERVICES}/sound_service.json)
target_add_service(app InputService ${OM_SERVICES}/input_service.json)
target_add_service(app HighLevelService ${OM_SERVICES}/high_level_service.json)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
if(CMAKE_CROSSCOMPILING)
  target_link_libraries(app PUBLIC freertos_kernel lwip_port cmsis)
endif()

if(CMAKE_CROSSCOMPILING)
  target_compile_definitions(xbot-service PUBLIC XBOT_ENABLE_STATIC_STACK)
  include(cmake/target.cmake)
else()
  add_executable(minimo-sim src/sim/main.cpp src/sim/hal_sim.cpp)
  target_link_libraries(minimo-sim PRIVATE app xbot-service)
  target_include_directories(minimo-sim PRIVATE src/sim)
endif()
