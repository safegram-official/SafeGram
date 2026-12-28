# SafeGram 3.0 Beta 3

SafeGram is an Android Telegram client project. The Android client is built from a pinned, modified Telegram/Cherrygram source tree with SafeGram branding and independently maintained patches.

## SafeGram identity

- Application name: **SafeGram**
- Version target: **3.0-beta.3**
- Android application ID: `com.safegram.app`
- Owner/contact: [@scam_beta](https://t.me/scam_beta)
- Official channel: [@safegram_news](https://t.me/safegram_news)
- Contact email: safegram@mail.ru
- Repository: https://github.com/safegram-official/SafeGram

## Build and source pipeline

The 3.0 Beta 3 GitHub Actions workflow fetches the exact upstream Cherrygram commit `8782f154836876fad2950ad4a818b2cfde5fad56`, applies the SafeGram patches 0001–0007, runs `scripts/rebrand_safegram.py`, performs source/resource checks, and then builds the SafeGram 3.0 Beta 3 Android debug APK.

The rebrand step moves the former Cherrygram package to `com.safegram.client`, updates the user-visible application name, links, version and launcher mark, and preserves upstream copyright headers, the GPL license, `ADDITIONAL_TERMS.md`, and the required About-screen statement that SafeGram is based on Cherrygram.

The build disables upstream Firebase analytics, Cherrygram remote configuration and donation refresh until SafeGram has its own reviewed services. It does not import Cherrygram's Firebase configuration, Google Maps key, or signing key. Google Maps tiles will remain unavailable until SafeGram supplies its own Maps API key. CI creates a temporary debug keystore matching the upstream debug signing configuration, verifies it before compilation, and removes it after the job. Because that key is ephemeral, each CI APK may require uninstalling the previous debug APK before installing the next one.

## Audit status and limitations

- [x] Source pinned to an exact upstream commit.
- [x] SafeGram feature patches 0001–0007 included.
- [x] Deterministic SafeGram source rebranding added.
- [x] Static XML/source audit added before compilation.
- [x] Missing JNI bridge in the small Android foundation module added.
- [ ] Successful complete Android compile and APK artifact.
- [ ] Install and runtime regression test on a physical Android device.
- [ ] Add valid SafeGram Telegram API ID and API hash through private CI secrets before account login testing.

The repository does not claim that every feature is complete merely because its setting or menu entry exists. The build workflow must pass, the APK must be installed, and the app must be tested before a release is considered ready.

## Licensing and attribution

SafeGram is a modified version based on Cherrygram and Telegram for Android. It is not endorsed by the Cherrygram authors. All upstream copyright notices, licenses, and applicable additional terms are retained. The original source project is https://github.com/arsLan4k1390/Cherrygram.