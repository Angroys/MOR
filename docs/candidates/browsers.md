# Browsers

A browser is mostly its engine. Rebuilding an engine is not realistic for this project; a small shell around the system WebKit, or work on an existing Rust engine, is.

[Back to the index](README.md) for the method and the meaning of each rating.

| App | Verdict | Feasibility | Expected gain |
| --- | --- | --- | --- |
| [Zen](#zen) | rebuild | large | small |
| [Firefox](#firefox) | contribute | not realistic | small |
| [Ladybird](#ladybird) | contribute | not realistic | none |
| [Blood Browser](#blood-browser) | contribute | not realistic | none |

## Zen

Firefox-based browser with vertical tabs, workspaces and split view.

- **Built with:** C++, JavaScript and CSS patches on top of Firefox (Gecko)
- **Licence:** MPL-2.0
- **Source available:** yes, [zen-browser/desktop](https://github.com/zen-browser/desktop)
- **Rust alternative:** no equivalent. [Servo](https://github.com/servo/servo) is a Rust engine, not a finished browser
- **Feasibility:** large
- **Expected gain:** small; the engine does most of the work and is already C++ and Rust. A WebKit shell can share the system engine, but this is unmeasured
- **Verdict:** rebuild. Only as an original shell with its own name on system WebKit. It would not run Firefox extensions and would render pages with a different engine. A full Rust rebuild including Gecko is not realistic. Copied Zen files stay under MPL-2.0.
- **In this repository:** started in [`apps/mor-browser`](../../apps/mor-browser)

## Firefox

General purpose browser.

- **Built with:** C++, JavaScript, Rust
- **Licence:** MPL-2.0 (the repository points to a licence page covering several licences)
- **Source available:** yes, [mozilla-firefox/firefox](https://github.com/mozilla-firefox/firefox)
- **Rust alternative:** [Servo](https://github.com/servo/servo) (MPL-2.0) is the active Rust engine
- **Feasibility:** not realistic
- **Expected gain:** small; speed-critical parts are already C++ and Rust
- **Verdict:** contribute. Contribute to Servo or to Firefox's own Rust components.

## Ladybird

Independent browser and engine, not based on Chromium, Gecko or WebKit.

- **Built with:** Rust 45%, C++ 16%, plus test HTML, by GitHub's count
- **Licence:** BSD-2-Clause
- **Source available:** yes, [LadybirdBrowser/ladybird](https://github.com/LadybirdBrowser/ladybird)
- **Rust alternative:** it already contains more Rust than C++
- **Feasibility:** not realistic
- **Expected gain:** none; the Rust work is happening upstream
- **Verdict:** contribute. Upstream is the right place for this work.

## Blood Browser

Headless browser with its own engine, made for scraping, automation and AI agents. It has no window to browse in, so it complements the browsers above and does not replace them.

- **Built with:** Blood, with no Chromium inside. GitHub does not count Blood code, so its language bar shows the JavaScript and Python around it
- **Licence:** MIT
- **Source available:** yes, [context-dot-dev/blood-browser](https://github.com/context-dot-dev/blood-browser)
- **Rust alternative:** not needed; it is already written in Blood
- **Feasibility:** not realistic to rebuild, and there is no reason to
- **Expected gain:** none from a rebuild. Its authors measured 29 MB against 1,011 MB for headless Chromium when crawling 933 pages, and say the gap shrinks on heavy sites. We have not checked these numbers
- **Verdict:** contribute. Use it or help it. It works with Playwright, Puppeteer, Selenium and MCP, runs on Apple silicon Macs, Linux and Windows, and is a large example of Blood code to learn from.
