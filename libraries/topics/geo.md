# Maps and geometry: 10 Python libraries in Blood

Ports for distances, tiles and coordinates. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [area-blood](../../../../../area-blood) | Area of a GeoJSON shape on the globe | Polygon with 5,000 points | 1.89 | 0.874 | from 1.7 times slower to 2.2 times faster |
| [haversine-blood](../../../../../haversine-blood) | Distance between two places on the globe | 1,000 distances, one call each | 1.13 | 1.51 | from 2.4 times slower to about the same |
| [mercantile-blood](../../../../../mercantile-blood) | Web map tiles, their bounds and quadkeys | Tile for each of 500 places | 0.759 | 1.25 | from 1.8 times slower to 76 times faster |
| [openlocationcode-blood](../../../../../openlocationcode-blood) | Google's plus codes for places | Encode 500 places | 2.19 | 0.794 | 2.8 to 5.9 times faster |
| [polyline-blood](../../../../../polyline-blood) | Google's compact text for a route | Encode a route of 1,000 points | 1.73 | 0.167 | 1.2 to 16 times faster |
| [pygeohash-blood](../../../../../pygeohash-blood) (compiled) | Short text codes for places (geohash) | Encode 1,000 places, one call each | 0.499 | 1.49 | from 4.0 times slower to 2.1 times faster |
| [rdp-blood](../../../../../rdp-blood) | Fewer points for a line that looks the same | 1,000 points in a list, epsilon 1 | 320 | 0.349 | 25 to 3,726 times faster |
| [tripy-blood](../../../../../tripy-blood) | Triangles for a polygon | Polygon with 200 corners | 101 | 0.35 | 1.4 to 287 times faster |
| [utm-blood](../../../../../utm-blood) | UTM map coordinates from latitude and longitude, and back | 500 places to UTM, one call each | 22.8 | 1.3 | 3.2 to 18 times faster |
| [vincenty-blood](../../../../../vincenty-blood) | Exact distance between two places on the ellipsoid | 300 distances, one call each | 2.59 | 0.639 | from 11 times slower to 7.6 times faster |

"Compiled" means that the original already uses compiled code.
