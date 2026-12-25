# Host test for the interior view's per-pixel depth (LIB386/H/3D/ISODEPTH.H).
# Header-only pure functions: no engine sources to link, runs anywhere.
add_executable(test_iso_depth test_iso_depth.cpp)

target_include_directories(test_iso_depth PRIVATE
    ${CMAKE_SOURCE_DIR}/LIB386/H    # 3D/ISODEPTH.H, SYSTEM/
    ${CMAKE_SOURCE_DIR}/tests       # test_harness.h
)
target_compile_definitions(test_iso_depth PRIVATE
    "TEST_SOURCE_ROOT=\"${CMAKE_SOURCE_DIR}/\""
)
set_target_properties(test_iso_depth PROPERTIES CXX_STANDARD 11)

add_test(NAME test_iso_depth COMMAND test_iso_depth)
register_host_test(test_iso_depth)
