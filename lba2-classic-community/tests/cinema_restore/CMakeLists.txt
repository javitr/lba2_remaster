add_executable(test_cinema_restore test_cinema_restore.cpp)
target_include_directories(test_cinema_restore PRIVATE
    ${CMAKE_SOURCE_DIR}/SOURCES
    ${CMAKE_SOURCE_DIR}/LIB386/H
    ${CMAKE_SOURCE_DIR}/tests
)
target_link_libraries(test_cinema_restore PRIVATE svg poly sys)
set_target_properties(test_cinema_restore PROPERTIES CXX_STANDARD 11)

add_test(NAME test_cinema_restore COMMAND test_cinema_restore)
register_host_test(test_cinema_restore)
