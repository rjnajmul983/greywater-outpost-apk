# Operator A Surface Material Specification — v0.4.3

## Runtime target

Mobile landscape, touch-first browser/PWA, first-person gameplay. Keep texture sizes conservative and use material LOD/mipmapping in the eventual renderer.

## Material map layout

| Map | Resolution | Format | Use |
|---|---:|---|---|
| Base colour | 1024×1024 | JPEG | sRGB colour |
| Tangent normal | 1024×1024 | PNG | Linear tangent-space normal |
| Packed ORM | 512×512 | PNG | R = ambient occlusion, G = roughness, B = metallic |

## Material families

| Material | Surface profile | Roughness | Metallic |
|---|---|---:|---:|
| v04_trouser_olive | Ripstop weave | 0.93 | 0.00 |
| v04_uniform_olive | Twill weave | 0.91 | 0.00 |
| v04_canvas_coyote | Canvas warp/weft | 0.94 | 0.00 |
| v04_plate_carrier | Tactical nylon | 0.92 | 0.00 |
| v04_patch_muted | Woven patch | 0.90 | 0.00 |
| v04_polymer_graphite | Fine polymer grain | 0.79 | 0.04 |
| v04_rubber_black | Pebbled rubber | 0.98 | 0.00 |
| v04_boot_leather | Fine leather grain | 0.87 | 0.02 |
| v04_coated_steel | Coated metal wear | 0.47 | 0.68 |
| v04_brushed_steel | Directional brush grain | 0.31 | 0.86 |

## Notes

- Procedural microstructure and low-amplitude wear variation are intended to break up flat surfaces without introducing obvious repeated checker patterns.
- Normal strength is conservative (0.42) to reduce mobile shimmer and over-pronounced surface noise.
- AO references the red channel of the packed ORM texture at strength 0.65.
- Material map generation is deterministic per material name.
- These are candidate maps; validate in a glTF PBR renderer on physical phones before approving.
