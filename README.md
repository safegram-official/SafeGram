# SafeGram

SafeGram is a new Android Telegram-client project. The initial foundation uses
Kotlin for Android integration and C++20 for the native core, connected through
JNI.

## Repository status

**Milestone 0 — project foundation**

- Android application entry point.
- Native C++ shared library.
- Minimal JNI call from Kotlin into the native core.
- Pinned Android/Gradle/Kotlin/NDK/CMake toolchain.
- Architecture and build documentation.

The startup screen is temporary. SafeGram's custom UI engine, network engine,
Telegram protocol integration, account management, and product features have
not been implemented yet.

## Build requirements

See [docs/BUILD.md](docs/BUILD.md) for the pinned toolchain and build steps.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for module boundaries and
engineering rules.
