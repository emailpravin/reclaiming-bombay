# Settlement presence review for 1640

This package proposes which settlements were present in 1640. It follows the
project rule that more independent sources make a stronger claim, and that a
later or modern point says where a place is, not whether it existed then.

Status is `reviewed` (project owner, 2026-12-08); the canonical builder imports it.

## How each settlement was scored

| Class | Rule |
|---|---|
| Strongly inferred | A dated record before 1640 naming the place, plus independent support: landmarks of the period or records after 1640 |
| Plausible | Only Teixeira's Portuguese-period name pairing (column date unchecked), or a single later seventeenth-century record |
| Not included | Only 1812-16, 1917 or modern records in the repository |

## Results

| Proposed for 1640 | Settlements |
|---|---|
| Strongly inferred, high | Mahim, Mazagaon |
| Strongly inferred, medium | Parel, Worli, Chembur, Anik, Deonar, Trombay, Marol, Kurla, Manori |
| Plausible, medium | Sion, Versova (Andheri West) |
| Plausible, low | Mahul, Bhandup, Charkop, Chena, Chendani, Sahar, Tunga, Vikhroli, Airoli, Matunga, Naigaon, Wadala, Sewri, Colaba, Dongri (South Mumbai), Danda |
| Already present (unchanged) | Bandra, Bombay town, Girgaon, Cavel, Walkeshwar, Chimbai, Pali, Ranwar, Chuim |
| Not included | 61 places with only later records |

`presence_review.csv` lists the evidence behind each row.

## New evidence registered

- **Teixeira, Appendix II (1535-1550 revenue tables):**
  - Mahim district and customs house, Mazagaon and Bombay ("Mombaim") every
    year from 1535;
  - the 1540s grants of "Parela, Varela e Siva" (Parel, Worli and an
    unidentified "Siva");
  - the grant of "Chembur, Anica, Turumbá, Maula e Deunara";
  - the "praganas of Malar and Marol".
- **Greater Bombay Gazetteer, Places chapter (already registered as
  MCE-S005):**
  - Manori church, 1559;
  - the Mazagaon manor, 1548-71;
  - parapets at Mahim and Sion, 1673;
  - forts at Mazagaon, Sion, Mahim and Worli supplied with cannon, 1684;
  - Jesuit property at Parel confiscated, 1689-90.

## Effect on the model

States start at the earliest dated evidence and stay open, at model priority
15. That is above the pilot's point-only states and below package states that
carry rendering detail. Settlement points are not drawn in views, so rendered
scenes do not change. Trombay has no point of its own, so it would be present
without a location.

## Open questions

- "Siva" in the 1548 grant: Sion or Sewri?
- "Maula": Mahul?
- Upgrading the plausible places needs the concordance column dates, or a
  check of the 1639 and 1685 maps for village labels.
- Malad, Borivali and other villages named in the 1548 tables have no gazetteer
  identity yet.
