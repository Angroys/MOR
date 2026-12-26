# Graphics and color: 13 Python libraries in Blood

Ports for images, codes, noise and color spaces. Each one covers part of the original, and its repository lists the limits.

[All libraries](../README.md) · [How it was measured](../README.md#how-the-ports-were-measured)

| Library | For | Task measured | Python (ms) | Blood (ms) | All tasks |
| --- | --- | --- | ---: | ---: | --- |
| [asciichartpy-blood](../../../../../asciichartpy-blood) | Line charts in the terminal | 120 points, 15 rows high | 0.247 | 0.0337 | from 1.6 times slower to 9.2 times faster |
| [blurhash-blood](../../../../../blurhash-blood) | Short text placeholders for images | Encode a 32 x 32 image, 4 x 4 components | 7.89 | 0.356 | from about the same to 34 times faster |
| [colormath-blood](../../../../../colormath-blood) | How different two colours look | CIE 2000, one colour against 256 | 0.364 | 0.0697 | 2.3 to 14 times faster |
| [colorthief-blood](../../../../../colorthief-blood) | The main colours of an image | Palette of 10 colours, 200 x 150 pixels | 101 | 0.538 | 21 to 203 times faster |
| [hsluv-blood](../../../../../hsluv-blood) | Colours with even lightness | Convert 500 colours to HSLuv, one call each | 5 | 1.29 | from 1.7 times slower to 41 times faster |
| [noise-blood](../../../../../noise-blood) (compiled) | Perlin and simplex noise | Simplex noise in 2D for 1,000 points, one call each | 0.115 | 1.97 | from 17 times slower to 2.2 times faster |
| [opensimplex-blood](../../../../../opensimplex-blood) | Smooth noise for terrain and textures | 500 points in 2D, one call each | 10.9 | 0.572 | 19 to 322 times faster |
| [pixelmatch-blood](../../../../../pixelmatch-blood) | Compare two screenshots and mark the differences | Compare 100 x 80 pixels, 5% changed, and draw the result | 16.6 | 0.742 | from about the same to 247 times faster |
| [pypng-blood](../../../../../pypng-blood) | Read PNG files without Pillow | Read 128 x 96 pixels with alpha | 8.29 | 0.213 | 1.8 to 39 times faster |
| [python-barcode-blood](../../../../../python-barcode-blood) | EAN, Code 39 and Code 128 barcodes | 200 EAN-13 codes | 1.7 | 0.854 | from 1.2 times slower to 6.1 times faster |
| [qrcode-blood](../../../../../qrcode-blood) | QR codes | A link of 50 characters | 4.23 | 0.177 | 9.7 to 24 times faster |
| [svg.path-blood](../../../../../svg.path-blood) | Reading, writing and measuring the paths of SVG images | Read 20 icons | 1.85 | 0.655 | from 2.1 times slower to 19 times faster |
| [webcolors-blood](../../../../../webcolors-blood) | Colour names and values for the web | Look up 1,000 names, one call each | 1.87 | 1.67 | from 3.0 times slower to 3.6 times faster |

"Compiled" means that the original already uses compiled code.
