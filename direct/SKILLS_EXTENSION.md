# EcoBlend skills extension — experimental procedural guide
Read STUDIO_SKILLS.md first. This is project guidance, not installed ChatGPT capabilities. No external scripts copied.
## Routing
Architecture -> DXF/IFC units, levels, surfaces and references.
Engineering -> FreeCAD first, CAD mm, validate solid and STEP roundtrip.
Anatomy -> source, license, laterality, specialist review; educational only unless clinically validated.
Motion/Games -> inspect armature, rest pose, weights, axes, fps, root motion and target engine. Preserve original action. Use explicit foot contact intervals, world-space targets, IK and blended transitions. Smooth swing curves without altering planted intervals. Measure world-space foot drift before/after and check penetration, knee flips and reachability. Bake a separate action and test export.
Electronics -> inspect schematic and board, ERC/DRC, verify footprints and ratings; no live actuator control by default.
Reality/Product -> PBR, UV, cameras, color management, provenance of generated textures.
QA -> record engine version, inputs, dimensions, object counts, errors, outputs, visual review; no success claim based solely on exit code.
Optimization -> 2 threads initially, textures 1024, sequential engines; preserve source and compare optimized copy, memory/time and appearance.
WebXR -> GLB meters, validator, mobile load, navigation and compatible device tests.
## Execution
Prefer direct bpy data API and explicit context. Use installed version documentation; isolate 4.0/4.4/5.x differences. CLI background, disable autoexec for untrusted blend, no arbitrary remote scripts. Only allowlisted JSON jobs with local authorization. No MCP for Blender/FreeCAD. External skills require source/license audit and pinning. Never publish private inputs.
