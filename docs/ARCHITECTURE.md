# SafeGram architecture

## Current foundation

SafeGram is an Android application with a Kotlin platform layer and a C++20 native
core connected through JNI.

- **Android application layer (Kotlin):** Android lifecycle, permissions,
  platform integration, and the application entry point.
- **UI engine (planned):** a dedicated presentation subsystem. The current
  Activity contains only a temporary startup view and is not the final UI.
- **Native core (C++):** platform-independent business logic. Android-specific
  calls must stay behind narrow JNI/platform boundaries.
- **Network engine (planned):** an isolated subsystem for transport, connection
  lifecycle, retries, and protocol integration. It is not implemented yet.
- **Storage (planned):** an isolated persistence layer with explicit ownership,
  migrations, and encryption decisions.

## Dependency direction

The Android-facing layer may call public native interfaces through JNI.
Core code must not depend on Android UI classes. New native modules should
depend on core interfaces rather than on Activity or View classes.

## Engineering rules

1. Keep secrets, API hashes, signing keys, and local machine paths out of Git.
2. Keep network and storage code out of the Activity.
3. Add third-party dependencies only when there is a concrete need and a
   reviewed version.
4. Keep debug and release configuration explicit.
5. Add tests alongside each subsystem before expanding its responsibilities.
6. Do not claim Telegram protocol support until the protocol implementation and
   its interoperability tests exist.

## Current milestone

Milestone 0: a launchable Android shell, a separately compiled native library,
and a verified JNI boundary. The Telegram client, custom UI engine, network
engine, persistence, and product features are future milestones.
