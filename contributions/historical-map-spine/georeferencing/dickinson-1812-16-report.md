# Dickinson survey 1812-16: provisional georeference

## Source artifact

- Local cache: `data/raw/historical/bombay_1812-16.jpg`
- Pixel dimensions: 3304 × 5009
- SHA-256: `6c02ace31beb509b5b90a528434f0f6dcadea1dd328d90bdfaa2d9629a1348cd`
- Commons source: <https://commons.wikimedia.org/wiki/File:Island_of_Bombay_Map_1812-16.jpg>
- The scanned artifact is an 1891 photozincographic reproduction printed in an
  1893 volume, not the manuscript survey sheet itself.

## Transformation

- Target CRS: EPSG:32643, WGS 84 / UTM zone 43N
- Model: first-order affine
- Control points: four imported from Wikimaps Warper map 8738
- Output resolution: 4 metres per pixel
- Internal control-point RMS: 31 metres
- Maximum internal control-point residual: 41 metres

The RMS describes how well an affine plane fits these four points. It does not
measure map accuracy and must not be used as the total positional uncertainty.

## Independent inspection

Five locations not deliberately added to the four-point fit were inspected in
the warped image: Worli Fort, Sion Fort, Sewri Fort, Bombay Castle and Malabar
Point. Their general ordering and regional placement are plausible. Local
offsets are visibly larger and harder to quantify because:

- the imported control points do not name the features selected;
- nineteenth-century reclamation changes make modern shorelines unsuitable as
  universal check lines;
- the scan is a reduced, folded, later printed reproduction;
- labels and symbols are displaced from the exact mapped site;
- some surviving structures have uncertain modern footprint centroids.

## Model status

`provisional`

Use this warp for regional topology, historical names, broad settlement and
route context, and candidate control-point discovery. Do not yet use it as the
sole evidence for metre-scale shoreline, parcel, road-width or building-footprint
geometry.

Before promotion to accepted geometry, add named and well-distributed control
and check points from stable sites, calculate withheld check-point errors, and
record a realistic positional uncertainty envelope.
