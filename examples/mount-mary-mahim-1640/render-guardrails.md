# mount-mary-summit-ese-calibrated62 camera-space render guardrails

**View:** Mount Mary summit looking east-southeast — photographically calibrated panorama

- Camera faces **east-southeast**, true bearing **102.0°**.
- Frame runs from **71.0° on image-left** to **133.0° on image-right**.
- Field of view: **62.0°**; observer elevation: **33.71 m**.
- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.
- Normative unlabelled geography control: `outputs/scenes/1640/mount-mary-summit-ese-calibrated62/mount-mary-summit-ese-calibrated62_geometry_control.png`.
- Annotated QA control: `outputs/scenes/1640/mount-mary-summit-ese-calibrated62/mount-mary-summit-ese-calibrated62_geometry_control_annotated.png`.
- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.

## Targets, locked left to right

| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |
|---|---:|---:|---|---|---|---|
| Santa Ana fortified Jesuit residence | -30.19° | 1.88 km | robustly_visible | 1.77 km; 1.5 m; intertidal, salt marsh cover, 58 m from the reconstructed dry-land boundary, ground elevation 1.5 m, local along-ray relief 2.5 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render within the calculated apparent-scale envelope |
| St Michael's Church, Mahim | +1.45° | 1.98 km | robustly_visible | 1.92 km; 1.5 m; intertidal, salt marsh cover, 13 m from the reconstructed dry-land boundary, ground elevation 1.5 m, local along-ray relief 7.2 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render within the calculated apparent-scale envelope |
| Mahim earlier fortified site | +6.32° | 1.73 km | uncertain_or_marginal | 1.68 km; 0.0 m; intertidal, rocky foreshore cover, 59 m from the reconstructed dry-land boundary, ground elevation 0.0 m, local along-ray relief 1.0 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Makhdoom Ali Mahimi mosque and shrine | +11.22° | 1.87 km | robustly_visible | 1.83 km; 9.8 m; dry land, coconut palmyra grove cover, 68 m from the reconstructed dry-land boundary, ground elevation 9.8 m, local along-ray relief 1.1 m, inside research area Juhu-Khar-Bandra-Pali | likely_porous_screening (broken) | may render within calculated scale, but filtered or partly interrupted by porous vegetation |

## Landmark visual-scale budget

Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.

| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |
|---|---|---:|---:|
| Santa Ana fortified Jesuit residence | simplified_silhouette | 40.7 × 5.8 px | 50.9 × 7.2 px |
| St Michael's Church, Mahim | tiny_accent | 12.7 × 4.1 px | 15.9 × 5.1 px |
| Mahim earlier fortified site | tiny_accent | 20.8 × 1.6 px | 25.9 × 1.9 px |
| Makhdoom Ali Mahimi mosque and shrine | tiny_accent | 10.6 × 3.4 px | 13.2 × 4.2 px |

## Supplied terrain-reference points

| Source label | Offset | Distance | Rendering rule |
|---|---:|---:|---|
| Sion Hill (Sion Fort) | -11.54° | 4.76 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Neat's Tongue (Trombay summit) | -1.35° | 10.11 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Antop Hill | +20.76° | 5.35 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Gharapuri (Elephanta) | +24.49° | 14.99 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Cannon hill | +28.34° | 14.68 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |

## Representative land/water rays

- **Left** (-21°, bearing 81.3°): open water begins at about 0.48 km.
- **Centre** (-0°, bearing 102.0°): open water begins at about 0.36 km.
- **Right** (+21°, bearing 122.7°): open water begins at about 0.51 km.

## Reject the image if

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
- Any target is on the wrong side of another target relative to the table above.
- The principal water/land pattern contradicts the camera-space plate.
- A terrain-occluded landmark is shown as fully visible.
- A distant building is enlarged merely to make it legible.

## Reference rule

Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.
