# FAST-NUCES Islamabad Campus — Accuracy & Uncertainty Report

## 1. Coordinate System & Scale Integrity
- **Units:** `1.0 Blender Unit = 1.0 Metre` (`METRIC`, `scale_length = 1.0`), verified in `validation/technical_audit.json`.
- **Geographic Reference:** WGS84 (`EPSG:4326`) centered at `33.65646587° N, 73.01643648° E` (`3 A.K. Brohi Road, Sector H-11/4, Islamabad`).
- **Projected CRS:** UTM Zone 43N (`EPSG:32643`), local origin `(0, 0)` anchored at `(316073.83 E, 3725831.55 N)`, `+Y = True North`, campus architectural grid oriented at `+30.0°` CCW from East.
- **Elevation Datum:** Local `z = 0` anchored to `542.61 m ASL` (derived from 7x7 Copernicus/SRTM 30m DEM grid ranging `535.0 m` to `552.0 m ASL` SW-to-NE).

## 2. Verification & Confidence Classification by Component

| Component | Confidence | Dimensional/Spatial Basis | Quantified Uncertainty / Notes |
|---|---|---|---|
| **Campus Boundary & Roads** | **Verified** | OSM `WAY 212033242` (`62,321 m²`) + surrounding road vectors | `±1.0–2.0 m` typical OSM positional accuracy |
| **Block A (FSM)** | **Verified** (footprint/bays), **Estimated** (heights) | OSM `WAY 979951495` (`32.2 x 75.9 m`), `campus-100.webp`, `fsm-photo-3.webp`, `VID-01/04` | Footprint delta `0.0 m`; floor-to-floor heights estimated (`±0.5 m`/floor, total `~15.5 m`, dome `~22.5 m`) from bay aspect ratios. West rear wall bays `Inferred`. |
| **Block B (FSE)** | **Verified** (footprint/courtyard), **Estimated** (heights) | OSM `WAY 979951496` (`2,780 m²` L-wing), `fse-photo-2.webp`, `VID-01/02/03` | Footprint matches OSM; spiral stair tower radius & 2nd dome height estimated from courtyard elevation photos (`±1.0 m`). South/West outer walls partially `Inferred`. |
| **Block C (Computing West, 2019)** | **Verified** (footprint/facade), **Estimated** (heights) | OSM `WAY 1213959846` (`62.7 x 27.8 m`), `VID-01 (frame_020)`, `fsc-photo-1.webp`, `VID-03 (f_023)` | 8-level massing, 10 diagonal V-struts, L2 terrace awning, West pergola courtyard verified visually; total height `~32–34 m` estimated (`±1.5 m`). South rear elevation `Inferred`. |
| **Block D (Computing East, 2025)** | **Estimated** (footprint/heights), **Verified** (existence & front/west facade) | `campus-1.webp`, `campus-8.webp`, `VID-03 (f_011, f_012)`, `VID-05 (Oct 2026)`, user confirmation | Absent from OSM & pre-2025 drone imagery. Placed over cleared former `Warehouse` (`1213959856`) + old `Mosque` (`1213959857`) zone (`~62.5 x 27.7 m`, `~8 m` skybridge gap to Block C); footprint precision `±2.5–3.5 m`. South rear elevation `Inferred`. |
| **FAST Mosque (Relocated)** | **Estimated** | `VID-03 (e_021, e_022)` + user verification | Relocated north of Basketball & Tennis courts toward A.K. Brohi Rd (`~30 x 22 m` hall + right annex); footprint & height (`~6.2 m`) estimated (`±2.0–3.0 m`). Interior not modeled (`Unknown`). |
| **Sports Courts & Lawns** | **Verified** | OSM footprints (`Lawn_FSM` `0.0 m` delta, `Cricket` `0.0 m` delta), `campus-6.webp`, `VID-01/02` | Basketball, Tennis, Futsal, Cricket, FSM/EE/CS lawns match GIS polygons; CS Lawn northern edge trimmed at `v=+36 m` to match North Parking solar carports seen in 2024 drone footage. |
| **Public Interiors** | **Estimated** (appearance/fixtures), **Inferred** (exact room partitions) | `campus-3/7/9.webp`, `teacher-1.webp`, `VID-03`, `VID-05` | Official blueprints are non-public. Lobby, Auditorium, B1 Cafeteria, H.U. Beg Library, Level 2 Veranda, and East Covered Parking are built cleanly inside verified exterior shell boundaries using observed room proportions, furniture, ceiling grids, and signage. |
| **Terrain Topography** | **Estimated** | Copernicus/SRTM 30m grid (`GIS-02`) smoothed macro slope | Macro SW-to-NE drop (`~4 m` across campus) preserved; micro retaining steps between lawns/plazas idealized (`±0.5–1.0 m`). |

## 3. Known Limitations & Non-Public Elements
- Private faculty offices, restricted server rooms, mechanical shafts, and rear service alleys lacking public imagery are conservatively represented or left unmodeled (`Unknown`) rather than fabricated.
- Texture maps are procedurally synthesized in Cycles PBR nodes (`Principled BSDF`) calibrated to color-balanced daytime references so all `.blend` files remain 100% self-contained and portable with zero external missing file paths.
