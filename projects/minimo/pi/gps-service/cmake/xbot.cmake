# xbot_framework (MIT) und die OpenMower-Dienstdefinitionen (MIT) in genau der
# Version, die open_mower_ros v1.5.0 als Submodule einbindet. Gleicher Stand wie
# projects/minimo/firmware/cmake/xbot.cmake; bei einem Update beide mitziehen.
include(FetchContent)

FetchContent_Declare(xbot_framework
  GIT_REPOSITORY https://github.com/ClemensElflein/xbot_framework.git
  GIT_TAG eee96d3239ba48809fb78b54dd2f657193df343c  # v1.2.0
  GIT_SUBMODULES ext/ulog ext/cpputest)
FetchContent_Declare(om_definitions
  GIT_REPOSITORY https://github.com/xtech/definitions-open-mower.git
  GIT_TAG 8100dec532c4226a780f7b4b1c2cb01d1a225568  # Submodul in open_mower_ros v1.5.0
  GIT_SHALLOW FALSE)

set(XBOT_BUILD_LIB_SERVICE ON)
set(XBOT_BUILD_LIB_SERVICE_INTERFACE OFF)
FetchContent_MakeAvailable(xbot_framework)
FetchContent_GetProperties(om_definitions)
if(NOT om_definitions_POPULATED)
  FetchContent_Populate(om_definitions)
endif()
set(OM_SERVICES ${om_definitions_SOURCE_DIR})
