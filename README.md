# upright.chrispecmusic.com

Sales page for the **Upright Bass** (Decent Sampler + SFZ, $9).
Plain static files for GitHub Pages: no build step. Separate from the main chrispecmusic.com site.

```
index.html          the page
css/style.css       all styling (panel colours: #151415 / #F4F0E8 / #E8DCC4, Archivo)
js/config.js        BUY_URL: the store link (the only thing to edit when the store is ready)
js/main.js          Buy buttons, the demo players, and play buttons on the MIDI cards
assets/audio/       demo MP3s (trimmed, short fades, ~-17.5 LUFS)
assets/midi/        example bass-line MIDI in seven styles + a zip of all of them
tools/make_midi.py  writes assets/midi/ (python tools/make_midi.py, no packages needed)
assets/img/         screenshot, panel art, bass cutout, logo, og-image.jpg (1200x630), icons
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
BUY_URL: "https://payhip.com/b/XXXX",   // the Payhip product link
```

- Empty (as now): every Buy button says **Coming soon** and is disabled, so nothing links anywhere broken.
- Set to an `https://` link: every Buy button (header, hero, the $9 box) reads **Buy for $9** and opens that link.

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

- **License wording is a DRAFT.** The FAQ currently says: use it royalty-free in your own music, including commercial releases; don't resell or redistribute the samples. Confirm or change it in `index.html` (FAQ, "Can I use it on my releases?").
- **Four-mic setup (Dec 2026).** The page now describes four mics (LDC, two SDCs, dynamic; no DI) and 4 dynamic layers with 5 round robins per note. The mic spots on the Mics picture are approximate: move the numbered dots in `index.html` (percent positions) if the placement changes. The walking-line demo, the style demos in `assets/audio/midi/` (re-render with `tools/render_demos.py`), the plugin screenshot and `assets/img/mics-panel.*` (no longer used) still come from the old three-source recording.
- **Re-shoot the plugin screenshot.** `assets/img/plugin-screenshot.(webp|png)` was taken with slightly older art and doesn't show the new **Strings** toggle. Take a fresh Decent Sampler screenshot of just the plugin (no window title bar) at about 1240 px wide, then:
  ```
  magick new.png -strip assets/img/plugin-screenshot.png
  magick new.png -quality 92 assets/img/plugin-screenshot.webp
  ```
  If the size changes, update `width`/`height` on that `<img>` in `index.html`.
- **Set up the Payhip product** (free plan), make the $9 product with the zip, and paste the link into `js/config.js`.
- Read through the copy once. It's written neutrally now: the product is "Upright Bass" and the name only shows in the header logo, the footer and the plugin screenshot.
- **Example MIDI audio** lives in `assets/audio/midi/<slug>.mp3`, one per MIDI file, rendered from the instrument's SFZ with its default knob settings by `tools/render_demos.py`. To re-render after changing the MIDI or the samples:
  ```
  python tools/render_demos.py "path/to/Chris Pecoraro Upright Bass.sfz" renders
  ```
  then level each WAV to about -17.5 LUFS and encode to 192 kbps MP3 (ffmpeg `loudnorm` to measure, `volume` + `alimiter`, a 0.4 s fade out). Each card's `data-src` points at its MP3. All audio is off until the re-recording (see below).
- `assets/audio/open-vs-closed.mp3` is no longer on the page (the open/stopped strings switch is now one line in the features). Delete it if you don't want it back.

## Slots waiting for files

These are already in the page and stay hidden or download-only until their file exists. Drop the file in, set the attribute, done.

| What | File | Where in `index.html` |
|---|---|---|
| Mic comparison clip (same 8 bars: each of the four mics alone, then all four) | `assets/audio/mic-comparison.mp3` | the `player--compact` in the Mics section: set `data-src` |
| Specs still unknown | bit depth, sample rate, download size, DAWs tested | the commented lines in the Specs list |

A player without `data-peaks` works out its waveform from the audio, so new clips need no extra step.
Keep demos under 40 seconds and near the walking line's loudness (about -17.5 LUFS).

Photos (bass with mics for the hero, hands on strings, each mic, the room) and the 75-second video need page changes when they arrive; there are no slots for them yet.

## Audio is switched off (Dec 2026)

Every player (the walking line, the mic comparison and the seven style play buttons) is hidden until the bass is re-recorded: `SHOW_AUDIO: false` in `js/config.js`. The MP3s stay in `assets/audio/`. To turn audio back on after re-rendering:
1. `SHOW_AUDIO: true` in `js/config.js`.
2. In `index.html`, rename the first box title back to "Demos", put `<a href="#demos">Demos</a>` back in the nav, and say the lines can be heard in the "By style" intro.
