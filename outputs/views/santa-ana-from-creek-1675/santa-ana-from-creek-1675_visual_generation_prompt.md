# santa-ana-from-creek-1675 controlled visual-generation prompt

Reconstruct Bombay in 1675 from Santa Ana (Jesuit college and church) from a boat on the creek, toward St Andrew's, 1675, facing 308.0° true with a 66.0° horizontal field of view. Negative offsets are image-left; positive offsets are image-right. Follow the camera-space terrain, shoreline and water rays exactly.
Use `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_geometry_control.png` as the normative flat-colour geometry control, `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_natural_surface_control.png` for natural cover, `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_dated_construction_control.png` for registered construction, and `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_combined_control.png` as the combined QA control. Preserve the projected shoreline, terrain silhouette, landmass separation and construction positions. Replace control colours with historical materials; do not copy them as the final palette.

## Composition hierarchy — geography before named structures

Build the image in this order: foreground relief; water/land intervals; distant skyline; vegetation and cultivation; settlement texture; finally the named structures at their calculated sizes. A historically important name is not permission to enlarge, center, isolate or clarify a distant structure. Preserve the full inventory, but reduce visible detail with distance.

### Representative water and land intervals

- **Left of frame** (offset -22°, bearing 286.0°): open water begins about 0.00 km away; farther land first returns about 0.75 km away.
- **Centre of frame** (offset -0°, bearing 308.0°): open water begins about 0.00 km away; farther land first returns about 0.12 km away.
- **Right of frame** (offset +22°, bearing 330.0°): open water begins about 0.00 km away; farther land first returns about 0.12 km away.

### Distant terrain anchors


### Foundational substrate at the observer

- intersects observer in `evidence_foundational-geology-soils_03` (0 m): lithologic=ALLUVIUM, age=QUATERNARY, supergroup=nan, group_name=nan, formation=nan, stratigraphy_new=QUATERNARY-ALLUVIUM. Use only as material and ground-character context; do not alter dated geography.
- Pali Hill: offset +8.94°, distance 2.07 km, mapped ground elevation 27.7 m. Treat as terrain only; never enlarge it into picturesque relief.

### Dated routes and linear works

- **Mount Mary–St Andrew path**: spans offsets -32.65° to -23.75°, at roughly 1.71–1.76 km. a narrow beaten earth path about 1.5 m wide along field bunds and between palm gardens and village compounds Constraint: no paving, no roadside walls, no carts; a footpath, not a road; not wider than about 2 m
- **Pali–Ranwar–St Andrew field path**: spans offsets -26.41° to +14.18°, at roughly 1.37–1.72 km. a narrow beaten earth path about 1.5 m wide along field bunds and between palm gardens and village compounds Constraint: no paving, no roadside walls, no carts; a footpath, not a road; not wider than about 2 m
- **St Andrew–Santa Ana route**: spans offsets -25.33° to +6.99°, at roughly 0.15–1.71 km. a narrow beaten earth path about 1.5 m wide along field bunds and between palm gardens and village compounds Constraint: no paving, no roadside walls, no carts; a footpath, not a road; not wider than about 2 m
- **St Andrew–Chimbai–Chuim shore path**: spans offsets -23.75° to +19.94°, at roughly 1.71–3.00 km. a narrow sandy footpath just above the shore linking fishing hamlets, past boats drawn up and nets drying Constraint: no paving, no sea wall, no promenade; a footpath, not a road
- **Santa Ana–Pali agricultural route**: spans offsets +6.99° to +14.18°, at roughly 0.15–1.72 km. a narrow beaten earth path about 1.5 m wide along field bunds and between palm gardens and village compounds Constraint: no paving, no roadside walls, no carts; a footpath, not a road; not wider than about 2 m

### Observer precinct

- **Santa Ana Jesuit college, church and harbour front**: 150 m from the camera, offset +7.2°, inside frame. a large walled Portuguese-Jesuit compound at the creek landing: a lime-plastered church with a long nave under a steep clay-tile roof, beside it a big two-storey college block with a pitched tiled roof, the whole enclosed by battlemented walls with small corner turrets; in front a walled forecourt with a large stone cross before the gate and guns on the defended front facing the water; stepped masonry terraces and a broad stair down to the landing, with a cross at the water; coconut palms on the slope behind. Possibly (seen only in 1718): two tall square towers behind the church and an ornate scroll-gabled baroque front with a round window and arched door Constraint: not a European university copied literally; not the Land's End fort; no Gothic architecture; no domes; no modern buildings; towers, if shown, no taller than about twice the church ridge; keep the 1718-only towers and baroque front restrained

## Closed landmark inventory with mandatory visual-scale budgets

Render every terrain-visible or marginal landmark below exactly once. A near-subvisual landmark must remain as a tiny trace, not disappear and not become legible. An occluded landmark remains recorded here but hidden by its blocker; never move it into view.

- **St Andrew's Church, Bandra** — **simplified_silhouette**: offset -23.75°, screen x 16.1%, distance 1.71 km. Topology: target belongs to a distinct dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 15.5 × 5.3 px; never exceed 19.4 × 6.7 px. may render only a partial or marginal target within the calculated scale envelope Render only the simplified period silhouette and dominant light/dark mass; suppress small façade and roof details. Period form: Simple shore church whose west door opens toward the sea, surrounded by Koli houses, palms, boats and nets. Constraint: Not inland; no modern facade, Gothic tower or nineteenth-century architectural mass.
- **Santa Ana Jesuit college, church and harbour front** — **recognizable_form**: offset +7.16°, screen x 59.7%, distance 0.15 km. Topology: target belongs to a distinct dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 498.3 × 71.8 px; never exceed 622.9 × 89.8 px. may render within the calculated apparent-scale envelope The period form may be recognizable, but it must remain within the calculated apparent dimensions and may not be enlarged for legibility. Period form: a large walled Portuguese-Jesuit compound at the creek landing: a lime-plastered church with a long nave under a steep clay-tile roof, beside it a big two-storey college block with a pitched tiled roof, the whole enclosed by battlemented walls with small corner turrets; in front a walled forecourt with a large stone cross before the gate and guns on the defended front facing the water; stepped masonry terraces and a broad stair down to the landing, with a cross at the water; coconut palms on the slope behind. Possibly (seen only in 1718): two tall square towers behind the church and an ornate scroll-gabled baroque front with a round window and arched door Constraint: not a European university copied literally; not the Land's End fort; no Gothic architecture; no domes; no modern buildings; towers, if shown, no taller than about twice the church ridge; keep the 1718-only towers and baroque front restrained

## Settlement and activity-zone rule

Settlement zones may contain only low, irregular vernacular houses, sheds, kitchens, yards, fences and occupational structures. They must not resemble an additional church, chapel, mosque, shrine, fort, tower, bastion, gatehouse or civic monument.
- Ranwar (uncertain 1640 identification): offset -26.59°, distance 1.38 km; compound count not evidence-constrained; If rendered, use a small irregular agricultural cluster under trees; retain open fields between compounds.
- St Andrew–Chimbai: offset -16.65°, distance 1.66 km; compound range 65–95; Irregular compounds under trees; generate separate kitchens, sheds, yards and fences. Do not scatter identical houses uniformly.
- Santa Ana / Bandra landing: offset +8.86°, distance 0.39 km; compound range 90–140; Irregular compounds under trees; generate separate kitchens, sheds, yards and fences. Do not scatter identical houses uniformly.
- Pali: offset +14.18°, distance 1.72 km; compound count not evidence-constrained; If rendered, use a small irregular agricultural cluster under trees; retain open fields between compounds.
- Chuim: offset +20.27°, distance 2.99 km; compound range 35–60; Irregular compounds under trees; generate separate kitchens, sheds, yards and fences. Do not scatter identical houses uniformly.
- Danda: offset +20.83°, distance 3.20 km; compound count not evidence-constrained; a Koli fishing hamlet: a tight cluster of low huts close to the shore, boats drawn up on the beach, nets and fish-drying racks, palms behind

## Automatic rejection conditions

- No buildings, routes, railways, bridges, causeways, seawalls, reclamation or landfill unless the dated 1675 snapshot explicitly includes them.
- No structure or architectural phase whose supplied validity interval begins after the snapshot year.
- No church, chapel, mosque, shrine, fort, tower, bastion, monumental gate or other landmark-like structure unless it appears as target_type=landmark in camera_space_targets_left_to_right.
- Do not duplicate a named landmark: each target may have at most one architectural depiction at its calculated screen position.
- Generic settlement compounds must remain low vernacular domestic or working buildings and must not acquire religious, military or monumental silhouettes.
- No uniformly scattered carpet of identical houses.
- No opaque wall of vegetation that erases the calculated geography.
- No landmark larger than its apparent-angle range permits.
- No readable doorway, window, façade or tower detail on a landmark classified as tiny_accent or near_subvisual_trace.
- Do not pull Manori into the frame; calculated offset is +33.0°.
- Do not pull Charkop into the frame; calculated offset is +44.4°.
- Reject an image that omits a terrain-visible or marginal registered landmark; at very small scale retain it only as the prescribed tonal trace or accent.
- Reject an image that gives a tiny_accent or near_subvisual_trace a readable doorway, window, façade, bell-cote, minaret, bastion or individual roof tiles.
- Reject an image in which the far shore reads as a nearby riverbank when the compiled water interval is measured in kilometres.
- Reject any image containing more landmark-like structures than the closed inventory above.
- Reject any image that changes the locked left-to-right target order.

Use historical aquatint language only as surface style; it must not alter geography or add picturesque architecture.

This image-model output is an unlocked texture source, not the final reconstruction. Run it through `scripts/44_geometry_locked_compositor.py` with this manifest before geographic review or publication.
