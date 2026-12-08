# FAST-NUCES Islamabad Campus — Real-World 3D Digital Twin

True-scale (`1 BU = 1 m`, `EPSG:32643` UTM Zone 43N) evidence-based 3D architectural reconstruction of the **National University of Computer and Emerging Sciences (FAST-NUCES), Islamabad Campus** (`3 A.K. Brohi Road, Sector H-11/4, Islamabad`), built with deterministic Blender 5.2 Python scripts (`bpy`/`bmesh`), GIS vector & DEM elevation data, official campus photography, and 2023–2026 drone/walkthrough verification.

## Key Campus Developments Modeled
- **Block A (`FAST School of Management`):** 15-bay East courtyard facade, peach-brick & turquoise mosaic portal, twin mini cupolas, 12-sided drum & ribbed turquoise dome, rooftop solar arrays, and documented Lobby & Auditorium interiors.
- **Block B (`FAST School of Engineering`):** L-wing courtyard arcade, `"B"` portal, iconic open 3-story helical staircase tower, 2nd turquoise dome, and rooftop solar arrays.
- **Block C (`Computing West, 2019`):** 8-level building with 10 diagonal V-struts, red-brick front plaza, Level 2 slanted terrace canopy, West pergola cafeteria courtyard, B1 Cafeteria interior, and H.U. Beg Central Library interior.
- **Block D (`Computing East, ~2025–2026`):** Twin 8-level eastern expansion replacing the former Warehouse & old Mosque site, connected via 5-level enclosed skybridges to Block C, with vertical ground glazing, 5-bay Level 2 open loggia, 4-slit projecting corner towers, Level 2 veranda seating, and Oct 2026 panoramic glass elevator core.
- **Relocated FAST Mosque:** Positioned north of the Basketball & Tennis courts toward A.K. Brohi Road (`sloped grey metal roof, cream parapet walls, south entrance awning, east ablution annex`).
- **Grounds & Site Infrastructure:** Main Gatehouse & barrier arms, 3 North Parking solar carports, East covered parking, Cricket Ground, painted Basketball & Tennis courts, Futsal turf pitches, FSM 3-tier fountain plaza, iconic CS Lawn Banyan tree, Araucaria pine, white-and-red painted avenue trees, and Margalla Hills horizon backdrop.

## Deliverables
- `deliverables/FAST_Islamabad_01_Blockout.blend`
- `deliverables/FAST_Islamabad_02_Exterior.blend`
- `deliverables/FAST_Islamabad_03_Exterior_Interior.blend`
- `deliverables/FAST_Islamabad_04_Photorealistic.blend`
- `deliverables/FAST_Islamabad_FINAL.blend`
- `deliverables/FAST_Islamabad_Campus.glb` (`5.4 MB` lightweight interactive export)

## Rebuilding from Source
```bash
blender -b --python scripts/build_final_and_validate.py
```

## Documentation & Validation
- [Production Plan](docs/PRODUCTION_PLAN.md)
- [Reference Atlas](docs/REFERENCE_ATLAS.md)
- [Accuracy & Uncertainty Report](docs/ACCURACY_AND_UNCERTAINTY_REPORT.md)
- [Asset & Source Attribution](docs/ASSET_AND_SOURCE_ATTRIBUTION.md)
- [Final Validation Report](docs/FINAL_VALIDATION_REPORT.md)
- [Technical Audit JSON](validation/technical_audit.json)
