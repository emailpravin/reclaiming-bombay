# Bandra annual growth simulation

## Output

The simulation represents every year from 1600 through 1950. Each year has one explicit state. The final 30 fps video holds each annual state for three video frames, with longer pauses only at documented turning points.

## Registration

One immutable high-resolution terrain and water plate defines the camera, crop, relief, horizon and geographic control. Image generation may create texture and reusable assets but may not redraw the whole frame for each year.

Every accepted annual frame must pass these checks:

1. shoreline and hill control points differ from the master by no more than two pixels;
2. enduring landmarks retain fixed projected coordinates;
3. causeway and railway endpoints remain fixed after construction;
4. no crop, zoom, roll or focal-length change occurs;
5. mangrove, mudflat, open water and reclaimed land masks remain mutually exclusive.

## Layer order

1. immutable terrain and natural shoreline;
2. dated land gain, embankments, drainage and reclamation;
3. tidal channels, mudflat, salt marsh and mangroves;
4. fields, orchards and palm groves;
5. settlement envelopes and household compounds;
6. landmark lifecycle states;
7. routes and transport;
8. atmosphere, smoke and temporary activity.

## Settlement growth

The opening landscape is not a miniature continuous town. It contains Koli shore settlements and separate agrarian pakhadis including Chimbai, Ranwar, Chuim, Pali, Danda, Sherly, Rajan, Mala and Kantwadi. Annual household growth is deterministic inside each settlement envelope.

Population anchors guide total density but do not place houses by themselves. Ordinary compounds use small plinths, narrow lanes and mixed courtyards. Large institutions and hill houses remain a small minority.

## Architecture

- 1600s: country clay tile, palm or straw according to status and settlement zone.
- After the mid-1800s: gradual Mangalore-tile adoption, pitched roofs, porches, verandahs and timber details.
- Late 1800s to early 1900s: selected tropical cottages, bungalows and mansions on Mount Mary and Pali Hill.
- 1930s to 1950: modest chawl-like rows and low apartment blocks increase, while village cores remain legible.
- Circa 1875 onward: Godiwala Bungalow may be used as a specific Mount Mary mansion anchor. Oral history identifies Nusserwanji Pestonji Godiwala as its builder and a recent architectural profile supports an approximately 150-year age, but no deed or exact construction year has been verified. Treat 1875 as a medium-confidence modelling date and never use the bungalow as a generic style for ordinary homes.

## Reclamation and wetlands

The 1843-45 causeway is constructed visibly over three annual states. The later railway is a separate raised corridor. Before 1950, land gain is mainly linear embankments and localized filling near the station, slaughterhouse and road approaches.

Mangroves remain extensive in the sheltered Mahim and Mithi creek system. Restricted tidal circulation can produce local silting and mangrove expansion in one pocket while filling or drainage removes another. Major Bandra Reclamation is reserved for a later extension into the 1960s and 1970s.

## Traffic

Traffic is sampled from dated route-specific weights rather than scattered uniformly:

- early village lanes: pedestrians, head loads and handcarts;
- shore settlements: fishing boats, net carriers and fish baskets;
- causeway after 1845: pedestrians, bullock carts and horse traffic;
- station after the 1860s: trains, porters, tangas and goods handling;
- slaughterhouse 1867-78: livestock and meat train;
- after 1879: bullock meat-vans;
- early twentieth century: rare cars among continued animal traffic;
- late 1920s and 1930s: sparse buses on arterial routes;
- after 1949: more buses, taxis and cars, while bicycles and goods carts remain.

The weights are reconstruction parameters, not claimed traffic counts.

## Roads and landmark callouts

The causeway-to-Mount-Mary road is a dated feature. Build it between 1848 and 1854 as a modest road from the Bandra causeway landing through the later Hill Road corridor, narrowing into a winding ascent to Mount Mary. It must never be rendered as a broad boulevard.

The causeway's principal northward continuation follows the older Ghodbunder Road corridor, later called S.V. Road. Hill Road branches west toward St Andrew's and the Mount Mary approach. Linking Road is a separate later arterial introduced only within the 1940s, running north toward Khar and Juhu. Derive all three centerlines from the dated 1932 and 1954 map geometry; never ask the image model to infer or merge them from their modern names.

Every named landmark uses a lifecycle state rather than a timeless icon. A callout becomes eligible only when the dated structure or institution exists. Construction, destruction, relocation, rebuilding and name changes must alter both the visual asset and its label. Mount Mary therefore progresses through the 1570 oratory, 1640 chapel, 1738-60 ruin, 1761 rebuilt chapel, nineteenth-century renovations and 1904 church.

The film pipeline reads the draft working registries in `contributions/bandra-continuous-growth-1600-1975/`. A landmark with no registered historical coordinate remains a research gap and is not placed by visual guesswork. Settlement population ranges control relative density only; village character and mapped envelopes control where that density appears.

Callouts are deterministic overlays, not image-model text. Each contains:

1. the historically appropriate name;
2. the construction or opening year, or an explicit decade/range when exact dating is unresolved;
3. a leader line anchored to the landmark's projected coordinate;
4. a brief large introduction when the feature appears, followed by a smaller persistent label;
5. collision avoidance and a final labelled hold frame so every included landmark can be read.

Priority labels include Mount Mary, St Andrew's, St Anne/Santa Ana and its later site use, St Peter's, St Stanislaus, St Joseph's Convent, Panthaki Tata Agiary, Mount Carmel Church, Bandra station, Bandra Mosque, St Andrew's High School and other dated schools, churches, temples, mosques, markets and civic buildings visible within the camera frustum. Institutions founded after the endpoint, such as Apostolic Carmel High School in 1953, must not leak into a 1950 render.

No generated landmark may appear unless it has a registered feature identity, a projected coordinate and a valid lifecycle state for the rendered year. This explicitly prohibits the unsupported northern Bandra church that appeared in the first 1950 concept frame.

The Mahim side develops independently rather than remaining a static backdrop. Preserve its early compact town, Koli hamlet, bazaar, Makhdoom Ali Mahimi shrine, St Michael's, fort and coconut gardens; add causeway traffic after 1845, railway-led growth later in the nineteenth century, the Shivaji Park scheme from 1929 and only the beginning of the Mahim town-planning scheme in 1950. Mahim labels follow the same dated-callout rules as Bandra labels.

## Approval previews

Before the annual renderer is built, produce three low-resolution, identically framed approval images:

1. opening village landscape, 1640;
2. earliest stable post-causeway state, 1846;
3. mature low-rise suburb, 1950.

Do not begin the full annual render until these three states are accepted.
