# SafeGram

SafeGram is an Android Telegram client project. The current repository contains the Android foundation, project specifications, audit notes, and the first seven feature patches intended for a pinned Cherrygram source revision.

## Current migration status

- [x] GitHub repository connected and writable.
- [x] Android foundation and project documentation migrated.
- [x] Feature patches 0001–0007 migrated (compressed patches stored as base64 text).
- [x] Manual GitHub Actions source-validation workflow added.
- [ ] Verify all patches against the pinned upstream source in GitHub Actions.
- [ ] Port and review the complete build/rebranding pipeline.
- [ ] Run Android compilation and produce the Beta 2.0 APK.

## Important

The repository is not yet a complete standalone Telegram client. The current Android app module is only a small project shell; the main Telegram/Cherrygram source is fetched by the validation workflow from the pinned upstream commit:

`8782f154836876fad2950ad4a818b2cfde5fad56`

The GitHub Actions workflow attempts an Android debug APK build and uploads the APK as a workflow artifact if compilation succeeds. Do not treat the presence of settings screens or patches as proof that every feature is implemented or working.

## Project information

- Owner: [@scam_beta](https://t.me/scam_beta)
- Official channel: [@safegram_news](https://t.me/safegram_news)
- Contact: safegram@mail.ru

## Licensing

SafeGram incorporates or adapts upstream open-source components. Preserve all required copyright notices, licenses, and applicable additional terms. See the audit documents in `docs/`.


Build workflow is configured in `.github/workflows/source-validation.yml` and runs on pushes to `main` and manual dispatch.
