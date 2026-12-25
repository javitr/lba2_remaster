# Host test for the HD model pack's reader (SOURCES/HDPACK.H).
# Header-only pure functions: no engine sources to link, runs anywhere.
add_executable(test_hd_pack test_hd_pack.cpp)

target_include_directories(test_hd_pack PRIVATE
    ${CMAKE_SOURCE_DIR}/SOURCES     # HDPACK.H
    ${CMAKE_SOURCE_DIR}/LIB386/H    # SYSTEM/
    ${CMAKE_SOURCE_DIR}/tests       # test_harness.h
)
target_compile_definitions(test_hd_pack PRIVATE
    "TEST_SOURCE_ROOT=\"${CMAKE_SOURCE_DIR}/\""
)
set_target_properties(test_hd_pack PROPERTIES CXX_STANDARD 11)

add_test(NAME test_hd_pack COMMAND test_hd_pack)
register_host_test(test_hd_pack)

add_executable(test_hd_isle test_hd_isle.cpp)
target_include_directories(test_hd_isle PRIVATE ${CMAKE_SOURCE_DIR}/SOURCES ${CMAKE_SOURCE_DIR}/LIB386/H)
target_link_libraries(test_hd_isle PRIVATE 3D sys)
set_target_properties(test_hd_isle PROPERTIES CXX_STANDARD 11)
add_test(NAME test_hd_isle COMMAND test_hd_isle)
register_host_test(test_hd_isle)
