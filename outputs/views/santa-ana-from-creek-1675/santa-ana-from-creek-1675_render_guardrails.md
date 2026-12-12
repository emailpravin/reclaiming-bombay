# santa-ana-from-creek-1675 camera-space render guardrails

**View:** Santa Ana (Jesuit college and church) from a boat on the creek, toward St Andrew's, 1675

- Camera faces **northwest**, true bearing **308.0°**.
- Frame runs from **275.0° on image-left** to **341.0° on image-right**.
- Field of view: **66.0°**; observer elevation: **1.65 m**.
- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.
- Normative unlabelled geography control: `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_geometry_control.png`.
- Annotated QA control: `outputs/views/santa-ana-from-creek-1675/santa-ana-from-creek-1675_geometry_control_annotated.png`.
- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.

## Targets, locked left to right

| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |
|---|---:|---:|---|---|---|---|
| Ranwar (uncertain 1640 identification) | -26.59° | 1.38 km | uncertain_or_marginal | 1.23 km; 8.5 m; dry land, orchard or village garden cover, 81 m from the reconstructed dry-land boundary, ground elevation 8.5 m, local along-ray relief 1.1 m, inside research area Juhu-Khar-Bandra-Pali | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |
| St Andrew's Church, Bandra | -23.75° | 1.71 km | uncertain_or_marginal | 0.93 km; 6.9 m; dry land, rice field cover, 21 m from the reconstructed dry-land boundary, ground elevation 6.9 m, local along-ray relief 0.5 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| St Andrew–Chimbai | -16.65° | 1.66 km | uncertain_or_marginal | 0.15 km; 4.5 m; permanent water, outside historical landcover model cover, 19 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 6.5 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render only a partial or marginal target within the calculated scale envelope |
| Santa Ana Jesuit college, church and harbour front | +7.16° | 0.15 km | robustly_visible | 0.15 km; 4.5 m; dry land, outside historical landcover model cover, 43 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 6.5 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render within the calculated apparent-scale envelope |
| Santa Ana / Bandra landing | +8.86° | 0.39 km | uncertain_or_marginal | 0.15 km; 4.5 m; dry land, outside historical landcover model cover, 38 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 6.5 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render only a partial or marginal target within the calculated scale envelope |
| Pali | +14.18° | 1.72 km | uncertain_or_marginal | 0.15 km; 4.5 m; dry land, outside historical landcover model cover, 25 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 0.0 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render only a partial or marginal target within the calculated scale envelope |
| Chuim | +20.27° | 2.99 km | uncertain_or_marginal | 0.15 km; 4.5 m; dry land, outside historical landcover model cover, 9 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 6.5 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render only a partial or marginal target within the calculated scale envelope |
| Danda | +20.83° | 3.20 km | uncertain_or_marginal | 0.15 km; 4.5 m; river or creek, outside historical landcover model cover, 7 m from the reconstructed dry-land boundary, ground elevation 4.5 m, local along-ray relief 6.5 m, inside research area Juhu-Khar-Bandra-Pali | not_assessed_no_intervening_blocker (porosity unavailable) | may render only a partial or marginal target within the calculated scale envelope |

## Landmark visual-scale budget

Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.

| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |
|---|---|---:|---:|
| St Andrew's Church, Bandra | simplified_silhouette | 15.5 × 5.3 px | 19.4 × 6.7 px |
| Santa Ana Jesuit college, church and harbour front | recognizable_form | 498.3 × 71.8 px | 622.9 × 89.8 px |

## Supplied terrain-reference points

| Source label | Offset | Distance | Rendering rule |
|---|---:|---:|---|
| Pali Hill | +8.94° | 2.07 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |

## Origin context

- Santa Ana Jesuit college, church and harbour front: 150 m away, offset +7.2°, inside frame.

## Representative land/water rays

- **Left** (-22°, bearing 286.0°): open water begins at about 0.00 km.
- **Centre** (-0°, bearing 308.0°): open water begins at about 0.00 km.
- **Right** (+22°, bearing 330.0°): open water begins at about 0.00 km.

## Reject the image if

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
- Any target is on the wrong side of another target relative to the table above.
- The principal water/land pattern contradicts the camera-space plate.
- A terrain-occluded landmark is shown as fully visible.
- A distant building is enlarged merely to make it legible.

## Reference rule

Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.
