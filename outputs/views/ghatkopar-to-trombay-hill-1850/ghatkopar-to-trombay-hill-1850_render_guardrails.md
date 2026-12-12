# ghatkopar-to-trombay-hill-1850 camera-space render guardrails

**View:** Ghatkopar toward Trombay, 1850

- Camera faces **south**, true bearing **173.8°**.
- Frame runs from **143.8° on image-left** to **203.8° on image-right**.
- Field of view: **60.0°**; observer elevation: **14.15 m**.
- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.
- Normative unlabelled geography control: `outputs/views/ghatkopar-to-trombay-hill-1850/ghatkopar-to-trombay-hill-1850_geometry_control.png`.
- Annotated QA control: `outputs/views/ghatkopar-to-trombay-hill-1850/ghatkopar-to-trombay-hill-1850_geometry_control_annotated.png`.
- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.

## Targets, locked left to right

| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |
|---|---:|---:|---|---|---|---|
| Borla | -3.78° | 4.03 km | uncertain_or_marginal | 3.99 km; 19.2 m; dry land, rice field cover, 1092 m from the reconstructed dry-land boundary, ground elevation 19.2 m, local along-ray relief 2.7 m, inside research area Trombay-Chembur | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Wadavli | +6.64° | 4.32 km | uncertain_or_marginal | 4.29 km; 16.9 m; dry land, orchard or village garden cover, 890 m from the reconstructed dry-land boundary, ground elevation 16.9 m, local along-ray relief 0.8 m, inside research area Trombay-Chembur | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |
| Maravli | +17.60° | 4.93 km | uncertain_or_marginal | 3.18 km; 13.7 m; dry land, rice field cover, 673 m from the reconstructed dry-land boundary, ground elevation 13.7 m, local along-ray relief 1.1 m, inside research area Trombay-Chembur | likely_porous_screening (open) | may render only a partial or marginal target within the calculated scale envelope |

## Landmark visual-scale budget

Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.

| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |
|---|---|---:|---:|

## Supplied terrain-reference points

| Source label | Offset | Distance | Rendering rule |
|---|---:|---:|---|
| Gharapuri (Elephanta) | -10.03° | 13.59 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Neat's Tongue (Trombay summit) | -9.39° | 6.23 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Cannon hill | -5.95° | 13.96 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |

## Origin context

- No registered dated landmark lies within 250 m of the observer.

## Representative land/water rays

- **Left** (-20°, bearing 153.8°): open water begins at about 2.07 km.
- **Centre** (-0°, bearing 173.8°): open water begins at about 1.83 km.
- **Right** (+20°, bearing 193.8°): open water begins at about 2.16 km.

## Reject the image if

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
- Any target is on the wrong side of another target relative to the table above.
- The principal water/land pattern contradicts the camera-space plate.
- A terrain-occluded landmark is shown as fully visible.
- A distant building is enlarged merely to make it legible.

## Reference rule

Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.
