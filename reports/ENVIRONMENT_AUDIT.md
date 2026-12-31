# Development Environment Audit — 31 December 2026

| Tool / capability | Result | Notes |
|---|---|---|
| Node.js | Available | v22.16.0 |
| npm | Available | v10.9.2 |
| npm registry | Blocked | DNS `EAI_AGAIN` when resolving registry.npmjs.org; no Three.js/Vite/Rapier cache found. |
| Blender | Not installed | No binary or `bpy` module found. Blender scripts are prepared but not executed. |
| Python | Available | 3.13.5 |
| trimesh | Available | 4.11.1; used for original prototype GLB export. |
| Pillow / NumPy / python-docx | Available | Used for texture generation, map layout and design documents. |
| Playwright | Available | 1.57.0; Python binding installed. |
| Chromium | Available | `/usr/bin/chromium`; headless launch works. |
| Screenshot capability | Partial PASS | In-memory HTML screenshot works. Local HTTP and file navigation blocked by administrator policy. |
| WebGL2 | Not available in tested headless runtime | Renderer viewer cannot be validated in browser here. |
| VTK GLTF importer | Available | Used for offline GLB geometry inspection; these renders are not gameplay screenshots. |

## Decision
The current environment can generate and integrity-check procedural GLB prototypes, create documents, and render offline model inspection images. It cannot presently execute Blender, install the preferred Three.js stack, or validate the asset viewer/game through browser WebGL. The project must not claim a playable game or final photorealistic asset pipeline until those blockers are resolved.
