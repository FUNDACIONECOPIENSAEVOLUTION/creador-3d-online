# EcoBlend digital factory — multidisciplinary building dossier
Status: specification and Rust route preflight prototype; no automatic PDF reconstruction or engineering certification.
## Input
Local source register: discipline, filename, revision, page, scale, units, coordinate origin, level, provenance, missing information, approval. PDF vector/scan, DXF, IFC, STEP, FCStd, BLEND, images. Preserve originals; OCR and AI inferred geometry explicitly marked. Never infer cable gauge, pipe diameter, gas pressure or fire-system design from appearance.
## Disciplines
Architecture, structure, electric, data, grounding, cold_water, hot_water, sanitary, stormwater, irrigation, gas, fire_water, fire_alarm, ventilation, interiors, landscape, evacuation and risk.
Each segment: unique stable ID, system, endpoints XYZ in metres, outer diameter from source, source page/revision, verification status. Component register includes valves, junctions, equipment, alarms, exits, accessibility and maintenance zones. Keep networks in separate named CAD groups and Blender collections; export discipline GLBs and integrated GLB. Viewer toggles and labels are planned, not implemented here.
## Pipeline
1. Register sources and unresolved measurements.
2. Normalize coordinate systems and units (FreeCAD mm, glTF m).
3. Extract route data with reviewed local adapters. Rust eco_mep accepts TSV for geometric preflight: system, id, x1,y1,z1,x2,y2,z2,outer_diameter_m. No automatic source interpretation.
4. FreeCAD parametric geometry; Blender PBR materials, UV, lighting and photos, preserve editable originals. Render interior/exterior on demand, CPU budget.
5. Review geometric candidate overlaps, connectivity, clearances, doors and colliders; exact clash detection and engineering calculation separate future tools. Candidate overlaps are not verified clashes.
6. Export project dossier: source list, architecture, structure, electrical/data, water/sanitary/rainwater, gas, fire protection, risk/evacuation, quantities, material schedules, renders, editable files, IFC/GLB as supported, outstanding issues and approval record.
7. Safety gates: licensed specialists verify structural, electrical, gas, hydraulic, fire and evacuation design under applicable local codes; no construction-ready claim based solely on visualization. Keep assumptions and conceptual models explicitly labeled.
## Test
Synthetic independent routes, crossings, invalid values, missing source and inconsistent units; verify actual exported geometry and viewer screenshots with ECOAGENT in authorized local browser. No private plans/photos or credentials in GitHub.
