# mount-mary-mahim-1850 camera-space render guardrails

**View:** Mount Mary toward Mahim, 1850 (baseline against the reference reconstruction)

- Camera faces **east-southeast**, true bearing **102.0°**.
- Frame runs from **71.0° on image-left** to **133.0° on image-right**.
- Field of view: **62.0°**; observer elevation: **33.71 m**.
- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.
- Normative unlabelled geography control: `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_geometry_control.png`.
- Annotated QA control: `outputs/views/mount-mary-mahim-1850/mount-mary-mahim-1850_geometry_control_annotated.png`.
- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.

## Targets, locked left to right

| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |
|---|---:|---:|---|---|---|---|
| East and central Bandra villages | -29.47° | 1.22 km | uncertain_or_marginal | 1.17 km; 4.2 m; dry land, rice field cover, 80 m from the reconstructed dry-land boundary, ground elevation 4.2 m, local along-ray relief 0.7 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Borla | -13.10° | 8.96 km | uncertain_or_marginal | 8.91 km; 19.2 m; dry land, rice field cover, 1149 m from the reconstructed dry-land boundary, ground elevation 19.2 m, local along-ray relief 1.9 m, inside research area Trombay-Chembur | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Sion Fort | -11.54° | 4.76 km | robustly_visible | 4.71 km; 18.4 m; dry land, rice field cover, 166 m from the reconstructed dry-land boundary, ground elevation 18.4 m, local along-ray relief 10.4 m, inside research area Mahim-Dharavi-Mithi-Sion | below_target_sightline (open) | may render within the calculated apparent-scale envelope |
| Wadavli | -10.73° | 8.23 km | uncertain_or_marginal | 4.71 km; 25.0 m; dry land, rice field cover, 170 m from the reconstructed dry-land boundary, ground elevation 25.0 m, local along-ray relief 10.0 m, inside research area Mahim-Dharavi-Mithi-Sion | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Mandala | -9.68° | 12.13 km | uncertain_or_marginal | 9.45 km; 29.7 m; dry land, hill woodland cover, 1200 m from the reconstructed dry-land boundary, ground elevation 29.7 m, local along-ray relief 2.1 m, inside research area Trombay-Chembur | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |
| Maravli | -6.57° | 7.32 km | uncertain_or_marginal | 7.20 km; 1.5 m; intertidal, salt marsh cover, 44 m from the reconstructed dry-land boundary, ground elevation 1.5 m, local along-ray relief 2.5 m, inside research area Trombay-Chembur | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Sion Koliwada | -3.22° | 4.44 km | uncertain_or_marginal | 4.32 km; 10.7 m; dry land, orchard or village garden cover, 435 m from the reconstructed dry-land boundary, ground elevation 10.7 m, local along-ray relief 0.9 m, inside research area Mahim-Dharavi-Mithi-Sion | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |
| St Michael's Church, Mahim | +1.46° | 1.98 km | robustly_visible | 1.92 km; 4.6 m; dry land, orchard or village garden cover, 14 m from the reconstructed dry-land boundary, ground elevation 4.6 m, local along-ray relief 7.2 m, inside research area Juhu-Khar-Bandra-Pali | possible_porous_screening (broken) | may render within calculated scale, but filtered or partly interrupted by porous vegetation |
| Mahim Fort | +6.32° | 1.73 km | robustly_visible | 1.68 km; 0.0 m; dry land, orchard or village garden cover, 52 m from the reconstructed dry-land boundary, ground elevation 0.0 m, local along-ray relief 2.5 m, inside research area Juhu-Khar-Bandra-Pali | likely_porous_screening (broken) | may render within calculated scale, but filtered or partly interrupted by porous vegetation |
| Mahim settlement | +8.74° | 2.06 km | uncertain_or_marginal | 2.01 km; 9.3 m; dry land, rice field cover, 279 m from the reconstructed dry-land boundary, ground elevation 9.3 m, local along-ray relief 0.5 m, inside research area Juhu-Khar-Bandra-Pali | below_target_sightline (open) | may render only a partial or marginal target within the calculated scale envelope |
| Makhdoom Ali Mahimi mosque and shrine | +11.23° | 1.87 km | uncertain_or_marginal | 1.83 km; 9.8 m; dry land, coconut palmyra grove cover, 140 m from the reconstructed dry-land boundary, ground elevation 9.8 m, local along-ray relief 1.1 m, inside research area Juhu-Khar-Bandra-Pali | likely_porous_screening (broken) | may render only a partial or marginal target within the calculated scale envelope |

## Landmark visual-scale budget

Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.

| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |
|---|---|---:|---:|
| Sion Fort | near_subvisual_trace | 9.4 × 0.9 px | 11.8 × 1.2 px |
| St Michael's Church, Mahim | tiny_accent | 14.5 × 4.5 px | 18.2 × 5.7 px |
| Mahim Fort | tiny_accent | 44.1 × 2.9 px | 55.1 × 3.6 px |
| Makhdoom Ali Mahimi mosque and shrine | tiny_accent | 14.4 × 4.3 px | 18.0 × 5.4 px |

## Supplied terrain-reference points

| Source label | Offset | Distance | Rendering rule |
|---|---:|---:|---|
| Sion Hill (Sion Fort) | -11.54° | 4.76 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Neat's Tongue (Trombay summit) | -1.35° | 10.11 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Antop Hill | +20.76° | 5.35 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Gharapuri (Elephanta) | +24.49° | 14.99 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |
| Cannon hill | +28.34° | 14.68 km | terrain-reference point only; render its calculated position and elevation without adding unsupported structures |

## Origin context

- Mount Mary church (1761 building): 38 m away, offset +62.9°, outside image-right.

## Representative land/water rays

- **Left** (-21°, bearing 81.3°): open water begins at about 0.66 km.
- **Centre** (-0°, bearing 102.0°): open water begins at about 0.36 km.
- **Right** (+21°, bearing 122.7°): open water begins at about 0.51 km.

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
- Do not pull Ghatkopar into the frame; calculated offset is -38.6°.
- Do not pull Kirol (Ghatkopar) into the frame; calculated offset is -38.1°.
- Do not show nearby origin feature Mount Mary church (1761 building); it is outside image-right at offset +62.9°.
- Any target is on the wrong side of another target relative to the table above.
- The principal water/land pattern contradicts the camera-space plate.
- A terrain-occluded landmark is shown as fully visible.
- A distant building is enlarged merely to make it legible.

## Reference rule

Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.
