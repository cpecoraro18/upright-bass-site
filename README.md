# upright.chrispecmusic.com

Sales page for the **Upright Bass** (Decent Sampler + SFZ, plus a separate Kontakt zip for full Kontakt 7.10.6+).
Plain static files for GitHub Pages: no build step. Separate from the main chrispecmusic.com site.

```
index.html          the page
legal.html          license, refunds, privacy, contact (keep the license the same as the download and Payhip)
css/style.css       all styling (panel colours: #151415 / #F4F0E8 / #E8DCC4, Archivo)
js/config.js        BUY_URL: the store link (the only thing to edit when the store is ready)
js/main.js          Buy buttons, the demo players, and play buttons on the MIDI cards
assets/fonts/       Archivo, served from here instead of Google Fonts (privacy); OFL license
assets/audio/       demo MP3s (trimmed, short fades, ~-17.5 LUFS)
assets/midi/        example bass-line MIDI in eight styles + a zip of all of them
tools/make_midi.py  writes assets/midi/ (python tools/make_midi.py, no packages needed)
assets/img/         screenshot, panel art, bass cutout, logo, og-image-v3.jpg (1200x630), icons
CNAME               upright.chrispecmusic.com
.nojekyll           tells GitHub Pages to serve the files as-is
```

## Preview locally

```
cd C:\Users\cpeco\Documents\Chris\Code\upright-bass-site
python -m http.server 8000
```
Open http://localhost:8000. (Use the server, not a double-clicked file, so the audio and fonts load the same way they will online.)

## The Buy button (store link)

Open `js/config.js` and paste the checkout link between the quotes:

```js
BUY_URL: "https://payhip.com/buy?link=XXXX",   // Payhip direct checkout link (product code from https://payhip.com/b/XXXX)
```

- Empty (as now): every Buy button says **Coming soon** and is disabled, so nothing links anywhere broken.
- Set to an `https://` link: every Buy button (header, hero, the closing box) reads **Buy for** + `PRICE` and opens that link. `PRICE` in `js/config.js` is the only place the price appears on the site (not in the page text, metadata, link-preview image or video), so a price change is that one line plus Payhip.

No store embed scripts are on the page; a plain product link works.

## Publish on GitHub Pages

1. Create a new public repo on GitHub (e.g. `cpecoraro18/upright-bass-site`) and push this folder to its `main` branch.
2. Repo **Settings > Pages**: Source = *Deploy from a branch*, Branch = `main`, folder `/ (root)`. Save.
3. Same page, **Custom domain**: `upright.chrispecmusic.com` (the `CNAME` file already says this). Save.
4. Add the DNS record below, wait for GitHub's DNS check to go green (minutes, sometimes up to an hour or so), then tick **Enforce HTTPS** (it can take a little while for the certificate before the box can be ticked).
5. Optional but good: in GitHub **Settings (your account) > Pages**, add and verify `chrispecmusic.com` as a verified domain so nobody else can claim the subdomain.

## DNS record

`chrispecmusic.com` uses Namecheap DNS (nameservers `dns1/dns2.registrar-servers.com`), so this goes in
**Namecheap > Domain List > chrispecmusic.com > Manage > Advanced DNS > Add new record**:

| Type  | Host      | Value                  | TTL       |
|-------|-----------|------------------------|-----------|
| CNAME | `upright` | `cpecoraro18.github.io` | Automatic |

Only add this one record. Don't touch the existing records for the main site (`@`, `www`, mail, etc.).
Check it with `nslookup upright.chrispecmusic.com`: it should answer with `cpecoraro18.github.io`.

## Still to do (Chris)

- **Legal page.** The privacy section says the site has no cookies, analytics, forms or third-party requests. If you add any of those, update `legal.html` first.
- **Four-mic version (Dec 2026).** The page describes the finished four-mic instrument (Upright Bass 2): LDC, SDC Attack, SDC Neck and dynamic; 28 notes sampled E1 to G3, playable C1 to C4; 4 dynamic layers; up to 5 round robins (a few notes have 3 or 4); ghost notes on D4, E4, F4, G4; hits on A4 (string snap), B4 (palm slap), C5 (low body thump), D5 (high body tap); string stops on note release with a Noise knob (default 40); 24-bit / 48 kHz FLAC, about 900 MB. The mic spots on the Mics picture follow Chris's description of the session: move the numbered dots in `index.html` (percent positions) if that changes.
- **Plugin screenshot.** `assets/img/plugin-screenshot.(webp|png)` is assembled at 2x from the panel's own images (background, faders, knobs, lamps at their default values) and cropped to the part Decent Sampler shows between its header and keyboard. Decent Sampler counts control positions from below its 51 px header, so the controls are drawn 51 px lower than the preset's y values. Swap in a real Decent Sampler capture whenever you like (about 1600 px wide, no window title bar) and update `width`/`height` on that `<img>` if the size changes.
- **Set up the Payhip product** (free plan), make the product with the zip, and paste the link into `js/config.js`.
- Read through the copy once. It's written neutrally now: the product is "Upright Bass" and the name only shows in the header logo, the footer and the plugin screenshot.
- **Example MIDI audio** lives in `assets/audio/midi/<slug>.mp3`, one per MIDI file, rendered from the instrument's SFZ with its default knob settings by `tools/render_demos.py`. To re-render after changing the MIDI or the samples:
  ```
  python tools/render_demos.py "path/to/Upright Bass 2/Upright Bass.sfz" renders
  ```
  It also renders `tools/walking-line.mid` to `walking-line.wav` for the Solo, dry player. That file is the exact walking-line take Chris picked in Dec 2026, so `tools/make_midi.py` leaves it alone; `make_midi.py` writes the eight downloads, each run through `loosen()` (slow timing drift, 12 ms behind the beat, smooth phrase-shaped velocities, varied lengths, ghost notes on the jazz lines) with settings per style in `LINES`. The demos are rendered from Upright Bass 7 (Dec 27, 2026: Upright Bass 4's sound plus the hits and string stops, Noise at its default 40); the renderer plays one-shot hits and stops to their end and the stops on note release; the renderer follows `amp_velcurve_N`, per-region `amp_veltrack` and any EQ band that isn't at 0 dB. Then level each WAV to about -17.5 LUFS and encode to 192 kbps MP3 (two-pass ffmpeg `loudnorm`, linear, true peak -1.5 dB, a 1.5 s fade out). Each card's `data-src` points at its MP3; the walking line is `assets/audio/walking-line.mp3`.
- `assets/audio/open-vs-closed.mp3` is no longer on the page (the open/stopped strings switch is now one line in the features). Delete it if you don't want it back.

## Slots waiting for files

These are already in the page and stay hidden or download-only until their file exists. Drop the file in, set the attribute, done.

| What | File | Where in `index.html` |
|---|---|---|
| Mic comparison clip (same 8 bars: each of the four mics alone, then all four) | `assets/audio/mic-comparison.mp3` | the `player--compact` in the Mics section: set `data-src` |
| Specs still unknown | DAWs and systems tested | the commented line in the Specs list |

A player without `data-peaks` works out its waveform from the audio, so new clips need no extra step.
Keep demos under 40 seconds and near the walking line's loudness (about -17.5 LUFS).

Photos (bass with mics for the hero, hands on strings, each mic, the room) need page changes when they arrive; there are no slots for them yet.

The demo video is `assets/video/upright-bass-demo-v11.mp4` (1920x1080 H.264/AAC with faststart, about 11.5 MB, 2:06; its styles each use two or three mics, named on screen, and a backing band joins each one, labelled on screen as not included) and its poster `assets/video/upright-bass-demo-poster.jpg`, in the Video section above the demos. It loads only when played (`preload="none"`), never autoplays, and starts at 67 % volume (set in `js/main.js`) because it is mixed louder than the audio demos. To replace it, give the new video a new file name and update `index.html`, so browsers do not keep playing a cached copy. Encode its audio with libfdk_aac at 320 kbps: ffmpeg's built-in AAC encoder adds audible-range noise on this bass.

## Audio switch

`SHOW_AUDIO` in `js/config.js` shows or hides every player (the walking line, the mic comparison and the eight style play buttons). It is `true`: the demos were re-rendered from the four-mic instrument in Dec 2026. To hide them again, set it to `false`, rename the first box title to "Example MIDI", drop `<a href="#demos">Demos</a>` from the nav, and take "Press play to hear one" out of the "By style" intro.

