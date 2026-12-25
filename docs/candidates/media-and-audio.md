# Media and audio

Codecs are already tuned C and assembly. The opportunities are in wrappers and small audio tools.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Spotify](#spotify) | contribute | large | big |
| [SoundSource](#soundsource) | rebuild | medium | small |
| [FFmpeg](#ffmpeg) | contribute | not realistic | none |
| [yt-dlp](#yt-dlp) | skip | not realistic | small |
| [IINA](#iina) | skip | medium | small |
| [OBS Studio](#obs-studio) | skip | not realistic | small |
| [HandBrake](#handbrake) | skip | large | none |
| [Audacity](#audacity) | skip | not realistic | small |

## Spotify

Music streaming.

- **Built with:** C++ with an embedded Chromium interface (CEF)
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** [spotifast](https://github.com/crmne/spotifast) (MIT), [Psst](https://github.com/jpochyla/psst) (MIT), [ncspot](https://github.com/hrkfdn/ncspot) (BSD-2-Clause), all unofficial
- **Feasibility:** large
- **Expected gain:** big; the bundled Chromium interface is removed
- **Verdict:** contribute. Spotify's [developer policy](https://developer.spotify.com/policy) needs written approval for apps that replace its core experience, limits streaming to Premium, and generally bars commercial streaming apps. Whether these clients comply is unverified.

## SoundSource

Per-app volume, effects and output routing.

- **Built with:** Swift and AppKit
- **Licence:** proprietary
- **Source available:** no
- **Rust alternative:** only tiny Rust experiments were found
- **Feasibility:** medium
- **Expected gain:** small; already native code
- **Verdict:** rebuild. An original per-app mixer on Core Audio process taps. The value is an open tool, not speed. Leave out audio effects at first.

## FFmpeg

Audio and video conversion.

- **Built with:** C and assembly
- **Licence:** LGPL-2.1-or-later, GPL with some options
- **Source available:** yes, [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg)
- **Rust alternative:** partial: [Symphonia](https://github.com/pdeljanov/Symphonia) (MPL-2.0, audio decoding), [rav1e](https://github.com/xiph/rav1e) (BSD-2-Clause, AV1 encoding)
- **Feasibility:** not realistic
- **Expected gain:** none; hot loops are hand-written assembly
- **Verdict:** contribute. Safer parsing is the real argument for Rust. Improve Symphonia instead.

## yt-dlp

Video and audio downloader.

- **Built with:** Python
- **Licence:** Unlicense
- **Source available:** yes, [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp)
- **Rust alternative:** most Rust apps found are front ends that call it, such as [yt-dlp-gui](https://github.com/imsyy/yt-dlp-gui) (MIT)
- **Feasibility:** not realistic
- **Expected gain:** small; downloads wait on the network; only start-up would improve
- **Verdict:** skip. Its value is constant updates to site extractors. Users must also follow each site's terms.

## IINA

Video player.

- **Built with:** Swift on mpv
- **Licence:** GPL-3.0
- **Source available:** yes, [iina/iina](https://github.com/iina/iina)
- **Rust alternative:** [flick](https://github.com/MohtashamMurshid/flick) (MIT, uses libmpv) is new
- **Feasibility:** medium
- **Expected gain:** small; mpv does the decoding either way
- **Verdict:** skip. Already a good native Mac app.

## OBS Studio

Recording and live streaming.

- **Built with:** C and C++, Qt
- **Licence:** GPL-2.0
- **Source available:** yes, [obsproject/obs-studio](https://github.com/obsproject/obs-studio)
- **Rust alternative:** [midulive](https://github.com/midudev/midulive) (GPL-3.0) is a narrow macOS streaming app
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** skip. Plugin ecosystem and hardware support are too large to repeat.

## HandBrake

Video transcoder.

- **Built with:** C with a native Mac interface
- **Licence:** GPL-2.0
- **Source available:** yes, [HandBrake/HandBrake](https://github.com/HandBrake/HandBrake)
- **Rust alternative:** [Av1an](https://github.com/rust-av/Av1an) (GPL-3.0) covers chunked command line encoding
- **Feasibility:** large
- **Expected gain:** none; the encoders do the work
- **Verdict:** skip. Same codecs, same speed.

## Audacity

Audio editor.

- **Built with:** C++
- **Licence:** GPL-3.0
- **Source available:** yes, [audacity/audacity](https://github.com/audacity/audacity)
- **Rust alternative:** none verified
- **Feasibility:** not realistic
- **Expected gain:** small; already native code
- **Verdict:** skip. Very large, with active development upstream.
