# malabar-hill-brow-across-back-bay-1640 camera-space render guardrails

**View:** Malabar Hill, east brow near Hanging Gardens, across Back Bay toward Chowpatty and the Fort, 1640

- Camera faces **east-southeast**, true bearing **116.8°**.
- Frame runs from **86.8° on image-left** to **146.8° on image-right**.
- Field of view: **60.0°**; observer elevation: **48.29 m**.
- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.
- Normative unlabelled geography control: `outputs/views/malabar-hill-brow-across-back-bay-1640/malabar-hill-brow-across-back-bay-1640_geometry_control.png`.
- Annotated QA control: `outputs/views/malabar-hill-brow-across-back-bay-1640/malabar-hill-brow-across-back-bay-1640_geometry_control_annotated.png`.
- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.

## Targets, locked left to right

| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |
|---|---:|---:|---|---|---|---|
| Stone elephant of Elephanta | -27.79° | 13.56 km | robustly_hidden | 13.53 km; 65.0 m; dry land, hill woodland cover, 164 m from the reconstructed dry-land boundary, ground elevation 65.0 m, local along-ray relief 23.5 m, inside research area Harbour islands | likely_porous_screening (broken) | must not render the full target; at most show an independently justified fragment above the calculated blocker |
| Girgaon | -18.14° | 1.28 km | robustly_visible | 1.23 km; 7.5 m; dry land, coconut palmyra grove cover, 64 m from the reconstructed dry-land boundary, ground elevation 7.5 m, local along-ray relief 2.8 m, inside research area Bombay Island-Back Bay-Colaba | likely_porous_screening (broken) | may render within calculated scale, but filtered or partly interrupted by porous vegetation |
| Cavel | -11.20° | 2.30 km | uncertain_or_marginal | 2.25 km; 12.2 m; dry land, orchard or village garden cover, 458 m from the reconstructed dry-land boundary, ground elevation 12.2 m, local along-ray relief 0.9 m, inside research area Bombay Island-Back Bay-Colaba | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |
| Church of Our Lady of Hope | +3.31° | 3.60 km | uncertain_or_marginal | 3.57 km; 10.2 m; dry land, rice field cover, 354 m from the reconstructed dry-land boundary, ground elevation 10.2 m, local along-ray relief 1.4 m, inside research area Bombay Island-Back Bay-Colaba | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Gun platform of the Bombaim manor | +9.87° | 4.40 km | uncertain_or_marginal | 3.63 km; 17.8 m; dry land, rice field cover, 471 m from the reconstructed dry-land boundary, ground elevation 17.8 m, local along-ray relief 2.2 m, inside research area Bombay Island-Back Bay-Colaba | likely_porous_screening (open) | may render only a partial or marginal target within the calculated scale envelope |
| Bombay town | +10.82° | 3.93 km | uncertain_or_marginal | 3.63 km; 18.5 m; dry land, rice field cover, 507 m from the reconstructed dry-land boundary, ground elevation 18.5 m, local along-ray relief 2.0 m, inside research area Bombay Island-Back Bay-Colaba | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Portuguese manor and little fort at Bombaim | +11.75° | 4.29 km | uncertain_or_marginal | 3.93 km; 17.8 m; dry land, rice field cover, 373 m from the reconstructed dry-land boundary, ground elevation 17.8 m, local along-ray relief 3.5 m, inside research area Bombay Island-Back Bay-Colaba | likely_porous_screening (open) | may render only a partial or marginal target within the calculated scale envelope |

## Landmark visual-scale budget

Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.

| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |
|---|---|---:|---:|
| Stone elephant of Elephanta | occluded_recorded | 0.3 × 0.1 px | 1.0 × 1.0 px |
| Church of Our Lady of Hope | tiny_accent | 7.3 × 2.6 px | 9.1 × 3.2 px |
| Gun platform of the Bombaim manor | near_subvisual_trace | 1.7 × 0.5 px | 2.1 × 1.0 px |
| Portuguese manor and little fort at Bombaim | tiny_accent | 12.0 × 2.0 px | 15.0 × 2.5 px |

## Supplied terrain-reference points

| Source label | Offset | Distance | Rendering rule |
|---|---:|---:|---|
| Cannon hill | -29.22° | 12.95 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |

## Origin context

- No registered dated landmark lies within 250 m of the observer.

## Representative land/water rays

- **Left** (-20°, bearing 96.8°): open water begins at about 3.99 km.
- **Centre** (-0°, bearing 116.8°): open water begins at about 0.36 km.
- **Right** (+20°, bearing 136.8°): open water begins at about 0.30 km.

## Reject the image if

- No buildings, routes, railways, bridges, causeways, seawalls, reclamation or landfill unless the dated 1640 snapshot explicitly includes them.
- No structure or architectural phase whose supplied validity interval begins after the snapshot year.
- No church, chapel, mosque, shrine, fort, tower, bastion, monumental gate or other landmark-like structure unless it appears as target_type=landmark in camera_space_targets_left_to_right.
- Do not duplicate a named landmark: each target may have at most one architectural depiction at its calculated screen position.
- Generic settlement compounds must remain low vernacular domestic or working buildings and must not acquire religious, military or monumental silhouettes.
- No uniformly scattered carpet of identical houses.
- No opaque wall of vegetation that erases the calculated geography.
- No landmark larger than its apparent-angle range permits.
- No readable doorway, window, façade or tower detail on a landmark classified as tiny_accent or near_subvisual_trace.
- Do not pull Mazagaon into the frame; calculated offset is -38.9°.
- Do not pull Dongri (South Mumbai) into the frame; calculated offset is -38.6°.
- Do not pull Elephanta Caves (Great Cave) into the frame; calculated offset is -31.5°.
- Any target is on the wrong side of another target relative to the table above.
- The principal water/land pattern contradicts the camera-space plate.
- A terrain-occluded landmark is shown as fully visible.
- A distant building is enlarged merely to make it legible.

## Reference rule

Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.
