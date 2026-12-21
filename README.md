# upright.chrispecmusic.com

Sales page for the **Chris Pecoraro Upright Bass** (Decent Sampler + SFZ, $5).
Plain static files for GitHub Pages: no build step. Separate from the main chrispecmusic.com site.

```
index.html          the page
css/style.css       all styling (panel colours: #151415 / #F4F0E8 / #E8DCC4, Archivo)
js/config.js        BUY_URL: the store link (the only thing to edit when the store is ready)
js/main.js          Buy buttons + the demo players
assets/audio/       demo MP3s (trimmed, short fades, ~-17.5 LUFS)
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
BUY_URL: "https://....gumroad.com/l/...",   // or the Lemon Squeezy checkout link
```

- Empty (as now): every Buy button says **Coming soon** and is disabled, so nothing links anywhere broken.
- Set to an `https://` link: every Buy button (header, hero, the $5 box) reads **Buy for $5** and opens that link.

No Gumroad/Lemon Squeezy embed scripts are on the page yet; a plain link works with both.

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
- **Re-shoot the plugin screenshot.** `assets/img/plugin-screenshot.(webp|png)` was taken with slightly older art and doesn't show the new **Strings** toggle. Take a fresh Decent Sampler screenshot of just the plugin (no window title bar) at about 1240 px wide, then:
  ```
  magick new.png -strip assets/img/plugin-screenshot.png
  magick new.png -quality 92 assets/img/plugin-screenshot.webp
  ```
  If the size changes, update `width`/`height` on that `<img>` in `index.html`.
- **Pick the store** (Gumroad or Lemon Squeezy), make the $5 product with the zip, and paste the link into `js/config.js`.
- Read through the copy once; it's written in your voice ("played and recorded by me").
