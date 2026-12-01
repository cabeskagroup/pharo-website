# Lanka Auto Mart, Eravur — website

A website for showing customers the second-hand three wheelers for sale at Lanka Auto Mart, Eravur. English with Tamil subtitles, GSAP animation, and a page for every vehicle that can be shared on WhatsApp or Facebook.

**Live (preview):** https://cabeskagroup.github.io/pharo-website/lanka-auto-mart/

## Pages

| Page | What's on it |
| --- | --- |
| `index.html` | Hero, quick search, featured stock, why buy here, how it works, leasing calculator, sell/exchange, map |
| `stock.html` | Every three wheeler, with search, brand, budget, year and engine filters, and sorting |
| `vehicles/lam-101.html` … | One page per vehicle: price, specs, highlights, WhatsApp "Is it available?", leasing estimate, similar vehicles |
| `sell.html` | Sell or exchange form (sends a WhatsApp message) |
| `leasing.html` | Monthly payment calculator and the documents usually needed |
| `contact.html` | Call, WhatsApp, map and a message form |

## Updating the stock

All the vehicles are in **`src/stock.csv`** (open it in Excel or Google Sheets, or edit it on GitHub). One row per three wheeler:

| Column | Example | Notes |
| --- | --- | --- |
| `id` | `LAM-111` | Unique. Also the page address: `vehicles/lam-111.html` |
| `status` | `available` | `available`, `reserved` or `sold` |
| `featured` | `yes` | Shown on the home page (up to six) |
| `brand`, `model` | `Bajaj`, `RE 4-Stroke` | |
| `year`, `registered` | `2018`, `2018` | Numbers only |
| `engine` | `4-stroke petrol` | Free text. Include "2-stroke" or "4-stroke" for the engine filter |
| `mileage_km`, `owners` | `48500`, `1` | Numbers only, no commas |
| `colour` | `Blue` | Also colours the drawing when there are no photos |
| `price_lkr` | `1850000` | Rupees, numbers only |
| `photos` | `lam-111-1.jpg;lam-111-2.jpg` | Put the files in `assets/img/stock/`. Separate with `;`. The first is the main photo |
| `highlights` | `Single owner;New tyres` | Separate with `;` |
| `notes` | | Optional longer description |

Sold vehicles stay on the site marked **Sold** (hidden unless "Show sold" is ticked). Delete the row to remove a vehicle completely.

## Business details

Phone, WhatsApp, email and address are in **`src/site.json`**:

- `phone`: shown on the site, e.g. `"+94 77 123 4567"`.
- `whatsapp`: digits only with the country code, e.g. `"94771234567"`. Every WhatsApp button uses it. Until it's set, WhatsApp opens and lets the customer choose who to send to.
- `map_query`: what the map searches for. Use the shop's name or exact address once it's on Google Maps.

## Building

```sh
cd lanka-auto-mart
python3 tools/build.py      # regenerates the pages and vehicles/ from src/
```

No dependencies are needed. The GitHub deploy runs the same build, so changing `src/stock.csv` or `src/site.json` on GitHub and committing to `main` updates the live site. Don't edit the generated `*.html` files directly.

## What's real and what's a placeholder

- **Placeholders:** the ten vehicles in `src/stock.csv` are samples; the phone number shows `+94 XX XXX XXXX` until `site.json` is filled in; the map shows Eravur town.
- **Drawings:** each vehicle without photos gets a drawing of a three wheeler in its colour. Add real photos for the best results.
- **Please confirm:** the services the site mentions (test drives, help with leasing, transfer paperwork, exchange), and the typical leasing documents and 15% flat rate used as the calculator's default.

## Before going live

- Fill in `src/site.json`, replace the sample stock and add photos.
- Remove `<meta name="robots" content="noindex, nofollow">` from `src/partials/layout.html`.
- To give it its own address, copy this folder into its own repository (it is self-contained) and connect a domain.

## Credits

Fonts: Bricolage Grotesque, Inter and Noto Sans Tamil (SIL Open Font License, `assets/fonts/`). Animation: GSAP (`assets/vendor/gsap/`).
