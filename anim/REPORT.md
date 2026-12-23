# Decorative Art Showcase Report (`anim-gpt`)

This branch adds a **strictly fictional, non-interactive decorative presentation clip** of a stylized cap breakaway inspired by the museum showcase preview (`v39` / `v40`). The `main` branch and all existing model/texture/render files on `main` were left completely untouched.

## Safety & Scope Boundary

- **Included:** original fictional gallery exhibition scene (`patriot_art_showcase.blend`) with zero internal mechanisms, zero drivers, zero embedded scripts, zero external libraries, zero real-world specifications; matching animated GLB, H.264 MP4, 4×3 PNG storyboard, 3 key PNG renders, 2 clean external static artistic previews from `v39`, generic reproducible Blender/media scripts, and `docs/SOURCES.md` / `docs/SHOTLIST.md`.
- **Not included / excluded on purpose:**
  - Raw/uncleaned `Patriot_Anim.blend` (excluded: working animation file, outside safe public art scope).
  - Functional mechanism clips (`deploy`, `stow`, `azimuth_*`, `drive_*`, `brake_stop`, `lights`, `idle`, `launch_*`, `after_launch`) and any real-world timing, kinematics, fire/smoke simulation, or missile geometry.
  - Internal node geometry, combat/launch/aiming/debugging logic, simulation caches, and third-party licensed assets/references.
  - `V39_Patriot_Clip_t025_RimRing.jpg` (excluded: test caption text in that capture still read `t=1.05 с` from the prior harness step).
  - Unrelated `M163` and abstract mini-game showcase captures (excluded: outside this repository's scope).
  - Any raw 102-frame PNG sequence (excluded after encoding `MP4` and storyboard PNG to keep the repository lightweight).
  - Any files `>= 100 MB` or private local paths/tokens/identifiers.

## Uploaded Files on `anim-gpt`

| Path | Description | Format |
|---|---|---|
| `anim/patriot_art_showcase.blend` | Standalone Blender `5.2.3 LTS` gallery monolith scene with 4-phase decorative rim/petal animation (`102` frames, `30 fps`). Verified: `0` text scripts, `0` drivers, `0` external libraries, `0` images. | Blender (`.blend`, compressed) |
| `anim/patriot_art_lid_preview.glb` | Exhibit-only animated glTF 2.0 binary (`25` nodes, `24` meshes, `19` object transform animation tracks, `0` external images/URIs; excludes floor, lights, cameras). | glTF Binary (`.glb`) |
| `anim/patriot_art_lid_preview.mp4` | Rendered preview video (`1280×720`, `30 fps`, `102` frames, `3.40 s`, H.264 `yuv420p`, `faststart`). | MP4 |
| `anim/patriot_art_lid_storyboard.png` | 4×3 contact sheet of 12 frames (`f001`–`f102`) with timestamps and artistic phase labels. | PNG |
| `anim/frames/frame_01_rim_ring.png` | Key frame `010` (`t = 0.30 s`): hollow 12-segment ivory-teal ring on closed facade. | PNG |
| `anim/frames/frame_02_petals_bloom.png` | Key frame `025` (`t = 0.80 s`): symmetric bloom of 6 matte wedge petals. | PNG |
| `anim/frames/frame_03_fade_return.png` | Key frame `070` (`t = 2.30 s`): smooth outward fade-out before returning. | PNG |
| `anim/previews/roblox_v39_petals_preview.jpg` | External static artistic preview showing the rim/petal overlay on the public static model (`v39`). | JPEG |
| `anim/previews/roblox_v39_fade_preview.jpg` | External static artistic preview showing the fading petals (`v39`). | JPEG |
| `anim/scripts/build_art_showcase.py` | Generic headless Blender `5.x` procedural generator for the gallery scene, GLB, and renders (no combat/mechanical logic, no hardcoded local paths). | Python |
| `anim/scripts/encode_media.py` | Generic `ffmpeg`/`imageio_ffmpeg` + `Pillow` encoder for MP4 and storyboard contact sheet. | Python |
| `anim/REPORT.md` | This report. | Markdown |
| `docs/SOURCES.md` | Verified permitted artistic sources and license status note. | Markdown |
| `docs/SHOTLIST.md` | Frame-by-frame visual shot list (`f001`–`f102`). | Markdown |

## Verification Summary

- **Blender scene audit:** headless reopen confirmed `BLEND_TEXTS: 0`, `BLEND_LIBRARIES: 0`, `BLEND_IMAGES: 0`, `BLEND_DRIVERS: 0`, only fictional gallery objects (`ArtPlinth`, `ArtPlinthTrim`, `ArtFacade*`, `ArtCap_Closed`, `ArtRimSeg_01..12`, `ArtPetal_01..06`, stage lights/camera/floor).
- **GLB audit:** valid glTF `2.0`, `134 300` bytes (`~0.13 MB`), `25` nodes, `24` meshes, `19` transform animation tracks (one per animated object action exported by Blender), `0` images/external URIs, `11` matte PBR materials.
- **Visual inspection:** storyboard and all 3 key frames visually reviewed after contrast/framing polish; all 6 petals and rim segments stay cleanly inside frame with no smoke, fire, clipping, or internal geometry.
- **License note:** `main` currently has no root `LICENSE` file. This branch does not add or fabricate a repository-wide license.
- **Privacy & size audit:** all new text files scanned for local drive/user paths, tokens, emails, and secrets; all added files are well under `1 MB` (limit `< 100 MB`).
- **Branch isolation:** created directly from `main`; `main` was not modified, merged, or force-pushed; repository visibility unchanged.

## Limitations

- The exported GLB contains `19` separate glTF object animation tracks (one per animated Blender object action); viewers expecting a single combined track should play all tracks simultaneously or re-group them in their target tool.
- The standalone `.blend` scene intentionally uses a fictional gallery monolith rather than `Patriot_AAA.blend` so no vehicle chassis or geometry is duplicated into `anim/`.
