# EcoAgente Studio — visual review integration
Status: proposed, not implemented. ChatGPT Web remains controller; Direct Engine executes authorized jobs. No MCP for Blender/FreeCAD.
## Local review
Allow only exact loopback EcoBlend origins 8787/8788/8789 in an explicitly authorized local browser mode. No public tunnel, arbitrary navigation, arbitrary JS or filesystem access. Do not weaken existing EcoAgente public-browser restrictions. User may revoke access.
## Commands proposed
list_projects, select_project, fit, view_front, view_side, view_top, view_iso, orbit_bounded, zoom_bounded, select_object, inspect_bounds, capture_view. Use bounded typed arguments, project IDs and revision checks. Read-only visual review; geometry changes use existing authorized Direct Engine jobs, preserve originals.
## Review loop
Generate -> verify catalog and GLB -> capture four views -> inspect object bounds and materials -> compare against mission criteria -> propose correction -> authorized revision -> verify again. Limit iterations and stop on missing dimensions, failures or authorization. Private images remain local unless user explicitly shares them. Never publish private data to GitHub.
## Acceptance
Check HTTP service health, local Three.js dependencies and WebGL; test actual canvas, known cube dimensions, selection, orbit, capture and revision matching. Record failures explicitly. Existing Windows stable release unchanged.
