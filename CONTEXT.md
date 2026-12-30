# theses-maroc — AI Context File
_Last synced: 2026-12-30 @ d63d52e_

## 1. What This Is (Plain English)
- **In one sentence:** the public website and daily auto-updater for Moroccan medical theses — it publishes a searchable archive of ~31,000 theses (Marrakech, Rabat, Fès), an interactive Marrakech (FMPM) search + stats dashboard, and the public FMPM browser userscripts.
- **Why it exists:** faculty thesis catalogues are slow, scattered, and have no search or charts; the private research repo (`achma-learning/these`) can't serve public GitHub Pages or Greasy Fork sync URLs. This public repo keeps FMPM data classified and up to date automatically every day.
- **Who uses it:** public (Moroccan medical/pharmacy students, residents, supervisors) via GitHub Pages (`https://achma-learning.github.io/theses-maroc/`) and the userscripts (`v3-ultra.user.js` + Greasy Fork `#600588`). Treat data accuracy carefully and always mark guessed specialties as guesses.
- **Vibe:** production-adjacent static site + autonomous GitHub Actions data pipeline. Zero frontend build step.

## 2. How To Run It
- **Setup once:** `git clone https://github.com/achma-learning/theses-maroc && pip install -r pipeline/scripts/requirements.txt` (Python 3.12; for local PDF cover OCR also install `poppler-utils tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara`).
- **Run dev (preview all static pages):** `python3 -m http.server` at repo root → open `http://localhost:8000/` (multi-faculty search), `/these2/` (FMPM search), `/these2/dashboard.html` (FMPM stats), `/visuals/` (charts).
- **Run daily pipeline locally:**
  - `python3 pipeline/scripts/update_theses.py --json these2/data/theses.json` (checks `wd.fmpm.uca.ma` + OPAC; `--no-opac` skips OPAC, `--force-opac` forces OPAC on non-Mondays)
  - `python3 archive/specialites/classer_nouvelles.py --list` (or without `--list` to OCR + classify new theses)
  - `python3 pipeline/scripts/reclassify.py && python3 pipeline/scripts/build_charts.py` (offline reclassify + jury backfill + rebuild 10 light/dark PNGs + `stats.json`)
- **Run userscript tests:** `node userscripts/tests/run.js` (22 offline Chromium/Playwright tests; `--live` hits the real site).
- **Build / deploy:** automatic via GitHub Actions:
  - `.github/workflows/update-these2.yml` — daily 04:17 UTC: updates `these2/data/theses.json`, classifies new theses (`classer_nouvelles.py`), rebuilds charts, commits on change (or Mondays for `status.json`), triggers `pages.yml`, and runs schedule keep-alive.
  - `.github/workflows/pages.yml` — deploys `_site/` (`index.html`, `these2/`, `visuals/`, `archive/`, `userscripts/` minus `tests/`, `.zip`, `-backup.csv`, `.py`) to GitHub Pages.
  - `.github/workflows/userscripts.yml` — runs offline Playwright tests on PR/push to `userscripts/**` and live + PDF tests every Monday.
- **Required env vars:** none (`GITHUB_TOKEN` is provided automatically by GitHub Actions).

## 3. Tech Stack
- **Language + runtime:** Python `3.12` (pinned in CI), vanilla HTML/CSS/JS (ES6+, zero frameworks, zero frontend build), Node `22` (userscript Playwright tests).
- **Framework / key libraries (`pipeline/scripts/requirements.txt`):** `requests`, `beautifulsoup4`, `matplotlib`; system tools in CI when new theses appear: `poppler-utils` (`pdftotext`/`pdftoppm`), `tesseract-ocr` (`fra`, `ara`).
- **What kind of project:** static GitHub Pages site + autonomous Python ETL/classification pipeline + public mirror of `userscripts/`.
- **External services (read-only):** `https://wd.fmpm.uca.ma/biblio/theses/annee-htm/<YEAR>.htm` (official FMPM list + PDFs, no CORS), `https://lib.fmpm.uca.ma/lib/opac_css/` (PMB library OPAC), GitHub Pages & GitHub Actions. Downstream consumers: `achma-learning/these2.0` (pulls `archive/fmpm/theses-fmpm-specialites.csv` daily at 07:17 UTC) and Greasy Fork `#600588` (syncs `userscripts/v0.1-diagrams.js`).

## 4. Code Map (The Important Files Only)
- `index.html` — root multi-faculty archive search (Marrakech, Rabat, Fès); auto-merges newer daily FMPM rows from `these2/data/theses.json` (`mergeLiveFmpm()`), normalizes specialty display names, sets dynamic current-year placeholder.
- `these2/index.html` & `these2/dashboard.html` + `these2/assets/{app,charts,dashboard}.js` — zero-dep FMPM search & interactive SVG dashboard reading `these2/data/theses.json`, `these2/data/status.json`, and `these2/stats/stats.json`.
- `pipeline/scripts/update_theses.py` — **pipeline entry point**: reads official year pages (dynamic header detection, HTTP 429/5xx retries, >50% per-year shrinkage guard, `official-export.csv` fallback), throttled OPAC enrichment (new years daily, incomplete recent years on Mondays/`--force-opac`), calls `classify_all()`, writes `theses.json` only on canonical diff.
- `pipeline/scripts/specialites.py` — 42 official FMPM specialties (`GROUPS`), pass 0 CSV facts + cover-page jury backfill (`load_cover_jury()`), library split (`split_catalogue`), rapporteur history, and Naive Bayes fallback (`TITLE_THRESHOLD = 0.9`).
- `pipeline/scripts/reclassify.py` & `build_charts.py` — offline re-classification (also updates `status.json`) and deterministic 10-chart light/dark matplotlib generator (`stats.json` + PNGs).
- `archive/specialites/classer_nouvelles.py` & `archive/fmpm/methode/fetch_page1.py` — daily cover-page PDF Range downloader + OCR + barycentre voter for new theses; skips no-op writes when a retried 404 PDF stays unread.
- `archive/fmpm/theses-fmpm-{2006-2026,page-de-garde,specialites}.csv` — 4,018 public FMPM rows (no `These2.0` column).
- `userscripts/` — public mirror of `achma-learning/these/userscripts/`, including `v3-ultra.user.js` (`v3.0.0`, raw auto-update target), `v2-ultra.js`, `v0.1-diagrams.js` (Greasy Fork `#600588` sync target), `v0-stable.js` (`1.2.2`), `archive/`, and `tests/run.js`.
- `pipeline/CONTEXT-these2.md` — legacy sub-context file superseded by this root `CONTEXT.md`.

## 5. Rules For Editing This Code
- **Keep pipeline scripts identical to `these2.0/vercel-page/scripts/`:** `update_theses.py`, `specialites.py`, `reclassify.py`, `build_charts.py` auto-detect repo layout (`json/` vs `these2/data/`) so one identical codebase runs in both repos.
- **Keep `userscripts/` identical to `achma-learning/these/userscripts/`** and `archive/fmpm/methode/fmpm-recherche.user.js` identical to `userscripts/v0-stable.js`. Never move or delete `userscripts/v0.1-diagrams.js` (Greasy Fork `#600588`).
- **Never publish unofficial `These2.0` scraped columns or student birth dates/places** in public CSVs.
- **Never overwrite library `category` in `theses.json`**; official classification goes in `specialite` / `groupe` / `specialiteSource`. Always flag guesses (`probable`, `à vérifier`, `rapporteur`, `titre`).
- **Keep pipeline output deterministic** (`sort_keys=True` diffing, `metadata={"Software": None}` on matplotlib PNGs) so quiet days produce zero git diffs.
- **Be polite to faculty servers:** `PAUSE_S = 1.0`, OPAC page size 100, sequential requests only, HTTP 429/5xx backoff.
- **Never hand-edit `theses-fmpm-specialites.csv` here** (daily additions come from `classer_nouvelles.py`; full re-votes and manual overrides happen in `achma-learning/these`).

## 6. Fragile Bits & Landmines
- **GitHub 60-day schedule kill-switch:** public repos disable cron workflows after 60 idle days. Keep BOTH the Monday `status.json` commit AND `if: always() && github.event_name == 'schedule'` on the `Keep the schedule alive` step (`actions: write`).
- **Runner pinned to `ubuntu-24.04`:** do not switch blindly to `ubuntu-latest`; `pages.yml` uses `actions/upload-pages-artifact@v4` + `deploy-pages@v4`, and `update-these2.yml` triggers `pages.yml` explicitly via `gh workflow run` because `GITHUB_TOKEN` pushes don't trigger downstream workflows.
- **CSV specialty spellings vs display names:** `theses-fmpm-specialites.csv` retains raw official PDF spellings (`"Spécialités de Biologie"`, `"Anesthésie- Réanimation"`) for compatibility with `classer_fmpm.py` and Greasy Fork `v0.1-diagrams.js`; consumers (`specialites.py`, `v3-ultra.user.js`, `index.html`) normalize them at read time.
- **Reused thesis numbers (`2025-214`, `2026-26/36/63`):** keyed by `(year, ord, author_key)` when multiple authors share a number; never collapse them.
- **`.gitattributes` preserves raw bytes in `userscripts/tests/fixtures/**`:** line-ending normalization breaks byte-exact encoding tests.
- **Skip on cleanup passes:** `userscripts/archive/`, `userscripts/v0.1-diagrams.js`, `userscripts/v2-ultra.js`, `archive/*/methode/`, `pipeline/CONTEXT-these2.md` (historical reference).

## 7. Current State
- **Last shipped (2026-12-30, branch `autonomous-v3` @ `d63d52e`):** mirrored `v3-ultra.user.js` (`v3.0.0`) + `userscripts/archive/` + `v0-stable.js` `1.2.2`; fixed daily false revote commits on 404 PDFs (`2015-158`) in `classer_nouvelles.py`; added HTTP 429/5xx retries, dynamic column detection, >50% shrinkage guard, truncated title completion, and Monday OPAC throttling to `update_theses.py` & `fetch_page1.py`; added cover-page jury backfill in `specialites.py` (3,996/4,018 theses now have `rapporteur`, 3,995 have `president`), `status.json` sync in `reclassify.py`, live JSON merge + dynamic year placeholder in `index.html`; upgraded `pages.yml` to `upload-pages-artifact@v4` and hardened `if: always()` keep-alives; rebuilt all 10 light/dark charts.
- **Working on now:** updating root `CONTEXT.md`, `CHANGELOG.md`, and `README.md` on `autonomous-v3`.
- **Next up:**
  1. Push `autonomous-v3` and merge to `main` so GitHub Pages and `v3-ultra.user.js` auto-updates go live.
  2. Monitor Monday `userscripts.yml` live run and daily `update-these2.yml` run for zero false commits.
  3. Refresh FMPDF (Fès) archive with userscript v1.1 when ready.

## 8. Update Protocol (Verbatim)
> **For the AI Assistant:** When asked to "Update CONTEXT.md":
> 1. Re-run Phase 0 — check for new or changed `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` / `.github/` files, merge what's new, and re-run Phase 3 so each of them still points to `CONTEXT.md`.
> 2. Re-scan the tree, manifests, and `.github/workflows/` for drift.
> 3. Read our recent conversation for new decisions, fragile bits discovered, or shifted goals.
> 4. Refresh the `_Last synced_` line with today's date and current commit SHA.
> 5. Rewrite — do not append. One clean source of truth. Preserve still-true content, revise the rest.
> 6. Keep §1 and §2 in plain English. Keep the file under ~200 lines.
