# Reclaiming Bombay

Bombay was built by reclamation. Over centuries, people filled creeks,
connected islands and pushed roads across tidal water.

This project uses the same word in another way. It tries to **reclaim old
Bombay from the past**.

Bandra is being rebuilt again. Old houses, village lanes, gardens and familiar
views are giving way to new buildings. Change is part of every city. But when a
place changes quickly, it becomes hard to remember what was there before—not
only twenty years ago, but two hundred or four hundred years ago.

What would we have seen from Mount Mary in 1640? Where did Bandra end? How much
water lay between Bandra and Mahim? Could we see Trombay? Where were the rice
fields, fishing villages, churches, forts, palm groves and mangroves?

An image generator can make a beautiful answer. It can also put a hill on the
wrong side, join two islands that were separated by water, or show a modern
church hundreds of years too early.

Reclaiming Bombay starts with the evidence instead.

## A camera into the past

The idea is simple. Choose:

- a place to stand;
- a year;
- a direction to look;
- and how wide the view should be.

The system then builds its best estimate of what should be visible. It checks
the terrain, coastline, water, vegetation, settlements, roads and buildings for
that date. It calculates distance, direction, scale and whether a hill or grove
would block something from view.

Only after that do we ask an image model to turn the result into a painting or
photo-like reconstruction.

```mermaid
flowchart LR
    A[Sources] --> B[Individual claims]
    B --> C[Reviewed interpretation]
    C --> D[Map for a chosen year]
    D --> E[Calculated camera view]
    E --> F[Painting or reconstruction]
```

The image is not the historical record. It is the last and least certain part
of the process. If the evidence changes, the map and the image can change too.

## What information goes into it?

No single map tells us what Bombay looked like in 1640. The landscape has to be
built from many kinds of evidence.

### The shape of the land

We begin with modern elevation data. The current model uses FABDEM, a global
terrain dataset with buildings and trees removed. It helps us recover the
height and shape of hills such as Mount Mary, Sion and Trombay.

Modern terrain is not automatically historical terrain. Quarries, reservoirs,
landfills and reclamation have changed it. Those changes have to be identified
and corrected or marked as uncertain.

### Old maps and surveys

The project uses later surveys to help reconstruct older coastlines, including:

- Thomas Dickinson's survey of Bombay from 1812–16;
- a Soviet General Staff map from 1954;
- a Portuguese map of Sashti from 1639;
- Thornton and Clerk's map of Bombay and Salsette from 1685.

These maps have different scales and purposes. A naval chart, for example, is
useful for islands, channels and navigation. It is not a property survey. Every
map keeps its date, scale, limitations and georeferencing error.

### Written history

Travel accounts, letters, church histories, government records and scholarly
research tell us about villages, farms, ferries, forts and communities.

The current Bandra research includes Portuguese royal correspondence, Jesuit
records, John Fryer's account of Bandra in 1675, early English factory records,
Anglo-Portuguese negotiations, government Gazetteers and modern scholarship
based on Portuguese archives.

The full source register also includes Simão Botelho's sixteenth-century
revenue material, the 1705 *Junta da Fazenda* records, later Bombay Presidency
Gazetteers, municipal heritage reports and archaeological and architectural
studies. The public repository keeps the complete citation, exact locator,
rights status and limitations for each source. This article names the main
groups rather than pretending that they all provide the same kind of proof.

### Revenue and land records

Tax and revenue records can tell us what people grew and what kinds of work
supported a village. The project has begun using transcribed Portuguese revenue
tables, customs-farm records and property records.

We do not yet have a complete parcel map of Bandra in 1640. A tax record may
show that rice farming was important without telling us the exact boundary of
every field. The model must keep that difference clear.

### Plants and natural habitats

The project uses *The Bombay Flora* of 1861, James Wales's views from the
1790s, modern mangrove studies, plant records from the Sanjay Gandhi National
Park region and descriptions of old gardens and palm groves.

Later evidence cannot prove that a particular tree stood in a particular place
in 1640. It can help us understand which plant communities suit a rocky hill, a
beach ridge, a tidal creek or a low wet rice field.

### Buildings and settlements

Parish histories, archival accounts, heritage reports, surviving sites and
population clues help place churches, shrines, forts and villages.

A modern location may tell us where a church stood. It does not mean the modern
building should appear in an older view. The system stores the form that is
supported for the chosen period, along with what is not known.

### Photographs from today

Modern photographs can help calibrate the camera. They show the apparent size
of durable terrain, the direction of the view and the field of view of the
lens.

A 2010 photograph from Balmoral Hall helped us correct the Mount Mary view. Our
distance and height for Trombay were reasonable, but our first camera was too
wide. It made the hill look much smaller than it should.

![The photographer's modern Mount Mary view above the calibrated historical reconstruction](../../data/evidence/source_photographs/mount-mary-balmoral-c2010-stacked.png)

The photograph was used to calibrate the camera and terrain only. Its modern
buildings, reclaimed shoreline and vegetation were not copied into 1640.

## From a clue to a rice field

Suppose someone finds a diary saying that rice was grown in Bandra in 1640.

That is useful evidence, but it does not immediately become a precise field on
the map.

The project would record:

1. who wrote the diary;
2. when it was written;
3. the exact passage and page;
4. which place and period it describes;
5. whether the author saw it directly;
6. how precisely it can be located.

The claim might begin as **plausible**.

If a government revenue record also shows income from rice farming in the same
village, the conclusion becomes stronger. If an old map identifies paddy land,
and the soil, elevation and drainage also suit rice, we can make a better
estimate of where those fields may have been.

The project uses plain confidence labels:

- **Documented** — a source directly records it;
- **Strongly inferred** — several facts point clearly to it;
- **Plausible** — it fits the evidence but is not directly proved;
- **Speculative** — it is a possible placeholder and must remain visibly
  uncertain.

We also record uncertainty in date and location. Three books repeating the same
old statement do not count as three independent sources.

## Looking east from Mount Mary in 1640

The view below is the current best estimate from the summit of Mount Mary,
looking east-southeast.

![A calibrated reconstruction of the view from Mount Mary around 1640](../assets/reclaiming-bombay/mount-mary-1640-calibrated.png)

The terrain comes from the elevation model. The long hill in the centre is
Trombay, about ten kilometres away. Its size was checked against the modern
photograph.

The image also shows the broad tidal landscape between Bandra and Mahim:
water, exposed mud, salt marsh and mangrove. Mahim remains a separate landmass.
Small registered structures include Santa Ana at the far-left edge, St
Michael's Church, an early fortified site at Mahim and the Makhdoom Ali Mahimi
shrine. Their positions and apparent sizes are calculated before the image is
generated.

The landscape is still an estimate. The exact shape of every field, house and
tree is not known. The point is not to hide that uncertainty. The point is to
make the estimate traceable and open to improvement.

## The map beneath the view

The same evidence can produce maps as well as pictures.

![A reconstructed topographic landscape map of Bombay and Salsette around 1640](../assets/reclaiming-bombay/bombay-salsette-1640-map.png)

The map separates high ground, cultivated lowland, palm groves, mangroves,
tidal flats, beaches, rocky shores and open water. A camera can be placed at any
supported point and turned in any direction.

## The next view: when the causeway arrived

The next useful comparison is the same landscape in the 1840s, when the Mahim
Causeway connected Bandra and Bombay.

That reconstruction will require its own evidence: the causeway's alignment
and construction stages, culverts and tidal flow, the coastline of the period,
Mahim Fort, nearby settlements, fields, salt works and road traffic.

Putting the 1640, causeway-era and modern views beside each other would show
that Bombay did not change in one step. Water became road, villages became
suburbs, and each generation inherited a different landscape.

## An open resource

Reclaiming Bombay is being prepared as an open GitHub project. The aim is for
people to use it in two ways.

The repository will contain the schemas, source registers, claims, reviewed
interpretations, build tools, camera rules and selected example views. Large
terrain files will be released separately with checksums. Restricted archive
scans and private photographs will not be copied into the repository merely
because the project cites them.

### Generate a view

Someone can connect an AI coding tool to the repository and ask:

> Stand here in 1845, look southwest and show me the view.

The AI reads the source register, dated map, camera rules and contribution
instructions. It calculates the scene before generating an image.

### Add evidence

A contribution can be as small as a link and a sentence:

> This record says that rice was grown near this village in 1670.

An AI can help turn that source into structured data. It can extract a claim,
suggest a place and date, record uncertainty and prepare a contribution for
review.

The AI does not get to declare the claim true. The source remains attached to
it. Conflicting claims remain in the record. A reviewed decision determines
what appears in the current reconstruction.

People will also be able to contribute:

- family photographs;
- oral histories;
- parish and community records;
- maps and surveys;
- property and tax documents;
- ecological studies;
- archaeological and architectural research;
- corrected coordinates or GIS data.

The smallest useful contribution is not a finished database. It is a good clue
with a source.

## Follow the evidence

The claims behind this article are not hidden inside the prose. The repository
includes separate source registers for the
[initial Bombay pilot](../../contributions/initial-bombay-1640-pilot/sources.csv),
[Bandra research](../../contributions/bandra-1640-1700-deep-research/sources.csv)
and
[Back Bay and Malabar Hill research](../../contributions/marine-drive-back-bay-1640-1700/sources.csv).
The accompanying claim and model-decision files show what the project took from
each source and where it made an inference.

This matters because a citation by itself is not enough. A reader should be
able to see the particular statement it supports, the period it describes and
the uncertainty that remains.

## Reclaiming does not mean reversing

This project is not an attempt to stop Bombay from changing or to pretend that
one period was better than another.

It is a way to keep earlier landscapes visible beneath the present city. It can
help us remember that a road was once water, that a tower once looked across
rice fields, or that a neighbourhood was shaped by fishing, farming, worship
and trade long before its present buildings arrived.

Bombay was built by reclamation.

Reclaiming Bombay is one way to bring some of what was covered over back into
view.

