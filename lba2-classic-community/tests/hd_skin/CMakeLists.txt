# Host test for the HD body pack's reader and skinning (SOURCES/HDSKIN.H).
# Header-only pure functions: no engine sources to link, runs anywhere.
add_executable(test_hd_skin test_hd_skin.cpp)

target_include_directories(test_hd_skin PRIVATE
    ${CMAKE_SOURCE_DIR}/SOURCES     # HDSKIN.H
    ${CMAKE_SOURCE_DIR}/LIB386/H    # SYSTEM/
    ${CMAKE_SOURCE_DIR}/tests       # test_harness.h
)
target_compile_definitions(test_hd_skin PRIVATE
    "TEST_SOURCE_ROOT=\"${CMAKE_SOURCE_DIR}/\""
)
set_target_properties(test_hd_skin PROPERTIES CXX_STANDARD 11)

add_test(NAME test_hd_skin COMMAND test_hd_skin)
register_host_test(test_hd_skin)
