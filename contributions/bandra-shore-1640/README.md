# Bandra rock shore and documented dry sites (1640 base correction)

The 1640 environmental base splits land from water on 30 m bare-earth cells. At Bandra this put
four documented sites off dry land:
- the Castella de Aguada (dated 1640), 64 m into the tidal reef;
- the upper lookout tower, 23 m out;
- Mahim fort, 20 m into the creek bank;
- Santa Ana, 108 m into the creek.

The pilot already had a Santa Ana correction (BM_SF01), but the builder never applied it. It stores
`surface_class`, and the builder reads only `surface_override_class`.

## What this package adds

Made by `scripts/build_documented_dry_sites.py --package contributions/bandra-shore-1640` from
the rule tables `dry_site_rules.csv`, `rock_shore_rules.csv` and `rock_shore_regions.geojson`:

| Correction | New dry land | Valid | Ground height |
|---|---|---|---|
| Rock under the Castella de Aguada (radius 45 m, clipped to today's land) | 0.75 ha | 1500 onward | raw bare-earth model |
| Rock under the upper lookout tower | 0.06 ha | 1500 onward | raw bare-earth model |
| Ground under Mahim fort | 0.17 ha | 1500 onward | raw bare-earth model |
| Santa Ana platform, joined to the Bandra shore | 1.34 ha | 1600-1852 | 3.0 / 4.5 / 6.0 m |
| Bandra basalt shore that is land today, outside modern fill | 7.8 ha | 1500 onward | raw bare-earth model |

The rock shore is taken from today's coastline. Rock shores barely move in four centuries, and
built promenades are excluded through the modern-disturbance layer. Santa Ana's ground today is
modern fill, so its platform is joined to the 1640 Bandra shore instead of being clipped to today's
land.

## Status

Imported on the owner's instruction (2026-12-11: "no need to keep asking permissions"). No
generated image was used as evidence.
