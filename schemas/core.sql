PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS contribution (
    contribution_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL,
    manifest_path TEXT,
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);

CREATE TABLE IF NOT EXISTS source (
    source_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    author_or_creator TEXT,
    title TEXT NOT NULL,
    publication_date TEXT,
    archive_or_publisher TEXT,
    locator TEXT,
    citation TEXT,
    licence_status TEXT,
    redistribution_allowed INTEGER NOT NULL DEFAULT 0 CHECK (redistribution_allowed IN (0, 1)),
    limitations TEXT,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);

CREATE TABLE IF NOT EXISTS feature (
    feature_id TEXT PRIMARY KEY,
    feature_type TEXT NOT NULL,
    canonical_name TEXT,
    modern_area TEXT,
    historical_area TEXT,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);

CREATE TABLE IF NOT EXISTS feature_external_id (
    feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    source_dataset TEXT NOT NULL,
    external_id TEXT NOT NULL,
    match_basis TEXT,
    review_status TEXT NOT NULL DEFAULT 'unreviewed',
    PRIMARY KEY (source_dataset, external_id)
);

CREATE TABLE IF NOT EXISTS feature_relation (
    subject_feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    relationship TEXT NOT NULL,
    object_feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    valid_from INTEGER,
    valid_to INTEGER,
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    notes TEXT,
    PRIMARY KEY (subject_feature_id, relationship, object_feature_id)
);

CREATE TABLE IF NOT EXISTS feature_name (
    feature_name_id TEXT PRIMARY KEY,
    feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    name TEXT NOT NULL,
    language TEXT,
    name_type TEXT,
    valid_from INTEGER,
    valid_to INTEGER,
    source_id TEXT REFERENCES source(source_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from)
);

CREATE TABLE IF NOT EXISTS claim (
    claim_id TEXT PRIMARY KEY,
    feature_id TEXT REFERENCES feature(feature_id),
    source_id TEXT REFERENCES source(source_id),
    property_name TEXT NOT NULL,
    claimed_value TEXT NOT NULL,
    source_locator TEXT,
    date_text TEXT,
    valid_from INTEGER,
    valid_to INTEGER,
    temporal_precision TEXT,
    evidence_class TEXT NOT NULL CHECK (evidence_class IN ('documented', 'strongly_inferred', 'plausible', 'speculative', 'lead')),
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    interpretation_notes TEXT,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from)
);

CREATE TABLE IF NOT EXISTS claim_source (
    claim_id TEXT NOT NULL REFERENCES claim(claim_id),
    source_id TEXT NOT NULL REFERENCES source(source_id),
    relationship TEXT NOT NULL DEFAULT 'supports',
    PRIMARY KEY (claim_id, source_id)
);

CREATE TABLE IF NOT EXISTS feature_state (
    state_id TEXT PRIMARY KEY,
    feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    valid_from INTEGER,
    valid_to INTEGER,
    description TEXT,
    status TEXT,
    attributes_json TEXT,
    evidence_class TEXT NOT NULL CHECK (evidence_class IN ('documented', 'strongly_inferred', 'plausible', 'speculative')),
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    model_priority INTEGER NOT NULL DEFAULT 0,
    model_version TEXT NOT NULL,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from)
);

CREATE TABLE IF NOT EXISTS model_decision (
    decision_id TEXT PRIMARY KEY,
    feature_id TEXT REFERENCES feature(feature_id),
    decision_type TEXT NOT NULL,
    decision_text TEXT NOT NULL,
    valid_from INTEGER,
    valid_to INTEGER,
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    rationale TEXT NOT NULL,
    model_version TEXT NOT NULL,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);

CREATE TABLE IF NOT EXISTS model_decision_claim (
    decision_id TEXT NOT NULL REFERENCES model_decision(decision_id),
    claim_id TEXT NOT NULL REFERENCES claim(claim_id),
    relationship TEXT NOT NULL CHECK (relationship IN ('supports', 'contradicts', 'qualifies', 'context')),
    PRIMARY KEY (decision_id, claim_id)
);

-- Spatial geometry is implemented as GeoPackage feature tables. This registry
-- carries the temporal and provenance fields shared by those geometry tables.
CREATE TABLE IF NOT EXISTS geometry_registry (
    geometry_id TEXT PRIMARY KEY,
    feature_id TEXT NOT NULL REFERENCES feature(feature_id),
    layer_name TEXT NOT NULL,
    feature_row_id INTEGER NOT NULL,
    geometry_type TEXT NOT NULL,
    crs TEXT NOT NULL,
    valid_from INTEGER,
    valid_to INTEGER,
    horizontal_uncertainty_m REAL,
    vertical_uncertainty_m REAL,
    source_id TEXT REFERENCES source(source_id),
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    preferred_for_model INTEGER NOT NULL DEFAULT 0 CHECK (preferred_for_model IN (0, 1)),
    source_dataset TEXT NOT NULL,
    external_id TEXT NOT NULL,
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);

CREATE TABLE IF NOT EXISTS raster_dataset (
    raster_id TEXT PRIMARY KEY,
    variable TEXT NOT NULL,
    path TEXT NOT NULL,
    crs TEXT NOT NULL,
    resolution_m REAL,
    valid_from INTEGER,
    valid_to INTEGER,
    source_id TEXT REFERENCES source(source_id),
    model_version TEXT,
    evidence_class TEXT NOT NULL CHECK (evidence_class IN ('documented', 'strongly_inferred', 'plausible', 'speculative')),
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    contribution_id TEXT REFERENCES contribution(contribution_id),
    recorded_at TEXT NOT NULL,
    superseded_at TEXT
);
