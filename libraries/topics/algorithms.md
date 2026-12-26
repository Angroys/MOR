# Algorithms and games: 17 Python libraries in Blood

Ports for search, packing, trees, chess and poker. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [ahocorapy-blood](../../../../../ahocorapy-blood) | Finding thousands of keywords in a text at once | 2,000 keywords in a text of 30 KB | 5.17 | 0.414 | from 2.2 times slower to 37 times faster |
| [binpacking-blood](../../../../../binpacking-blood) | Dividing weights over bins | Divide 2,000 weights over 20 bins | 2.09 | 0.644 | 1.6 to 14 times faster |
| [chess-blood](../../../../../chess-blood) | The rules of chess: legal moves, check and checkmate | Legal moves of 120 positions | 5.87 | 2.19 | 2.7 to 98 times faster |
| [deuces-blood](../../../../../deuces-blood) | Ranking poker hands of 5 to 7 cards | 200 hands of 7 cards | 3.21 | 0.354 | from 1.5 times slower to 20 times faster |
| [glicko2-blood](../../../../../glicko2-blood) | Glicko-2 ratings for players of a game | 100 rating periods with 10 games | 3.68 | 0.74 | 1.6 to 12 times faster |
| [hilbertcurve-blood](../../../../../hilbertcurve-blood) | Positions along a Hilbert curve, in any number of dimensions | Distances of 1,000 points in two dimensions | 13.1 | 0.607 | 3.8 to 21 times faster |
| [intervaltree-blood](../../../../../intervaltree-blood) | Finding the intervals at a point or in a range | Intervals at a point, 200 times in 2,000 | 1.03 | 0.968 | from about the same to 12 times faster |
| [jenkspy-blood](../../../../../jenkspy-blood) (compiled) | Natural breaks, for example to colour a map | 1,000 values, 6 classes | 4.1 | 4.51 | from about the same to 2.9 times faster |
| [kdtree-blood](../../../../../kdtree-blood) | Finding the nearest points in space | Nearest of 2,000 points, 100 times | 5.39 | 0.85 | 2.0 to 6.3 times faster |
| [munkres-blood](../../../../../munkres-blood) (compiled) | The cheapest way to assign workers to jobs (Hungarian method) | 50 x 50 integers | 1.56 | 0.445 | 2.0 to 10 times faster |
| [pathfinding-blood](../../../../../pathfinding-blood) | Shortest paths on a grid, for example in games | A* across a grid of 100 x 100, diagonal | 16.9 | 0.476 | 5.0 to 39 times faster |
| [py3dbp-blood](../../../../../py3dbp-blood) | Packing boxes into bins in three dimensions | Pack an order of 40 boxes into 4 bins | 59 | 0.615 | 18 to 254 times faster |
| [pymorton-blood](../../../../../pymorton-blood) | Morton codes (Z-order curve) for integers and coordinates | Interleave 1,000 pairs, one call each | 1.02 | 1 | from 1.1 times slower to 59 times faster |
| [rectpack-blood](../../../../../rectpack-blood) | Packing rectangles into larger ones, for example to cut boards | 150 rectangles, default options | 17.8 | 0.588 | 7.8 to 30 times faster |
| [tdigest-blood](../../../../../tdigest-blood) | Percentiles of a stream of numbers from a small summary | Digest of 5,000 numbers at once | 115 | 6.25 | 3.9 to 56 times faster |
| [toposort-blood](../../../../../toposort-blood) | Sorting items so that each comes after what it depends on | 2,000 items with 6,000 dependencies | 5.67 | 2.74 | from 1.2 times slower to 97 times faster |
| [treys-blood](../../../../../treys-blood) | Ranking poker hands of 5 to 7 cards | 200 hands of 7 cards | 2.67 | 0.701 | from 3.6 times slower to 15 times faster |

"Compiled" means that the original already uses compiled code.
