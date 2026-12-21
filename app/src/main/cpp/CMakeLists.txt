cmake_minimum_required(VERSION 3.22.1)

project(safegram_core LANGUAGES CXX)

add_library(
    safegram_core
    SHARED
    core/version.cpp
    jni/native_bridge.cpp
)

target_include_directories(
    safegram_core
    PRIVATE
    include
)

target_compile_features(safegram_core PRIVATE cxx_std_20)
target_compile_options(safegram_core PRIVATE -Wall -Wextra -Wpedantic)
