# Property Fear & Greed Index

A daily read on Australian property market sentiment, scored from the news that moves buyers and sellers and from weekend auction clearance rates. Live at https://fearandgreed.property

- `index.html` — the website
- `data.json` — the daily data feed (updated each weekday morning)
- `tools/build.py` — builds `index.html`, the state pages (`/nsw/`, `/vic/`, `/qld/` ...), `sitemap.xml`, `robots.txt` and the share image `og.png` from `data.json` and `tools/template.html`. Run `python3 -I tools/build.py .` after changing the data or the template. Edit `tools/template.html`, not the generated pages.

Created by KeBox. Your property dashboard.
