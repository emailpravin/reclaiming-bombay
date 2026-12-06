# mount-mary-summit-ese-calibrated62 controlled visual-generation prompt

Reconstruct Bombay in 1640 from Mount Mary summit looking east-southeast — photographically calibrated panorama, facing 102.0° true with a 62.0° horizontal field of view. Negative offsets are image-left; positive offsets are image-right. Follow the camera-space terrain, shoreline and water rays exactly.
Use `outputs/scenes/1640/mount-mary-summit-ese-calibrated62/mount-mary-summit-ese-calibrated62_geometry_control.png` as the normative flat-colour geometry control. Preserve its projected shoreline, terrain silhouette and separation between differently coloured dry-land components. Replace its colours with historical materials and vegetation; do not copy them as the final palette.

## Composition hierarchy — geography before named structures

Build the image in this order: foreground relief; water/land intervals; distant skyline; vegetation and cultivation; settlement texture; finally the named structures at their calculated sizes. A historically important name is not permission to enlarge, center, isolate or clarify a distant structure. Preserve the full inventory, but reduce visible detail with distance.

### Representative water and land intervals

- **Left of frame** (offset -21°, bearing 81.3°): open water begins about 0.48 km away; farther land first returns about 5.37 km away.
- **Centre of frame** (offset -0°, bearing 102.0°): open water begins about 0.36 km away; farther land first returns about 2.01 km away.
- **Right of frame** (offset +21°, bearing 122.7°): open water begins about 0.51 km away; farther land first returns about 1.98 km away.

### Distant terrain anchors

- Sion Hill (Sion Fort): offset -11.54°, distance 4.76 km, mapped ground elevation 23.5 m. Treat as terrain only; never enlarge it into picturesque relief.
- Neat's Tongue (Trombay summit): offset -1.35°, distance 10.11 km, mapped ground elevation 299.5 m. Treat as terrain only; never enlarge it into picturesque relief.
- Antop Hill: offset +20.76°, distance 5.35 km, mapped ground elevation 10.3 m. Treat as terrain only; never enlarge it into picturesque relief.
- Gharapuri (Elephanta): offset +24.49°, distance 14.99 km, mapped ground elevation 149.3 m. Treat as terrain only; never enlarge it into picturesque relief.
- Cannon hill: offset +28.34°, distance 14.68 km, mapped ground elevation 120.2 m. Treat as terrain only; never enlarge it into picturesque relief.

## Closed landmark inventory with mandatory visual-scale budgets

Render every terrain-visible or marginal landmark below exactly once. A near-subvisual landmark must remain as a tiny trace, not disappear and not become legible. An occluded landmark remains recorded here but hidden by its blocker; never move it into view.

- **Santa Ana fortified Jesuit residence** — **simplified_silhouette**: offset -30.19°, screen x 1.6%, distance 1.88 km. Topology: target belongs to the observer's dry-land component (derived-landmass-001). At a 1080-pixel-wide frame expect about 40.7 × 5.8 px; never exceed 50.9 × 7.2 px. may render within the calculated apparent-scale envelope Render only the simplified period silhouette and dominant light/dark mass; suppress small façade and roof details. Period form: prominent but low Portuguese-Jesuit masonry and lime-plaster college/residence with pitched clay-tile roofs, a modest defended harbour frontage, several guns and an adjacent landing Constraint: not the Land's End fort; no mandatory four-bastion plan; no enormous gateway; no Gothic architecture; do not enlarge beyond perspective scale
- **St Michael's Church, Mahim** — **tiny_accent**: offset +1.45°, screen x 52.1%, distance 1.98 km. Topology: target belongs to a distinct dry-land component (derived-landmass-010). At a 1080-pixel-wide frame expect about 12.7 × 4.1 px; never exceed 15.9 × 5.1 px. may render within the calculated apparent-scale envelope Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.
- **Mahim earlier fortified site** — **tiny_accent**: offset +6.32°, screen x 59.2%, distance 1.73 km. Topology: target belongs to a distinct dry-land component (derived-landmass-010). At a 1080-pixel-wide frame expect about 20.8 × 1.6 px; never exceed 25.9 × 1.9 px. may render only a partial or marginal target within the calculated scale envelope Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.
- **Makhdoom Ali Mahimi mosque and shrine** — **tiny_accent**: offset +11.22°, screen x 66.5%, distance 1.87 km. Topology: target belongs to a distinct dry-land component (derived-landmass-010). At a 1080-pixel-wide frame expect about 10.6 × 3.4 px; never exceed 13.2 × 4.2 px. may render within calculated scale, but filtered or partly interrupted by porous vegetation Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles. Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support.

## Settlement and activity-zone rule

Settlement zones may contain only low, irregular vernacular houses, sheds, kitchens, yards, fences and occupational structures. They must not resemble an additional church, chapel, mosque, shrine, fort, tower, bastion, gatehouse or civic monument.

## Automatic rejection conditions

- No modern buildings, roads, railways, bridges, causeways, seawalls, reclamation or landfill.
- No structure or architectural phase whose supplied validity interval begins after the snapshot year.
- No church, chapel, mosque, shrine, fort, tower, bastion, monumental gate or other landmark-like structure unless it appears as target_type=landmark in camera_space_targets_left_to_right.
- Do not duplicate a named landmark: each target may have at most one architectural depiction at its calculated screen position.
- Generic settlement compounds must remain low vernacular domestic or working buildings and must not acquire religious, military or monumental silhouettes.
- No uniformly scattered carpet of identical houses.
- No opaque wall of vegetation that erases the calculated geography.
- No landmark larger than its apparent-angle range permits.
- No readable doorway, window, façade or tower detail on a landmark classified as tiny_accent or near_subvisual_trace.
- Do not pull port and ferry context into the frame; calculated offset is -37.3°.
- Reject an image that omits a terrain-visible or marginal registered landmark; at very small scale retain it only as the prescribed tonal trace or accent.
- Reject an image that gives a tiny_accent or near_subvisual_trace a readable doorway, window, façade, bell-cote, minaret, bastion or individual roof tiles.
- Reject an image in which the far shore reads as a nearby riverbank when the compiled water interval is measured in kilometres.
- Reject any image containing more landmark-like structures than the closed inventory above.
- Reject any image that changes the locked left-to-right target order.

Use historical aquatint language only as surface style; it must not alter geography or add picturesque architecture.

This image-model output is an unlocked texture source, not the final reconstruction. Run it through `scripts/44_geometry_locked_compositor.py` with this manifest before geographic review or publication.
