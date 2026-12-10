# Dated map comparison: 1812-16 to the present

## What this comparison can answer

The registered sequence is intended to answer topological questions before an
image prompt is written:

- Does land, tidal water, mudflat or creek lie between two named places?
- Which shore does a causeway or ferry route reach?
- Is a feature in Bandra, Mahim, Worli, Bombay Island or the mainland?
- What lies behind the requested destination out to the human-visible horizon?
- Which portions of land are already reclaimed by the requested date?

It does not claim metre-scale historical coastlines.

## Period sequence

| Anchor | Strongest use | Important caution |
|---|---|---|
| 1764 Bellin | Early island identity, separation and broad regional relationships | Schematic and distorted; do not measure shoreline, bearing or distance |
| 1812-16 Dickinson | Bombay Island land/water form after early causeway works | Later printed reproduction; limited Salsette coverage |
| 1864-79 Admiralty | Harbour, shoals, creek mouths, islands and the Mahim causeway era | Hydrographic purpose; mixed survey/correction dates |
| 1933 guide map | Roads, railways, urban footprint and interwar reclamation | 1923 base with additions to 1932; Princeton high-resolution scan, not redistributed |
| 1954 AMS inset | Mid-century shoreline and regional transport topology | Duplicate versos; approximate 1:50,000 scale |
| 2026 Sentinel/OSM | Present shoreline check and modern change mask | Tide and ongoing reclamation; not historical evidence |

## Bandra-Mahim conclusions

1. Bandra remains a broad body of land east of Mount Mary toward the station
   and St Anne's area; it must not collapse into an ocean inlet in a generated
   view.
2. The Mahim causeway is a comparatively direct embankment across the creek at
   Bandra's eastern/southeastern edge. It does not arc through open water toward
   Mount Mary.
3. Mahim lies across the creek/bay from Bandra. Worli lies farther south and can
   sit behind the Bandra headland in the appropriate view, separated by water.
4. A view aimed at Mahim continues beyond it to the mainland and Trombay hills
   where terrain and curvature permit; “destination” is not the horizon.
5. Historical-map coverage is good for Bandra, Mahim, Bombay Island and
   southern Salsette. It declines north of Juhu-Andheri and must be flagged in
   the research-coverage layer.

## Pipeline rule

Before settlements or landmarks influence image generation, compile a dated
base surface from the best available map before and after the requested year.
Render that natural/directed-construction layer as a spatial conditioning image
and run automated checks for origin-to-water distance, route endpoints,
landmark-to-water distance, relative bearings, intervening water and horizon
order. Narrative evidence then enriches the surface; it does not replace it.
