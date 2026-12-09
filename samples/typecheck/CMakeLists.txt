cmake_minimum_required(VERSION 3.14)
project(tc LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(FLEX REQUIRED)
find_package(BISON REQUIRED)
find_package(Intl REQUIRED)
find_program(MSGFMT_EXECUTABLE msgfmt REQUIRED)
find_program(XGETTEXT_EXECUTABLE xgettext)
find_program(MSGMERGE_EXECUTABLE msgmerge)

# --- Scanner and parser, generated with flex and bison --------------------
# Generated files are compiled as C++ and land in the build tree.
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/gen)
file(MAKE_DIRECTORY ${GEN_DIR})

bison_target(TcParser src/parser.y ${GEN_DIR}/parser.tab.cpp
  DEFINES_FILE ${GEN_DIR}/parser.tab.hpp)
flex_target(TcLexer src/lexer.l ${GEN_DIR}/lexer.yy.cpp)
add_flex_bison_dependency(TcLexer TcParser)

# Generated code is not held to our warning flags.
set_source_files_properties(
  ${BISON_TcParser_OUTPUTS} ${FLEX_TcLexer_OUTPUTS}
  PROPERTIES COMPILE_OPTIONS "-w")

set(TC_SOURCES
  src/main.cpp
  src/i18n.cpp
  src/types.cpp
  src/typecheck.cpp
)

add_executable(tc ${TC_SOURCES} ${BISON_TcParser_OUTPUTS} ${FLEX_TcLexer_OUTPUTS})
target_include_directories(tc PRIVATE src ${GEN_DIR} ${Intl_INCLUDE_DIRS})
target_link_libraries(tc PRIVATE ${Intl_LIBRARIES})

if(MSVC)
  set_source_files_properties(${TC_SOURCES} PROPERTIES COMPILE_OPTIONS "/W4")
else()
  set_source_files_properties(${TC_SOURCES} PROPERTIES
    COMPILE_OPTIONS "-Wall;-Wextra;-Wpedantic")
endif()

# --- Message catalogs ------------------------------------------------------
# po/<lang>.po is compiled by msgfmt into <build>/locale/<lang>/LC_MESSAGES/tc.mo,
# which tc finds next to its executable (override with TC_LOCALEDIR).
set(TC_LANGUAGES ja ko zh_CN)
set(TC_MO_FILES)
foreach(lang IN LISTS TC_LANGUAGES)
  set(po ${CMAKE_CURRENT_SOURCE_DIR}/po/${lang}.po)
  set(mo ${CMAKE_CURRENT_BINARY_DIR}/locale/${lang}/LC_MESSAGES/tc.mo)
  add_custom_command(
    OUTPUT ${mo}
    COMMAND ${CMAKE_COMMAND} -E make_directory ${CMAKE_CURRENT_BINARY_DIR}/locale/${lang}/LC_MESSAGES
    COMMAND ${MSGFMT_EXECUTABLE} --check -o ${mo} ${po}
    DEPENDS ${po}
    COMMENT "msgfmt ${lang}.po -> locale/${lang}/LC_MESSAGES/tc.mo"
    VERBATIM)
  list(APPEND TC_MO_FILES ${mo})
endforeach()
add_custom_target(translations ALL DEPENDS ${TC_MO_FILES})

# `cmake --build build --target update-po` re-extracts messages into po/tc.pot
# and merges them into each po/<lang>.po (a maintainer step, not part of ALL).
if(XGETTEXT_EXECUTABLE AND MSGMERGE_EXECUTABLE)
  set(pot ${CMAKE_CURRENT_SOURCE_DIR}/po/tc.pot)
  set(update_cmds
    COMMAND ${XGETTEXT_EXECUTABLE} --language=C++ --from-code=UTF-8
            --keyword=_ --keyword=N_ --add-comments=TRANSLATORS:
            --package-name=tc --no-location
            -o ${pot}
            src/main.cpp src/types.cpp src/typecheck.cpp src/parser.y src/lexer.l)
  foreach(lang IN LISTS TC_LANGUAGES)
    list(APPEND update_cmds
      COMMAND ${MSGMERGE_EXECUTABLE} --update --backup=none --no-location
              po/${lang}.po ${pot})
  endforeach()
  add_custom_target(update-po ${update_cmds}
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    VERBATIM)
endif()

enable_testing()
add_test(NAME tc_cases
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/run_tests.sh $<TARGET_FILE:tc>)
