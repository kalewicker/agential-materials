cmake_minimum_required(VERSION 3.24)
project(agential_materials LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
add_compile_options(-Wall -Wextra -Wpedantic)
add_executable(am_run src/main.cpp)
add_executable(am_screen src/screen.cpp)
include(CTest)
if(BUILD_TESTING)
  find_package(Python3 3.9 REQUIRED COMPONENTS Interpreter)
  add_executable(am_tests tests/unit.cpp)
  target_include_directories(am_tests PRIVATE src)
  add_test(NAME invariants COMMAND am_tests)
  add_test(NAME reference COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/reference.py $<TARGET_FILE:am_run>)
  add_executable(am_controls tests/controls.cpp)
  target_include_directories(am_controls PRIVATE src)
  add_test(NAME controls COMMAND am_controls)
  add_test(NAME replay COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/replay.py $<TARGET_FILE:am_screen>)
  add_executable(am_matched_controls tests/matched.cpp)
  target_include_directories(am_matched_controls PRIVATE src)
  add_test(NAME matched COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/paired.py $<TARGET_FILE:am_screen> $<TARGET_FILE:am_matched_controls>)
endif()
add_executable(am_e2b src/e2b.cpp)
if(BUILD_TESTING)
  add_executable(am_junction_tests tests/junction.cpp)
  target_include_directories(am_junction_tests PRIVATE src)
  add_test(NAME junction COMMAND am_junction_tests)
  add_test(NAME e2b COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/e2b.py $<TARGET_FILE:am_e2b>)
endif()
add_executable(am_transfer src/transfer.cpp)
if(BUILD_TESTING)
  add_test(NAME transfer COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/transfer.py $<TARGET_FILE:am_transfer>)
endif()
add_executable(am_timing src/timing.cpp)
if(BUILD_TESTING)
  add_test(NAME timing COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/timing.py $<TARGET_FILE:am_timing>)
endif()
add_executable(am_schedules src/schedules.cpp)
if(BUILD_TESTING)
  add_test(NAME schedules COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/schedules.py $<TARGET_FILE:am_schedules> $<TARGET_FILE:am_timing>)
endif()
add_executable(am_census src/census.cpp)
if(BUILD_TESTING)
  add_test(NAME census COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/census.py $<TARGET_FILE:am_census>)
endif()
add_executable(am_neighbors src/neighbors.cpp)
if(BUILD_TESTING)
  add_test(NAME neighbors COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/neighbors.py $<TARGET_FILE:am_neighbors> $<TARGET_FILE:am_census>)
endif()
if(BUILD_TESTING)
  add_test(NAME paths COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/paths.py)
endif()
add_executable(am_inheritance src/inheritance.cpp)
if(BUILD_TESTING)
  add_test(NAME inheritance COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/inheritance.py $<TARGET_FILE:am_inheritance>
    $<TARGET_FILE:am_schedules> $<TARGET_FILE:am_census>)
endif()
if(BUILD_TESTING)
  add_test(NAME neutral COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/neutral.py $<TARGET_FILE:am_neighbors>)
endif()
add_executable(am_delayed src/delayed.cpp)
if(BUILD_TESTING)
  add_test(NAME delayed COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/delayed.py $<TARGET_FILE:am_delayed>)
endif()
if(BUILD_TESTING)
  add_test(NAME repeatability COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/repeatability.py $<TARGET_FILE:am_delayed>)
endif()
add_executable(am_activation src/activation.cpp)
if(BUILD_TESTING)
  add_test(NAME activation COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/activation.py $<TARGET_FILE:am_activation>
    $<TARGET_FILE:am_delayed> $<TARGET_FILE:am_census>)
endif()
if(BUILD_TESTING)
  add_test(NAME portability COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/portability.py $<TARGET_FILE:am_schedules>)
endif()
if(BUILD_TESTING)
  add_test(NAME rescore COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/rescore.py $<TARGET_FILE:am_census>)
endif()
if(BUILD_TESTING)
  add_test(NAME pinned COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/pinned.py $<TARGET_FILE:am_activation>
    $<TARGET_FILE:am_census>)
endif()
if(BUILD_TESTING)
  add_test(NAME retention COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/retention.py)
endif()
if(BUILD_TESTING)
  add_test(NAME lineage COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/lineage.py)
endif()
if(BUILD_TESTING)
  add_test(NAME selection COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/selection.py)
endif()
if(BUILD_TESTING)
  add_test(NAME ties COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/ties.py $<TARGET_FILE:am_activation>)
endif()
if(BUILD_TESTING)
  add_test(NAME exploration COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/exploration.py)
endif()
if(BUILD_TESTING)
  add_test(NAME factorial COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/factorial.py $<TARGET_FILE:am_activation>)
endif()
if(BUILD_TESTING)
  add_test(NAME copying COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/copying.py)
endif()
if(BUILD_TESTING)
  add_test(NAME inheritance_ties COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/inheritance_ties.py $<TARGET_FILE:am_inheritance>)
endif()
add_executable(am_prior_selection src/prior_selection.cpp)
if(BUILD_TESTING)
  add_test(NAME prior_selection COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/prior_selection.py $<TARGET_FILE:am_prior_selection>)
endif()
if(BUILD_TESTING)
  add_test(NAME founder_choice COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/founder_choice.py $<TARGET_FILE:am_prior_selection>)
endif()
if(BUILD_TESTING)
  add_test(NAME ceiling COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/ceiling.py $<TARGET_FILE:am_prior_selection>)
endif()
add_executable(am_acquisition src/acquisition.cpp)
if(BUILD_TESTING)
  add_test(NAME acquisition COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/acquisition.py $<TARGET_FILE:am_acquisition>)
endif()
if(BUILD_TESTING)
  add_test(NAME precision COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/precision.py)
endif()
add_executable(am_experience src/experience.cpp)
if(BUILD_TESTING)
  add_test(NAME experience COMMAND am_experience fixture)
endif()
if(BUILD_TESTING)
  add_test(NAME interference COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/interference.py)
endif()
if(BUILD_TESTING)
  add_test(NAME partial COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/partial.py)
endif()
if(BUILD_TESTING)
  add_test(NAME margins COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/margins.py)
endif()
if(BUILD_TESTING)
  add_test(NAME organization COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/organization.py)
endif()
add_executable(am_load src/load.cpp)
if(BUILD_TESTING)
  add_test(NAME load_controls COMMAND am_load fixture)
  add_test(NAME load_audit COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/load_audit.py)
endif()
if(BUILD_TESTING)
  add_test(NAME protection COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/protection.py)
endif()
if(BUILD_TESTING)
  add_test(NAME redirect COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/redirect.py)
endif()
if(BUILD_TESTING)
  add_test(NAME longitudinal COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/longitudinal.py)
endif()
if(BUILD_TESTING)
  add_test(NAME capacity COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/capacity.py)
endif()
if(BUILD_TESTING)
  add_test(NAME correction COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/correction.py)
endif()
if(BUILD_TESTING)
  add_test(NAME segment COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/segment.py)
endif()
if(BUILD_TESTING)
  add_test(NAME directions COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/directions.py)
endif()
if(BUILD_TESTING)
  add_test(NAME adaptive COMMAND ${Python3_EXECUTABLE}
    ${CMAKE_CURRENT_SOURCE_DIR}/tests/adaptive.py)
endif()
