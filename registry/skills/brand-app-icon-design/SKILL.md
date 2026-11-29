---
name: brand-app-icon-design
description: End-to-end 5-phase brand logo and cross-platform iOS/Android app icon design workflow (Creative Brief, Multi-Concept Matrix, Automated Mask & Scale Stress Testing, Apple HIG & Android Adaptive Export, and Brand Verification).
license: MIT
metadata:
  author: VAMFI
  version: "1.0.0"
  tags: [design, branding, ios, android, app-icon]
---

# Brand & App Icon Design Skill

Use this workflow whenever designing a flagship app icon, product mark, or cross-platform brand logo. Never stop at a single one-shot raster generation; always move from strategic brief -> multi-concept matrix -> objective stress tests -> compliant multi-platform export.

## Phase 1: Creative Brief & Category Cliché Mapping

Before generating any visual assets, lock in:
1. **Product Essence & Tone:** Core user transformation, visual mood, and target surface (e.g., high-contrast dark-slate utility vs. playful light app).
2. **Palette Architecture:** Exact hex values for background canvas, primary symbol accent, secondary highlight, and dark/light contrast pairs.
3. **Mark Type & Negative Rules:**
   - Use the **Single-Object Geometric Symbol** rule (one central bold silhouette or interlocking emblem).
   - **Zero text, letters, initials, or numbers** inside mobile app icons (unreadable at 29px and fragile in image generation).
   - Avoid category clichés (generic snoozing clocks, alarm bells, or moons-with-Zs for sleep/wake apps).
   - Submit **perfect 1:1 full-bleed square edges** with zero baked-in rounded corners (iOS applies squircle masks; Android applies adaptive circle/teardrop/squircle masks).
   - Respect the **Safe Zone**: keep every critical contour of the emblem inside the central **62–66%** of the canvas so Android `66/108dp` circular masks and iOS squircles never clip it.

## Phase 2: Concept Matrix Generation

Generate **3 genuinely distinct** structural directions rather than minor color tweaks:
- **Concept A (Hero Symbol):** Clear stylized pictorial mark rising cleanly across a geometric horizon or anchor.
- **Concept B (Negative-Space Emblem):** Ultra-bold container form (sun disc, shield, crest) with a crisp negative-space inner silhouette tuned for `16px`–`29px` extreme scaling.
- **Concept C (Architectural / Tactile Soft-3D Geometry):** Minimalist hardware-grade mark using subtle directional sheen / soft 3D depth while preserving crisp vector silhouettes.

Explicitly forbid text, watermarks, mockups, tilted phone frames, or noisy particle backgrounds in every prompt.

## Phase 3: Stress-Test Audit

Visually inspect every generated candidate AND render an automated contact sheet (`logo_stress_test.png`) testing each candidate under all 4 constraints:
1. **iOS Squircle Mask** (~22.4% continuous corner radius crop).
2. **Android Adaptive Circle Mask** (central 66/108 = ~61.1% diameter safety crop + full 108dp circle).
3. **Extreme Small Scaling (`60x60px` & `29x29px`):** Confirm the silhouette stays unmistakable without melting into a blur.
4. **Monochrome / High-Contrast Check:** Confirm value separation holds in grayscale and against both `#FFFFFF` light shelves and `#000000` AMOLED dark shelves.

Reject any candidate with garbled strokes, text artifacts, edge clipping, or muddy `29px` legibility.

## Phase 4: Platform-Compliant Multi-Asset Export

Using Python/Pillow (or vector pipeline) from the winning 1024x1024 master:
1. **Master Brand Assets (`docs/brand/`):**
   - `1024x1024` **opaque RGB** master PNG.
   - `512x512` PNG (`<= 1024 KB`) for Google Play Console and OAuth / Developer Portals.
2. **Apple iOS (`AppIcon.appiconset`):**
   - Export every slot in `Contents.json` as **opaque `RGB` (no alpha channel)**, exact square corners, exact pixel dimensions (`20x20`..`1024x1024`). Missing opacity triggers App Store rejection.
3. **Android Adaptive & Legacy Icons:**
   - **Adaptive Foreground (`drawable-xxxhdpi/ic_launcher_foreground.png`, `432x432` RGBA):** Scale the core symbol so it fills the central safe zone (`~264x264px` / 66dp out of 108dp) cleanly without harsh box edges over `colors.xml` solid background.
   - **Legacy Mipmaps (`mipmap-mdpi` `48px` through `mipmap-xxxhdpi` `192px`):** High-res downsampled `ic_launcher.png` using `LANCZOS`.

## Phase 5: Verification

- Inspect exported iOS PNG modes (`RGB`), dimensions, and Android adaptive circle crop visually.
- Rebuild native iOS / Android targets to verify zero asset compiler errors.
- See [Primary Sources](./references/sources.md) for official Apple HIG and Android Adaptive Icon specifications.
