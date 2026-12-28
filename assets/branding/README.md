# SafeGram owner-provided branding

The approved purple square artwork is the canonical SafeGram Android launcher icon.

- The build script decodes `safegram-icon-purple.webp.b64` and places it in
  `TMessagesProj/src/main/res/drawable-nodpi/ic_safegram_launcher_image.webp`.
- Legacy launcher resources point to that image.
- Adaptive launcher resources use the same single image as the foreground over a
  transparent background. The plane is not drawn a second time.
- Android manifests for the app flavors are assigned the same launcher and round
  launcher resources.
- Splash artwork references are redirected to the same approved image.
- Blue and graphite artworks are alternate identity variants, not layers of the
  primary launcher icon. They remain optional; the build does not depend on them.

The original supplied purple image is a WebP image despite its uploaded `.png`
filename. The build resource is stored as WebP accordingly.
