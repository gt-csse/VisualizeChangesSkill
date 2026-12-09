cmake_minimum_required(VERSION 3.14)
project(tc LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(tc
  src/main.cpp
  src/lexer.cpp
  src/parser.cpp
  src/types.cpp
  src/typecheck.cpp
)

if(MSVC)
  target_compile_options(tc PRIVATE /W4)
else()
  target_compile_options(tc PRIVATE -Wall -Wextra -Wpedantic)
endif()

enable_testing()
add_test(NAME tc_cases
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/run_tests.sh $<TARGET_FILE:tc>)
