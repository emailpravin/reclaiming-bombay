# Controlled vocabularies

## Evidence class

| Value | Meaning |
|---|---|
| `documented` | The cited source directly records the claim |
| `strongly_inferred` | A conclusion follows closely from documented evidence and physical constraints |
| `plausible` | A reasoned reconstruction supported generally but not directly demonstrated |
| `speculative` | A placeholder or weakly supported possibility |
| `lead` | Unreviewed information requiring source verification |

Legacy imports may contain `scholarly reconstruction`. During migration it maps
to `plausible`; the original source value remains in the imported file.

## Confidence

`high`, `medium`, `low`, or `unknown`. Confidence expresses the current
assessment of correctness and is separate from evidence class.

## Review status

`draft`, `submitted`, `validated`, `reviewed`, `accepted`, `disputed`,
`rejected`, or `superseded`.
