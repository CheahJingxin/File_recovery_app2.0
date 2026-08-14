# Builds the `recovery_engine` pybind11 extension module.

cmake_minimum_required(VERSION 3.18)

find_package(pybind11 CONFIG QUIET)
if (NOT pybind11_FOUND)
    # Fall back to asking the active Python interpreter where its
    # pybind11 install lives (works with `pip install pybind11`).
    execute_process(
        COMMAND "${Python_EXECUTABLE}" -m pybind11 --cmakedir
        OUTPUT_VARIABLE pybind11_DIR
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
    find_package(pybind11 CONFIG REQUIRED)
endif()

set(RECOVERY_SOURCES
    src/adb_client.cpp
    src/usb_manager.cpp
    src/device_manager.cpp
    src/fs_scanner.cpp
    src/metadata_extractor.cpp
    src/recovery_algorithm.cpp
    src/recovery_engine.cpp
    src/thread_manager.cpp
    src/logger.cpp
)

pybind11_add_module(recovery_engine
    python/bindings.cpp
    ${RECOVERY_SOURCES}
)

target_include_directories(recovery_engine PRIVATE include)
target_compile_features(recovery_engine PRIVATE cxx_std_17)

if (WIN32)
    target_link_libraries(recovery_engine PRIVATE ws2_32)
endif()

if (UNIX)
    find_package(Threads REQUIRED)
    target_link_libraries(recovery_engine PRIVATE Threads::Threads)
endif()

# Land the built module next to the Python app so `python -m app` can
# `import recovery_engine` without extra PYTHONPATH setup.
set_target_properties(recovery_engine PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/python"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/python"
)
