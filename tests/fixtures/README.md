# Regression fixtures

These files are test inputs, not active geographic partitions:

- `benchmark_viewpoints.gpkg` contains the three preserved camera inputs;
- `legacy_scene_manifests/` contains the pre-migration camera contracts used to
  verify that canonical scene compilation has not changed unintentionally.

Once a deliberate geographic correction is accepted, the old fixture should
continue to document the prior release while a reviewed fixture is added for the
new model version.
