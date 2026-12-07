# Mahim Causeway era, circa 1850

This contribution models the same Mount Mary view used by the 1640 benchmark
at a deliberately chosen transition date: the Mahim Causeway had opened in
1845, while the railway-led suburban building boom had not yet transformed
Bandra.

The dated snapshot therefore preserves the broad earlier landscape—rice land,
coconut gardens, hamlets, tidal mud, mangroves and open water—but adds a narrow
earth-and-stone causeway, the new Mount Mary approach road, the actual Mahim
Fort state, and the 1761 phase of Mount Mary church. Santa Ana's earlier
fortified Jesuit complex is explicitly absent.

The causeway is a generic temporal surface override. The application reads its
state attributes and buffers its accepted line geometry; no Bombay place name
is hard-coded in the snapshot builder.

The package also carries a conservative positive-land envelope for the broad
Mount Mary-Hill Road-causeway-landing sector. It corrects a known failure of
the regional elevation-only rule, which had classified the documented Bandra
town corridor as open water because much of it lies below five metres today.
The envelope is an interpreted topology constraint with 200 m horizontal
uncertainty, not a surveyed 1850 shoreline. The tidal creek and Mahim basin
remain outside it.

At the opposite terminus, the traced 1812-16 survey provides positive land
evidence for the Mahim Fort, church and northern settlement core. This prevents
the generic channel-carving rule from cutting the causeway endpoint away from
Mahim.

The user-supplied c.1850 Pouget/Madeley lithograph, *The Church and River at
Mahim, Bombay* (British Library P2362), is unusually valuable direct visual
evidence. It supports the exposed tidal bank, local boat scale, discontinuous
plastered and tiled buildings, coconut groups and subdued distant hills. It is
not used as the Mount Mary camera composition because its own viewpoint is not
yet established. The supplied HathiTrust link remains a registered lead only:
automated access could not verify its title or sequence-page content.

## Main uncertainties

- The line is a route proxy rather than a surviving 1840s engineering plan.
- The 14 m rendered width is a conservative model estimate.
- The exact southern edge of the Bandra positive-land envelope is uncertain;
  it must be refined when a survey-grade pre-railway local map is registered.
- The 1882 description of Bandra land use is used backward as a persistence
  analogue with medium confidence.
- Period landmark heights and façades are bounded reconstructions.
