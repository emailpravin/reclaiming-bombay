# Owner acceptances for view research audits

A view whose research audit (`scripts/audit_view_coverage.py`) has
`research_required` items in visually significant areas fails the
pre-generation gate (`scripts/view_gate_record.py`) unless the project owner
accepts each item here, in writing.

One CSV per view, named `<view-id>.csv`:

    locality,band,theme,accepted_by,accepted_on,reason
    Mahim,middle,land_use,<owner name>,2026-12-11,generic palm gardens and fields acceptable at this distance

- `locality`, `band` and `theme` must match the audit exactly.
- `accepted_by` and `reason` are required; a row without them is ignored and
  reported in the render record.
- An accepted item makes the gate `warning`, never `pass`, and the acceptance
  is copied into the view's render record.

Only the owner writes these files. Scripts and agents never create or edit
them.
