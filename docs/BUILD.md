# Build environment

The project pins the following toolchain versions:

| Component | Version |
| --- | --- |
| Android Gradle Plugin | 9.4.1 |
| Gradle | 9.6.0 |
| Kotlin Gradle Plugin | 2.2.10 (AGP 9.4 built-in default) |
| JDK | 17 |
| Android SDK Platform | 36 |
| Android NDK | 28.2.13676358 |
| CMake | 3.22.1 |

Kotlin is enabled by Android Gradle Plugin 9.x. Do not apply the legacy
`org.jetbrains.kotlin.android` plugin alongside AGP built-in Kotlin.

Install the matching Android SDK Platform, NDK, and CMake package through
Android Studio's SDK Manager.

## Build

Open the repository as a Gradle project in Android Studio and sync it using
the pinned Gradle version. For a terminal build, Gradle 9.6.0 must be available
on PATH:

```bash
gradle :app:assembleDebug
```

The debug APK is written to:

```
app/build/outputs/apk/debug/app-debug.apk
```

This initial repository foundation does not yet include the Gradle wrapper
bootstrap JAR/scripts. A wrapper should be generated and committed before
making wrapper-based CI or terminal builds the required project workflow.
