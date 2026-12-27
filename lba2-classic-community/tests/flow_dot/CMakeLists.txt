add_executable(test_flow_dot flow_dot_probe.cpp)
target_include_directories(test_flow_dot PRIVATE ${CMAKE_SOURCE_DIR}/LIB386/H)

find_program(FLOW_DOT_TEST_PYTHON NAMES python3 python)
if(FLOW_DOT_TEST_PYTHON)
    add_test(NAME test_flow_dot COMMAND ${FLOW_DOT_TEST_PYTHON}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_flow_dot.py $<TARGET_FILE:test_flow_dot>)
    register_host_test(test_flow_dot)
endif()
