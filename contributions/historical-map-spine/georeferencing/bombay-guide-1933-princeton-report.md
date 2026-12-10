# Georeferencing the Princeton scan of the 1933 Bombay guide map

- **Scan:** Princeton University Library item j9602243j, 12,608 x 17,135 pixels at
  400 dpi, single band with a colour palette, no georeferencing. Local copy:
  `data/raw/historical/bombay_guide_1933_princeton_j9602243j.tif` (SHA-256
  `70e8f7d090c34afde887eceffeec28da189e6229115fa06b9f380078331766af`; not in Git,
  not redistributed: the item is in copyright).
- **Sheet:** "Bombay Guide Map including Part of Salsette", 1:25,000, Survey of
  India. The title block reads: a map of Bombay and Salsette, 1923, prepared by
  the Development Department, with additions and alterations up to 1932; printed
  1933 ("First Edition" stamp), with magnetic variation given for 1942, so this
  copy is a later printing of the first edition.
- **Method:** 21 control points on well-defined sites with modern coordinates
  (forts, churches, the Gateway, Flora Fountain, Banganga Tank, Haji Ali, Elephanta
  caves, and railway stations), picked by eye on full-resolution crops
  (`princeton-j9602243j-control-points.csv`). Coordinates from OpenStreetMap, or
  from the canonical model where OpenStreetMap had no match (Mount Mary, Sion Fort).
  The sheet's own graticule was not used: it is on the old Everest datum.
- **Fit:** first-order affine, pixel to EPSG:32643, about 1.60 m per pixel.
  Fit RMS 43.6 m; leave-one-out RMS 63.1 m (median 41.6 m; largest 192 m at
  Elephanta, the only control east of the harbour). A second-order fit was
  rejected: lower fit error but worse leave-one-out error.
- **Checks:** St Michael's Church, Mahim, held out: 32 m. An early St Andrew's
  Church pick was 311 m off and was found to be a misidentified symbol; it is not used.
- **Output:** `data/derived/bombay_guide_1933_princeton_georef.tif`, resampled to a
  north-up 1.6 m grid (nearest neighbour, palette kept). Regenerable; not in Git.
- **Use:** readings carry about 100 m uncertainty (fit error plus label offset).
  Positions east of the harbour (Elephanta) are less certain.
