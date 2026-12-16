cmake_minimum_required(VERSION 3.20)
project(QEdsacMac VERSION 1.0.0 LANGUAGES CXX)
if(NOT APPLE OR NOT CMAKE_OSX_ARCHITECTURES STREQUAL "arm64")
  message(FATAL_ERROR "This packaging target requires macOS and arm64")
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_SKIP_RPATH TRUE)
find_package(Qt5 5.15 REQUIRED COMPONENTS Widgets PrintSupport Multimedia)
get_filename_component(root "${CMAKE_CURRENT_SOURCE_DIR}/../.." ABSOLUTE)
set(src "${root}/src")
file(STRINGS "${root}/VERSION" simulator_version LIMIT_COUNT 1)
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/config.h"
  "#define PACKAGE_VERSION \"${simulator_version}\"\n")
add_library(simulator OBJECT
  ${src}/about.cc ${src}/clock.cc ${src}/dial.cc ${src}/display.cc
  ${src}/editor.cc ${src}/edsac.cc ${src}/input.cc ${src}/layout.cc
  ${src}/light.cc ${src}/menu.cc ${src}/options.cc ${src}/output.cc
  ${src}/settings.cc ${src}/sound.cc ${src}/tank.cc ${src}/tube.cc
  ${src}/resources.qrc)
target_include_directories(simulator PUBLIC "${src}" "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_options(simulator PUBLIC -include "${CMAKE_CURRENT_SOURCE_DIR}/paths.h")
target_link_libraries(simulator PUBLIC Qt5::Widgets Qt5::PrintSupport Qt5::Multimedia)
foreach(name QEdsac HelloTest)
  if(name STREQUAL "QEdsac")
    set(entry "${src}/main.cc")
  else()
    set(entry test_hello.cc)
  endif()
  add_executable(${name} MACOSX_BUNDLE "${entry}")
  target_link_libraries(${name} PRIVATE simulator)
  target_link_options(${name} PRIVATE -Wl,-headerpad_max_install_names)
  set_target_properties(${name} PROPERTIES
    MACOSX_BUNDLE_GUI_IDENTIFIER "io.github.gwb2025.${name}"
    MACOSX_BUNDLE_BUNDLE_NAME "${name}"
    MACOSX_BUNDLE_SHORT_VERSION_STRING "${PROJECT_VERSION}"
    MACOSX_BUNDLE_BUNDLE_VERSION "1"
    MACOSX_BUNDLE_ICON_FILE "MacEdsac.icns")
endforeach()
