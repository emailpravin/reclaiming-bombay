# Contributing to Reclaiming Bombay

You do not need to know GIS or write code. A useful contribution can be one
source, one correction or one photograph.

## The easiest way: point us to a source

Open a **Source or historical clue** issue and provide as much as you know:

- a link, archive reference or photograph;
- what you think it tells us;
- the place and approximate date;
- a page, folio or timestamp if available;
- whether the file may be redistributed.

An AI assistant can help turn this into a structured contribution. AI-extracted
claims remain proposals until a person reviews the source.

## Structured contributions

Copy `contributions/templates/` into a new directory under `contributions/`.
Register the source in `sources.csv` and record one claim per row in
`claims.csv`. Optional files can add feature geometry, dated states or a model
decision.

Read:

- [`docs/CONTRIBUTING_DATA.md`](docs/CONTRIBUTING_DATA.md)
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md)
- [`schemas/VOCABULARIES.md`](schemas/VOCABULARIES.md)

Validate the package:

```sh
.venv/bin/python scripts/validate_contribution.py contributions/<your-package>
```

Validation checks the package structure. It does not prove that a historical
claim is correct.

## Using an AI coding assistant

Give the assistant access to the repository and tell it:

> Read `AGENTS.md` and `AI_README.md` completely before making changes. Add my
> source as a contribution. Keep the source, claim, interpretation and generated
> image separate. Do not mark it reviewed without human review.

An AI assistant may:

- transcribe or summarize a source;
- create source and claim records;
- propose feature matches and coordinates;
- record uncertainty;
- run structural checks;
- prepare maps and scene manifests.

It may not use a generated picture as evidence or silently turn a guess into a
documented fact.

## Confidence and disagreement

Use the evidence classes defined in `schemas/VOCABULARIES.md`:

- documented;
- strongly inferred;
- plausible;
- speculative;
- lead.

Do not delete a conflicting claim. Add the new evidence and explain why the
current model should or should not change.

## Rights and privacy

Do not commit copyrighted scans, private family photographs or restricted
archive files unless you have permission. Metadata and a stable source locator
can still be contributed. Record the rights status honestly; never guess a
licence.

