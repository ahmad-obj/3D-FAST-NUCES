# FAST-NUCES Islamabad Campus — 3D Digital Twin Production Plan

## 1. Environment & Capabilities Summary
- **Blender:** 5.2.0 LTS (`/usr/local/bin/blender`), Python 3.13.13 bundled.
  - Verified render engines: `CYCLES` (3.6s denoised test), `BLENDER_EEVEE` (8.1s test), `BLENDER_WORKBENCH`.
  - Headless deterministic Python execution (`blender -b --python <script.py>`) will drive all scene assembly, parametric modeling, material linking, validation checks, and camera rendering.
- **GIS & Spatial Stack:** Dedicated `.venv` with `shapely 2.2.0`, `pyproj 3.8.0`, `numpy 2.5.5`, `pillow 13.0.0`, `requests 2.34.2`.
- **Media & Browser Tools:** `ffmpeg`, `chromium`, `google-chrome`, `imagemagick` (`convert`/`magick`), `playwright` (in workspace root `.venv`), `search_web`.
- **Hardware Constraints:** 12-thread Intel i7-1355U, 7.3 GiB RAM, Intel Raptor Lake-P UHD Graphics (CPU Cycles with OpenImageDenoise). Geometry instancing, linked collections, and clean low-overhead meshes are prioritized for responsiveness.

## 2. Coordinate Reference System & Metric Scale
- **Units:** 1 Blender Unit = 1.0 metre (`unit_settings.system = 'METRIC'`, `scale_length = 1.0`).
- **Geographic CRS:** WGS84 (`EPSG:4326`).
- **Projected CRS:** UTM Zone 43N (`EPSG:32643`), standard metric projection for Islamabad (`~73.016° E, 33.656° N`).
- **Local Blender Origin `(0, 0, 0)`:** Anchored at the campus centroid/reference benchmark in `EPSG:32643` (exact coordinates recorded in `gis/crs_config.json`), with `+Y` aligned to True North (UTM grid north, meridian convergence ~`-0.9°` documented), `+X` East, and `+Z` Up relative to verified campus ground datum (mean ground elevation ~530–540 m ASL, exact local zero set to main plaza/front entrance datum and ASL offset recorded).

## 3. Reconstruction Strategy by Component
- **Footprints, Roads, Site Layout:** Cross-verify OpenStreetMap API v0.6 vector data, Microsoft/Google Open Buildings / Overture Maps (if reachable), official campus site maps/diagrams, and aerial/satellite reference imagery.
- **Terrain & Elevation:** Query Open-Meteo / Open-Elevation / Copernicus DEM (30m) + visible ground-level steps, plinths, retaining walls, and basement/lower-ground transitions observed in campus tours and photos.
- **Buildings (Block A, B, C, D, Mosque, Cafeteria, Admin/Library, Guardhouses, Sports/Parking):** Modular deterministic Blender Python builders per building (`scripts/buildings/block_a.py`, etc.), separating verified primary structure, parametric window/column/railing bays, and documented architectural ornaments.
- **Interiors:** Separate toggleable Blender collections (`Interior_BlockD_Library`, `Interior_Cafeteria`, `Interior_Lobby`, `Interior_Classrooms`, etc.) strictly aligned to exterior shells, built only where photographic/video evidence exists (otherwise clearly marked representative/unknown).
- **Materials & Vegetation:** Procedural + downloaded/baked PBR textures with physical real-world UV scale; instanced trees, hedges, lawns, pavers, and site furniture.

## 4. Confidence & Evidence Classification
Every building, dimension, and major feature is tagged in `measurements/campus_registry.json` and on Blender object custom properties (`confidence`: `Verified` | `Estimated` | `Inferred` | `Unknown`, plus `evidence_sources`).

## 5. Project Directory Structure
- `docs/` — Production plan, accuracy & uncertainty report, validation report.
- `gis/` — Raw OSM, elevation DEM, CRS config, projected GeoJSON/JSON footprints.
- `measurements/` — Dimension logs, building registry, confidence tags, fSpy/photometric derivations.
- `references/` — Manifest (`manifest.json`), downloaded images, video frames, and building-by-building visual atlas.
- `scripts/` — Modular Blender Python builders, material library, validation suite, render rigs.
- `assets/` — Textures, materials, reusable architectural modules.
- `blend/` — Checkpoints (`01_Blockout`, `02_Exterior`, `03_Exterior_Interior`, `04_Photorealistic`, `FINAL`).
- `renders/` — Phase-by-phase orthographic, aerial, ground, interior, and reference-comparison renders.
- `validation/` — Automated geometry/normal/intersection checks and comparison overlays.
- `deliverables/` — Final `.blend` checkpoints, `.glb` export, reports, and presentation renders.

## 6. Validation Gates
Each phase concludes with automated technical checks + visual inspection of rendered PNGs (`read_file`) + comparison against independent photographic/spatial evidence before advancing.
