# nexxusdrako.au

The Nexxus Drako Multimedia website ([nexxusdrako.au](https://nexxusdrako.au/)), hosted on Cloudflare Workers (static assets).

Plain static HTML and CSS with no build step. Styling follows the Nexxus Drako Multimedia design system: the colour, type, spacing and radius tokens and the `nd-*` component classes live in `assets/css/site.css`, and the brand icon set is the sprite in `assets/icons.svg`. Headings use Orbitron and body text Exo 2 (both from Google Fonts); code uses the design system's `mono` stack (Iosevka Term Slab, Nerd Font build first), which only renders where it's installed locally and otherwise falls back to the system monospace.

- `index.html`: home
- `about/system/`: the system members' profiles
- `games/`, `board-games/`: games, mods and tools; board game designs
- `privacy/`, `music-licensing/`: policy pages
- `404.html`: not-found page
- `assets/brand/`: logo, avatar ring and low-poly pattern from the design system
- `assets/img/`: project and flag images

Google Analytics runs in Consent Mode v2 (advanced): storage is denied by default and granted only when the visitor accepts the cookie banner. `assets/js/consent.js` (included in every page's `<head>`) sets the defaults, loads gtag.js, shows the banner and stores the choice in localStorage. Any element with `data-cookie-settings` reopens the banner.

The footer year updates itself: `assets/js/footer-year.js` (also in every page's `<head>`) replaces the year in `data-footer-year` once a new year starts. The year typed in the HTML is only the fallback for visitors without JavaScript.

SEO lives in each page's `<head>` (there is no shared template, so keep the 8 indexable pages and `404.html` in step): title, description, canonical, Open Graph and Twitter tags, and one JSON-LD `@graph` (Person, Organization, WebSite, a page node and, on subpages, a `BreadcrumbList`; the homepage adds the albums, the Itavrnai Protocol `MusicGroup` and the games, and the games, board games and archive pages add an `ItemList`). Shared nodes use the same `@id` on every page and on the lc and kac subdomains, so keep them in step. `sitemap.xml` is hand-maintained, so add new pages to it and update `<lastmod>`. `robots.txt` allows all crawlers, AI training included, and `llms.txt` gives AI tools a short map of the site (update it when pages change).

The bios, names, pronouns and groups on `about/system/`, and the member list on `about/`, come from PluralKit, so edit them there. `.github/workflows/pluralkit-sync.yml` checks the public PluralKit API once a day and opens a pull request when something has changed. It can also be run by hand from the Actions tab. New members need a card, avatar and alt text added by hand first.

Paths are root-absolute, so preview locally from the repo root:

```bash
python -m http.server 8000
```

## AI usage disclosure

This project follows the [0RWX](https://0rwx.com/) framework at level **EXECUTE (AI:X)**, which 0RWX calls AI made. Claude, by Anthropic, did most of the making here: it ported the site from my old hand-made VIPsite site, hosted by VentraIP, and rebuilt it on my design system. Since then I've added features and copy, and I decide what goes in and what gets thrown out.

I'm not anti-AI, and I'm not pro-AI either. I'm pro choice: you get to decide what you're comfortable with, and this disclosure is here to help you do that. If generative AI really isn't your thing, that's fair, and this project probably isn't for you. And if you're bringing far-right politics along, this isn't the place for you either.

The AI:X badge in `assets/img/0rwx-ai-x-dark.svg` is 0RWX's official artwork, released into the public domain (CC0) by [Namtao Productions](https://www.namtao.com/).
