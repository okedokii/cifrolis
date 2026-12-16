# Cifrolis branding

The installer follows the branding operations in [Fennec 162.0.0 prebuild.sh](https://gitlab.com/relan/fennecbuild/-/blob/b065c1071a5f2c7fa87f102fcba385d82681467f/prebuild.sh). It uses the same 40 relative resource paths as [fenix-overlay](https://gitlab.com/relan/fennecbuild/-/tree/b065c1071a5f2c7fa87f102fcba385d82681467f/fenix-overlay), with Cifrolis artwork. The density-specific WebP files and Android XML drawables are prepared once and committed. They are copied, not regenerated, during a build.

The original Cifrolis color logo and approved monochrome SVG are retained as source assets. The search widget preview is adapted from the corresponding Fennec overlay; the static splash and adaptive-icon XML layouts retain their upstream MPL notices. The sharing patch is copied from the same pinned Fennec revision, with the original Firefox source remaining under its applicable MPL terms. See [Fennec's license and attribution](https://gitlab.com/relan/fennecbuild/-/tree/b065c1071a5f2c7fa87f102fcba385d82681467f).

Only the Fennec branding operations are applied: replace names, adjust profiler identifiers, copy artwork, use static splash and disable the Sent from Firefox footer. No Gecko branding changes, additional image generation, custom localization audit, telemetry changes, or extra build dependencies.
