# mount-mary-mahim-1850 controlled visual-generation prompt

Reconstruct Bombay in 1850 from Mount Mary toward Mahim, 1850 (baseline against the reference reconstruction), facing 102.0° true with a 62.0° horizontal field of view. Negative offsets are image-left; positive offsets are image-right. Follow the camera-space terrain, shoreline and water rays exactly.
Use `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_geometry_control.png` as the normative flat-colour geometry control, `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_natural_surface_control.png` for natural cover, `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_dated_construction_control.png` for registered construction, and `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_combined_control.png` as the combined QA control. Preserve the projected shoreline, terrain silhouette, landmass separation and construction positions. Replace control colours with historical materials; do not copy them as the final palette.

## Composition hierarchy — geography before named structures

Build the image in this order: foreground relief; water/land intervals; distant skyline; vegetation and cultivation; settlement texture; finally the named structures at their calculated sizes. A historically important name is not permission to enlarge, center, isolate or clarify a distant structure. Preserve the full inventory, but reduce visible detail with distance.

### Representative water and land intervals

- **Left of frame** (offset -21°, bearing 81.3°): open water begins about 0.66 km away; farther land first returns about 5.37 km away.
- **Centre of frame** (offset -0°, bearing 102.0°): open water begins about 0.36 km away; farther land first returns about 2.01 km away.
- **Right of frame** (offset +21°, bearing 122.7°): open water begins about 0.51 km away; farther land first returns about 1.89 km away.

### Distant terrain anchors


### Foundational substrate at the observer

- intersects observer in `evidence_foundational-geology-soils_03` (0 m): lithologic=BASALT, age=LATE CRETACEOUS - PALAEOCENE, supergroup=DECCAN TRAP, group_name=SAHYADRI, formation=BORIVALI, stratigraphy_new=LATE-CRETACEOUS-PALAEOCENE-BASALT. Use only as material and ground-character context; do not alter dated geography.
- Sion Hill (Sion Fort): offset -11.54°, distance 4.76 km, mapped ground elevation 23.5 m. Treat as terrain only; never enlarge it into picturesque relief.
- Neat's Tongue (Trombay summit): offset -1.35°, distance 10.11 km, mapped ground elevation 299.5 m. Treat as terrain only; never enlarge it into picturesque relief.
- Antop Hill: offset +20.76°, distance 5.35 km, mapped ground elevation 10.3 m. Treat as terrain only; never enlarge it into picturesque relief.
- Gharapuri (Elephanta): offset +24.49°, distance 14.99 km, mapped ground elevation 149.3 m. Treat as terrain only; never enlarge it into picturesque relief.
- Cannon hill: offset +28.34°, distance 14.68 km, mapped ground elevation 120.2 m. Treat as terrain only; never enlarge it into picturesque relief.

### Dated routes and linear works

- **New road from the causeway to Mount Mary**: spans offsets -30.81° to -30.19°, at roughly 1.83–1.88 km. narrow pale earth road or active works threading through fields and palm gardens Constraint: no paved modern road; no street lamps; no railway
- **Lady Jamsetji Mahim Causeway**: spans offsets -30.19° to +6.32°, at roughly 1.70–1.88 km. low narrow earth-and-stone embankment with a simple road surface; carts and pedestrians may be tiny accents Constraint: no railway; no modern bridge deck; no concrete parapets; do not broaden into reclaimed urban land
- **Sion Causeway (Duncan's Causeway)**: spans offsets -21.89° to -11.67°, at roughly 4.40–4.95 km. Dated linear landscape feature. Constraint: Do not modernize or widen.
- **Mahim–Dharavi–Sion road**: spans offsets -9.48° to +19.73°, at roughly 1.85–4.31 km. Dated linear landscape feature. Constraint: Do not modernize or widen.
- **Parel–Naigaon–Matunga–Sion road**: spans offsets -7.41° to +30.89°, at roughly 4.28–4.52 km. Dated linear landscape feature. Constraint: Do not modernize or widen.

### Observer precinct

- **Mount Mary church (1761 building)**: 38 m from the camera, offset +62.9°, outside image-right. small white lime-plastered church with restrained Portuguese-derived gable and pitched red clay-tile roof Constraint: no twin Gothic towers; no 1904 basilica; no glass portico from the later nineteenth century

## Closed landmark inventory with mandatory visual-scale budgets

Render every terrain-visible or marginal landmark below exactly once. A near-subvisual landmark must remain as a tiny trace, not disappear and not become legible. An occluded landmark remains recorded here but hidden by its blocker; never move it into view.

- **Sion Fort** — **near_subvisual_trace**: offset -11.54°, screen x 33.0%, distance 4.76 km. Topology: target belongs to the observer's dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 9.4 × 0.9 px; never exceed 11.8 × 1.2 px. may render within the calculated apparent-scale envelope Do not omit it: represent it only as a one-pixel-scale tonal or roofline trace at the locked position; no readable architectural detail. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.
- **St Michael's Church, Mahim** — **tiny_accent**: offset +1.46°, screen x 52.1%, distance 1.98 km. Topology: target belongs to the observer's dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 14.5 × 4.5 px; never exceed 18.2 × 5.7 px. may render within calculated scale, but filtered or partly interrupted by porous vegetation Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.
- **Mahim Fort** — **tiny_accent**: offset +6.32°, screen x 59.2%, distance 1.73 km. Topology: target belongs to the observer's dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 44.1 × 2.9 px; never exceed 55.1 × 3.6 px. may render within calculated scale, but filtered or partly interrupted by porous vegetation Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.
- **Makhdoom Ali Mahimi mosque and shrine** — **tiny_accent**: offset +11.23°, screen x 66.5%, distance 1.87 km. Topology: target belongs to the observer's dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 14.4 × 4.3 px; never exceed 18.0 × 5.4 px. may render only a partial or marginal target within the calculated scale envelope Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.

## Settlement and activity-zone rule

Settlement zones may contain only low, irregular vernacular houses, sheds, kitchens, yards, fences and occupational structures. They must not resemble an additional church, chapel, mosque, shrine, fort, tower, bastion, gatehouse or civic monument.
- East and central Bandra villages: offset -29.47°, distance 1.22 km; compound range 650–1200; many small irregular thatched and red-tiled roofs concentrated into village clusters; noticeably denser than 1640 but separated by palms, gardens and cultivated fields
- Borla: offset -13.10°, distance 8.96 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Wadavli: offset -10.73°, distance 8.23 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Mandala: offset -9.68°, distance 12.13 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Maravli: offset -6.57°, distance 7.32 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Sion Koliwada: offset -3.22°, distance 4.44 km; compound count not evidence-constrained; a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented
- Mahim settlement: offset +8.74°, distance 2.06 km; compound range 900–1600; dense fine-grained low roof texture among coconut palms, with a few larger plastered and tiled compounds; across the water it reads as compact settlement rather than isolated monuments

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
- Do not pull Ghatkopar into the frame; calculated offset is -38.6°.
- Do not pull Kirol (Ghatkopar) into the frame; calculated offset is -38.1°.
- Do not show nearby origin feature Mount Mary church (1761 building); it is outside image-right at offset +62.9°.
- Reject an image that omits a terrain-visible or marginal registered landmark; at very small scale retain it only as the prescribed tonal trace or accent.
- Reject an image that gives a tiny_accent or near_subvisual_trace a readable doorway, window, façade, bell-cote, minaret, bastion or individual roof tiles.
- Reject an image in which the far shore reads as a nearby riverbank when the compiled water interval is measured in kilometres.
- Reject any image containing more landmark-like structures than the closed inventory above.
- Reject any image that changes the locked left-to-right target order.

Use historical aquatint language only as surface style; it must not alter geography or add picturesque architecture.

This image-model output is an unlocked texture source, not the final reconstruction. Run it through `scripts/44_geometry_locked_compositor.py` with this manifest before geographic review or publication.
