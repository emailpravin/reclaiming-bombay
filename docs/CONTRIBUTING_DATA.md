# Contributing historical data

Contributors do not need to write code or use QGIS. A contribution may contain
only a story and a citation, only a GIS layer, or a mixture of documents and
geography.

## Contribution paths

### Descriptive evidence

Use the source and claim CSV templates for books, parish histories, archival
documents, oral histories, travellers' accounts, photographs, or descriptive
research. Record what the source actually establishes. Do not turn a relative
phrase such as "beyond the grove" into exact coordinates without a separate
interpretation record.

### Spatial evidence

Supported source formats are GeoPackage, GeoJSON, Shapefile, KML, coordinate
CSV, GeoTIFF, and a georeferenced map with its control points. Preserve the
original file and describe its CRS, scale or resolution, represented date,
georeferencing error, transformations, and licence.

### Mixed contribution

A contribution can combine a document, extracted claims, proposed feature
matches, and spatial files. Proposed matches remain proposals until reviewed.

## Package layout

```text
contributions/<contribution-id>/
├── manifest.json
├── sources.csv
├── claims.csv
├── features.geojson       # optional
├── states.csv              # optional reviewed time-varying model states
├── model_decisions.csv     # optional reviewed reconstruction decisions
├── feature_identities.csv  # optional label, modern/historical area, part_of
├── names.csv               # optional alternate, source and historical names
├── feature_aliases.csv     # optional retired ID -> replacement ID
├── rasters/               # optional
├── assets/                # optional documents or images
└── README.md              # optional explanation
```

The manifest must conform to `schemas/contribution.schema.json`. Templates are
in `contributions/templates/`.

## Review lifecycle

```text
draft -> submitted -> validated -> reviewed -> accepted
                                      |          |
                                   disputed   superseded
                                      |
                                   rejected
```

Acceptance as evidence does not automatically make a claim part of the current
reconstruction. A separate model decision controls that.

Packages with manifest status `reviewed` or `accepted` are imported by
`scripts/build_canonical_model.py`. Draft, submitted, disputed, rejected and
superseded packages remain registered work products but do not enter the
compiled catalogue.

## Required provenance

Every contribution must identify:

- contributor or responsible organisation;
- source citation and locator;
- source type;
- represented date or period, if known;
- geographic scope, if known;
- rights or licence status;
- whether redistribution is permitted;
- limitations known to the contributor.

Restricted source files must not be committed. Their metadata and stable archive
location may still be registered.

## Automatic validation

Validation checks structure rather than historical truth:

- required identifiers and fields;
- duplicate identifiers;
- referenced source IDs;
- valid confidence and evidence vocabularies;
- coordinate ranges and declared CRS;
- valid temporal intervals;
- file existence and optional checksums;
- redistribution status.

Historical review remains a human responsibility, assisted by source retrieval,
geospatial checks, and explicit uncertainty reports.

## Conflicts and corrections

Never overwrite a conflicting source claim. Add the new claim, link both to the
same feature when appropriate, and propose a revised model decision. Corrections
to transcription errors may supersede the erroneous record while retaining its
audit history.
