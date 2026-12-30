# theses-maroc

### my friend project : https://these-maker.vercel.app/

> Public search engine, interactive stats dashboard, and self-updating browser userscripts for ~31,000 Moroccan medical theses (Marrakech, Rabat, Fès), refreshed daily for Marrakech (FMPM).

**Quick start:** 1. open [achma-learning.github.io/theses-maroc](https://achma-learning.github.io/theses-maroc/) (or clone & run `python3 -m http.server`) · 2. install [`v3-ultra.user.js`](https://raw.githubusercontent.com/achma-learning/theses-maroc/main/userscripts/v3-ultra.user.js) in Tampermonkey/Violentmonkey · 3. search any topic, specialty, or supervisor across all years.

![FMPM live userscript charts in the catalogue footer](./userscripts/captures/v0.1-diagrams.png)

## What it is

Checking whether a medical thesis topic has already been defended in Morocco usually means digging through separate, slow faculty websites. This public repo publishes a zero-dependency GitHub Pages site (`index.html` for all 4 faculty lists, `these2/` for the interactive Marrakech search and stats dashboard) plus a daily GitHub Actions pipeline that reads newly published FMPM theses, OCRs their PDF cover pages, classifies them into FMPM's 42 official specialties, and keeps the public userscripts and [`achma-learning/these2.0`](https://github.com/achma-learning/these2.0) in sync.

The one weird thing: the entire frontend is plain HTML/CSS/JS with zero build step, and every guessed specialty is explicitly flagged with `?` so you never confuse a guess with an official faculty label.

## Install & run

**Use online (no install):**
- Multi-faculty search: <https://achma-learning.github.io/theses-maroc/>
- Marrakech (FMPM) search & stats: <https://achma-learning.github.io/theses-maroc/these2/> · [`dashboard.html`](https://achma-learning.github.io/theses-maroc/these2/dashboard.html)

**Install the FMPM live userscript (Tampermonkey / Violentmonkey):**
- **Recommended (auto-updates):** [Install `v3-ultra.user.js` (v3.0.0)](https://raw.githubusercontent.com/achma-learning/theses-maroc/main/userscripts/v3-ultra.user.js)
- **Greasy Fork (`v0.1-diagrams`):** [Greasy Fork #600588](https://greasyfork.org/scripts/600588) (synced from `userscripts/v0.1-diagrams.js`)

**Run locally (Python 3.12+ for pipeline, Node 22+ for userscript tests):**

```bash
git clone https://github.com/achma-learning/theses-maroc.git
cd theses-maroc
python3 -m http.server                              # preview at http://localhost:8000/

pip install -r pipeline/scripts/requirements.txt
python3 pipeline/scripts/update_theses.py           # refresh these2/data/theses.json
python3 pipeline/scripts/build_charts.py            # rebuild these2/stats/ PNGs + stats.json
node userscripts/tests/run.js                       # 22 offline Playwright userscript tests
```

No environment variables are required.

## Usage

Open `http://localhost:8000/`, press `/` to focus search, and try:

```text
diabete spe:"endocrinologie" annee:2022-2026
```

Click any supervisor name, specialty, or year bar to filter in place, open **🗂 Fiche** for a shareable link (`#fiche=fmpm-2024-5`), or click **Exporter CSV** for your literature review. On the official FMPM site (`https://wd.fmpm.uca.ma/biblio/theses/Accueil.html`), `v3-ultra.user.js` injects the same live search (including rapporteurs), a 2006→current-year ribbon, interactive charts, and a bottom-left navigation dock on thesis PDFs.

## What's new

- **2026-12-30** — shipped self-updating `v3-ultra.user.js` (`v3.0.0`), fixed daily false revote commits on 404 PDFs, backfilled 520 cover-page jurys (`3,996/4,018` theses now have `rapporteur`), hardened HTTP retries and workflow keep-alives, and made `index.html` auto-merge live FMPM theses. [Full changelog →](./CHANGELOG.md)

## Why I built this

I needed a public, always-up-to-date place where Moroccan medical students can search past theses and see specialty trends without hitting broken faculty pages or running Python scripts themselves. Hosting the static pages, daily OCR classifier, and public userscript mirror together means everything stays current on its own.

## See also

- [`CONTEXT.md`](./CONTEXT.md) — for AI assistants joining the project
- [`CHANGELOG.md`](./CHANGELOG.md) — what shipped when
- [`archive/sources-theses-maroc.md`](./archive/sources-theses-maroc.md) — sources, methodology, and known gaps
- [`userscripts/README.md`](./userscripts/README.md) — all userscript versions, archive, and tests
