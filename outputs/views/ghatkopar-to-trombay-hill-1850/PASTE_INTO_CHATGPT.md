# Paste into ChatGPT: Ghatkopar toward Trombay, 1850

**Gate:** READY (warning). 21 research gaps accepted by the owner.

## Upload these images, in this order

1. `ghatkopar-to-trombay-hill-1850_geometry_control.png` (geometry control (land, water, tidal ground, landmasses, skyline))
2. `ghatkopar-to-trombay-hill-1850_natural_surface_control.png` (natural surface (land cover; legend below))
3. `ghatkopar-to-trombay-hill-1850_dated_construction_control.png` (dated construction (roads, causeways, registered structures))

The combined and annotated plates are for checking only; do not upload them.

## Prompt (copy everything from here to the end of the Evidence section)

A naturalistic daylight photograph-like view, as if taken in 1850 from this exact spot at eye height. No modern buildings, vehicles, wires or materials.

# ghatkopar-to-trombay-hill-1850 controlled visual-generation prompt

Reconstruct Bombay in 1850 from Ghatkopar toward Trombay, 1850, facing 173.8° true with a 60.0° horizontal field of view. Negative offsets are image-left; positive offsets are image-right. Follow the camera-space terrain, shoreline and water rays exactly.
Use Image 1: geometry control (land, water, tidal ground, landmasses, skyline) as the normative flat-colour geometry control, Image 2: natural surface (land cover; legend below) for natural cover, Image 3: dated construction (roads, causeways, registered structures) for registered construction, and the combined QA control (not uploaded) as the combined QA control. Preserve the projected shoreline, terrain silhouette, landmass separation and construction positions. Replace control colours with historical materials; do not copy them as the final palette.

## Composition hierarchy — geography before named structures

Build the image in this order: foreground relief; water/land intervals; distant skyline; vegetation and cultivation; settlement texture; finally the named structures at their calculated sizes. A historically important name is not permission to enlarge, center, isolate or clarify a distant structure. Preserve the full inventory, but reduce visible detail with distance.

### Representative water and land intervals

- **Left of frame** (offset -20°, bearing 153.8°): open water begins about 2.07 km away; farther land first returns about 3.69 km away.
- **Centre of frame** (offset -0°, bearing 173.8°): open water begins about 1.83 km away; farther land first returns about 2.40 km away.
- **Right of frame** (offset +20°, bearing 193.8°): open water begins about 2.16 km away; farther land first returns about 2.46 km away.

### Distant terrain anchors


### Foundational substrate at the observer

- intersects observer in `evidence_foundational-geology-soils_03` (0 m): lithologic=ALLUVIUM, age=QUATERNARY, supergroup=nan, group_name=nan, formation=nan, stratigraphy_new=QUATERNARY-ALLUVIUM. Use only as material and ground-character context; do not alter dated geography.
- Gharapuri (Elephanta): offset -10.03°, distance 13.59 km, mapped ground elevation 149.3 m. Treat as terrain only; never enlarge it into picturesque relief.
- Neat's Tongue (Trombay summit): offset -9.39°, distance 6.23 km, mapped ground elevation 299.5 m. Treat as terrain only; never enlarge it into picturesque relief.
- Cannon hill: offset -5.95°, distance 13.96 km, mapped ground elevation 120.2 m. Treat as terrain only; never enlarge it into picturesque relief.

### Dated routes and linear works

- **Fort–Byculla–Parel road**: spans offsets +28.74° to +29.97°, at roughly 17.11–17.96 km. Dated linear landscape feature. Constraint: Do not modernize or widen.

### Observer precinct

- No registered dated landmark lies within 250 m of the observer.

## Closed landmark inventory with mandatory visual-scale budgets

Render every terrain-visible or marginal landmark below exactly once. A near-subvisual landmark must remain as a tiny trace, not disappear and not become legible. An occluded landmark remains recorded here but hidden by its blocker; never move it into view.

- No named landmark is inside this frame. Do not render landmark-like architecture.

## Settlement and activity-zone rule

Settlement zones may contain only low, irregular vernacular houses, sheds, kitchens, yards, fences and occupational structures. They must not resemble an additional church, chapel, mosque, shrine, fort, tower, bastion, gatehouse or civic monument.
- Borla: offset -3.78°, distance 4.03 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Wadavli: offset +6.64°, distance 4.32 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Maravli: offset +17.60°, distance 4.93 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented

## Automatic rejection conditions

- No buildings, routes, railways, bridges, causeways, seawalls, reclamation or landfill unless the dated 1850 snapshot explicitly includes them.
- No structure or architectural phase whose supplied validity interval begins after the snapshot year.
- No church, chapel, mosque, shrine, fort, tower, bastion, monumental gate or other landmark-like structure unless it appears as target_type=landmark in camera_space_targets_left_to_right.
- Do not duplicate a named landmark: each target may have at most one architectural depiction at its calculated screen position.
- Generic settlement compounds must remain low vernacular domestic or working buildings and must not acquire religious, military or monumental silhouettes.
- No uniformly scattered carpet of identical houses.
- No opaque wall of vegetation that erases the calculated geography.
- No landmark larger than its apparent-angle range permits.
- No readable doorway, window, façade or tower detail on a landmark classified as tiny_accent or near_subvisual_trace.
- Do not pull Mandala into the frame; calculated offset is -33.6°.
- Reject an image that omits a terrain-visible or marginal registered landmark; at very small scale retain it only as the prescribed tonal trace or accent.
- Reject an image that gives a tiny_accent or near_subvisual_trace a readable doorway, window, façade, bell-cote, minaret, bastion or individual roof tiles.
- Reject an image in which the far shore reads as a nearby riverbank when the compiled water interval is measured in kilometres.
- Reject any image containing more landmark-like structures than the closed inventory above.
- Reject any image that changes the locked left-to-right target order.

Use historical aquatint language only as surface style; it must not alter geography or add picturesque architecture.

This image-model output is an unlocked texture source, not the final reconstruction. Run it through `scripts/44_geometry_locked_compositor.py` with this manifest before geographic review or publication.

## Evidence for what is drawn

Documented and strongly inferred features follow their sources. Plausible features are class-level reconstructions: keep them generic and low in detail, and do not add distinctive buildings to them.

| Feature | Evidence | Confidence | Basis |
|---|---|---|---|
| Borla | plausible | low | plausible: class-level village form copied from the reviewed c.1850 Bandra and Mahim envelopes |
| Wadavli | plausible | low | plausible: class-level village form copied from the reviewed c.1850 Bandra and Mahim envelopes |
| Maravli | plausible | low | plausible: class-level village form copied from the reviewed c.1850 Bandra and Mahim envelopes |
| Fort–Byculla–Parel road | documented | medium | dated-map-transport-links |

## Land-cover colours in Image 2

| Colour | Cover | Meaning |
|---|---|---|
| #2f5d3a | hill_woodland | woodland on hills and slopes |
| #1f4f45 | mangrove | mangrove on tidal ground |
| #3d6b2f | moist_deciduous_forest | moist deciduous forest |
| #7aa04f | orchard_or_village_garden | orchards and village gardens round settlements |
| #c3d36b | rice_field | bunded rice fields (green in the monsoon, stubble in the dry season) |
| #8fae8a | salt_marsh | salt marsh on the upper tidal ground |

## What the evidence does not cover (not for ChatGPT; for the owner)

Research audit status: **research_required** for period p4_1850_1899. research_required means the model has no adequate evidence for that area at this visual scale; it does not mean the place or feature did not exist.

- foreground, Vidya Vihar East: settlements (none), land_use (none), transport (none), landmarks (none)
- middle, Vidya Vihar East: settlements (none), land_use (none), landmarks (none), coast_water (none)
- middle, Chembur: land_use (none), landmarks (none), coast_water (none)
- middle, Chheda Nagar: settlements (none), land_use (none), landmarks (none), coast_water (none)
- far, Anushakti Nagar: settlements (none), landmarks (none)
- far, Deonar: landmarks (none)
- far, Fertilizer Colony: landmarks (none)
- far, Govandi West: landmarks (none)
- far, Chembur: landmarks (none)
