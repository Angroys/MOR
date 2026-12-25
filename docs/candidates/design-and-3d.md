# Design and 3D

Large programs with deep geometry and rendering code. Rust alternatives exist and need contributors.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Figma](#figma) | contribute | not realistic | moderate |
| [OpenSCAD](#openscad) | contribute | medium | small |
| [FreeCAD](#freecad) | contribute | not realistic | small |
| [Inkscape](#inkscape) | contribute | not realistic | small |
| [darktable](#darktable) | contribute | not realistic | small |
| [OrcaSlicer](#orcaslicer) | skip | not realistic | small |
| [draw.io Desktop](#drawio-desktop) | rebuild | medium | big |
| [ImageOptim](#imageoptim) | rebuild | small | small |

## Figma

Collaborative interface design.

- **Built with:** Electron around a web app
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [op-studio](https://github.com/ZSeven-W/op-studio) (MIT), [Graphite](https://github.com/GraphiteEditor/Graphite) (Apache-2.0)
- **Feasibility:** not realistic
- **Expected gain:** moderate; Figma's heavy work is already compiled for the web, so only the wrapper shrinks
- **Verdict:** contribute. Figma's [terms](https://www.figma.com/legal/tos/) bar reverse engineering. Help an open editor instead.

## OpenSCAD

3D modelling with code.

- **Built with:** C++, Qt
- **Licence:** GPL-2.0 with a linking exception
- **Source available:** yes, [openscad/openscad](https://github.com/openscad/openscad)
- **Rust alternative:** [neoscad](https://github.com/neoscad/neoscad) (GPL-2.0) aims for compatibility; [LuaCAD](https://github.com/ad-si/LuaCAD) (AGPL-3.0) uses Lua
- **Feasibility:** medium
- **Expected gain:** small; heavy geometry already runs in compiled libraries
- **Verdict:** contribute. NeoSCAD is young with one contributor, so help there counts.

## FreeCAD

Parametric 3D CAD.

- **Built with:** C++ and Python
- **Licence:** LGPL-2.1
- **Source available:** yes, [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD)
- **Rust alternative:** [truck](https://github.com/ricosjp/truck) (Apache-2.0) is a Rust CAD kernel. [fornjot](https://github.com/hannobraun/fornjot) is archived
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** contribute. A CAD kernel takes many years.

## Inkscape

Vector editor.

- **Built with:** C++, GTK
- **Licence:** GPL-2.0-or-later for most source, GPL-3.0-or-later for builds
- **Source available:** yes, on [GitLab](https://gitlab.com/inkscape/inkscape)
- **Rust alternative:** [Graphite](https://github.com/GraphiteEditor/Graphite) (Apache-2.0)
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** contribute. Graphite is the established Rust editor.

## darktable

Raw photo workflow.

- **Built with:** C
- **Licence:** GPL-3.0
- **Source available:** yes, [darktable-org/darktable](https://github.com/darktable-org/darktable)
- **Rust alternative:** [RapidRAW](https://github.com/CyberTimon/RapidRAW) (AGPL-3.0)
- **Feasibility:** not realistic
- **Expected gain:** small; already uses the graphics chip
- **Verdict:** contribute. RapidRAW is active.

## OrcaSlicer

3D print slicer.

- **Built with:** C++
- **Licence:** AGPL-3.0
- **Source available:** yes, [OrcaSlicer/OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer)
- **Rust alternative:** [GladiusSlicer](https://github.com/GladiusSlicer/GladiusSlicer) (LGPL-2.1), last push December 2024
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** skip. Printer profiles and tuning are the value.

## draw.io Desktop

Diagram editor.

- **Built with:** JavaScript, Electron 45
- **Licence:** GPL-3.0 as reported by GitHub
- **Source available:** yes, [jgraph/drawio-desktop](https://github.com/jgraph/drawio-desktop)
- **Rust alternative:** none verified
- **Feasibility:** medium
- **Expected gain:** big; Electron ships its own Chromium and Node.js with every app; a native or system WebKit window avoids both
- **Verdict:** rebuild. Realistic only as a thin window using system WebKit around the existing web editor. Check the licence and trademark rules first.

## ImageOptim

Shrinks image files.

- **Built with:** Objective-C
- **Licence:** GPL-2.0
- **Source available:** yes, [ImageOptim/ImageOptim](https://github.com/ImageOptim/ImageOptim)
- **Rust alternative:** [oxipng](https://github.com/oxipng/oxipng) (MIT) handles PNG
- **Feasibility:** small
- **Expected gain:** small; the compression tools are already native
- **Verdict:** rebuild. A drop window around oxipng and Rust JPEG and WebP libraries.
