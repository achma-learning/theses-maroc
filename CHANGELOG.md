# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project does **not** follow Semantic Versioning as a whole: it hosts a static site, a daily Python pipeline, and mirrored browser userscripts (each userscript tracks its own `@version`).

**How to read this:**
- Newest first. Dates are commit dates. The whole history is here; search it (`Ctrl+F`) for an error message, a file name or a feature.
- `(a3f291)` is a short SHA — `git show a3f291` to see the diff.
- Entries explain symptom + cause, not just "fixed."
- Last known-good commit: search for `✅`. The first hit from the top is the newest version or change that was checked and worked.

---

## [Unreleased]
_Changes since the last dated section._

### Added
- `userscripts/v3-ultra.user.js` (`v3.0.0`): self-updating `.user.js` mirrored from `achma-learning/these`, with rapporteur search/filter, Top 15 Rapporteurs chart, normalized 42 specialty spellings, 2 h smart specialty cache refresh, and `userscripts/archive/` snapshots. ✅ verified `(d63d52e)`
- `pipeline/scripts/specialites.py`: cover-page jury backfill (`load_cover_jury()`) fills missing `president`, `rapporteur`, and `profs` in `these2/data/theses.json` from `theses-fmpm-specialites.csv` (`3,480` → `3,996` theses with rapporteur) + `(year, ord)` fallback for non-standard PDF links. ✅ verified `(d63d52e)`
- `index.html`: auto-merges newer daily FMPM theses from `these2/data/theses.json` (`mergeLiveFmpm()`), normalizes FMPM specialty display names, and sets a dynamic current-year placeholder. `(d63d52e)`

### Changed
- `pipeline/scripts/{update_theses,specialites,reclassify,build_charts}.py`: unified auto-detected paths with `these2.0/vercel-page/scripts/`; added dynamic table column detection, >50% per-year shrinkage guard, truncated title completion, and Monday-only OPAC re-checks for older incomplete years. ✅ verified `(d63d52e)`
- `.github/workflows/{pages,update-these2,userscripts}.yml`: upgraded `actions/upload-pages-artifact@v3` → `@v4` and changed keep-alive steps to `if: always() && github.event_name == 'schedule'`. `(d63d52e)`
- `archive/fmpm/theses-fmpm-2006-2026.csv`: synced the 5 theses added since Oct 2026 (`4,013` → `4,018` rows) and rebuilt all 10 light/dark charts in `these2/stats/`. ✅ verified `(d63d52e)`

### Fixed
- Daily bot commits rewrote `theses-fmpm-specialites.csv` every day with `revotée le YYYY-MM-DD` even when nothing changed — caused by `classer_nouvelles.py` treating still-404 retried PDFs (`2015-158`) as modified; now skips no-op writes. `(d63d52e)`
- Daily pipeline crashed on transient faculty HTTP 502 responses — caused by `update_theses.py:get()` and `fetch_page1.py:get()` not retrying HTTP `429/500/502/503/504`; exponential backoff added. `(d63d52e)`
- `these2/data/status.json` drifted stale after offline reclassifications — caused by `reclassify.py` writing `theses.json` without updating `status.json`; now updates both together. `(d63d52e)`
- `userscripts/v0-stable.js` (`1.2.2`) / `fmpm-recherche.user.js` pointed `@updateURL` to Greasy Fork `#600588` (`v0.1-diagrams`) — stale headers removed. ✅ verified `(d63d52e)`

---

## 2026-12-17 — autonomous daily classification
### Added
- `archive/specialites/classer_nouvelles.py` + `update-these2.yml`: daily OCR (`poppler-utils` + `tesseract-ocr` `fra`/`ara`) and barycentre voting for newly published FMPM theses, updating both public CSVs and `these2/data/theses.json`. `(47bf0b1)`

---

## 2026-10-21 — userscripts v2.0.2 & CI fix
### Changed
- Mirrored `userscripts/v2-ultra.js` (`2.0.1` → `2.0.2`) and `v0-stable.js` / `v0.1-diagrams.js` (`1.2.1`) from `achma-learning/these`, expanding offline Playwright suite to 19 tests. `(2cc7f21, f7445ce)`

### Fixed
- `userscripts.yml` CI failed metadata equality check — caused by `archive/fmpm/methode/fmpm-recherche.user.js` lagging behind `userscripts/v0-stable.js` `1.2.0`; resynced. `(0eb4e13)`

---

## 2026-10-18 — v2-ultra, userscripts CI, daily pipeline & barycentre v2
### Added
- `userscripts/v2-ultra.js` (`2.0.0`), `v0.x` (`1.2.0`), Playwright test suite, and `.github/workflows/userscripts.yml` (offline tests on PR/push, weekly live + PDF viewer tests). `(c1dbaf4)`
- `userscripts/` year-page navigation (`1.1.0`/`1.1.1`) and Greasy Fork `#600588` sync documentation (`v0.1-diagrams.js`). `(a1b0dab, aa84946, 9064cea, 902306e)`
- `index.html`: barycentre confidence %, clickable secondary specialty, and mass shares in thesis fiches. `(46ff621)`

### Changed
- Architectural: switched `update-these2.yml` to daily checks (`17 4 * * *`) with keep-alive API step, pinned runners to `ubuntu-24.04`, upgraded to Node 24 actions (`checkout@v5`, `setup-python@v6`). `(811ea7a, f8eab6f)`
- Updated FMPM classification to two-step barycentre (`93/113` ground truth) and shared-PDF ownership fixes (`pdf-partage.csv`); upgraded `v0.1-diagrams.js` to `0.2.0` (Principal/Fractionnel). `(7781151, d7fc093, 9e4f3a9, 902306e)`

### Fixed
- Byte-exact encoding tests failed on Linux CI — caused by Git LF normalization corrupting `userscripts/tests/fixtures/**`; fixed via `.gitattributes` `-text`. `(4ad0b0e)`
- Userscripts injected search bars onto full-text PDF pages (`annee-htm/FT/*`) — excluded in metadata and runtime guard. `(717d166)`
- Reused FMPM thesis numbers (`2025-214`, `2026-26/36/63`) overwrote each other in `theses.json` — keyed by `(year, ord, author_key)` when multiple authors share a number. `(811ea7a)`

---

## 2026-10-17 — These2.0 merge & cover-page classification
### Added
- Architectural: merged static `these2/` search + interactive SVG dashboard, `pipeline/scripts/`, `visuals/`, and `.github/workflows/update-these2.yml` into `theses-maroc`. `(2d096b2, 7b6222b, 3b1603e)`
- `pipeline/scripts/reclassify.py`, pass 0 cover-page classification (`specialites.py`), public CSVs without `These2.0` columns, and `index.html` `statut:` filter/facets. `(50e0567, 2e73f47, 3582cd4, e22ee4b)`
- FMPM 2006–2026 refresh (`4,013` theses), `fetch_page1.py`, and initial `userscripts/` (`v0`/`v0.1`). `(60c6582, 82b306d, a0ab075)`

---

## 2026-10-16 — specialties, Fès layer & FMPM userscript
### Added
- Official 42-specialty FMPM list (`archive/specialites/liste-specialites-fmpm-2024.pdf`), Fès rapporteurs/specialties CSV, and `index.html` facets, fiches, and clickable pivots. `(f3176c2, 4201612, dce6398)`
- Initial FMPM live-search userscript (`fmpm-recherche.user.js`) and `build_fmpm.py`. `(2d34d98)`

---

## 2026-10-13 — initial commit
### Added
- Project started: public GitHub Pages mirror of Moroccan medical thesis archives (`index.html`, `archive/{fmpm,fmpr,fmpdf}/`, `.github/workflows/pages.yml`). `(0630aaf)`

---

[Unreleased]: https://github.com/achma-learning/theses-maroc/compare/d63d52e...HEAD

---

## Update Protocol (Verbatim)
> **For the AI Assistant:** When asked to "Update CHANGELOG.md":
> 1. Quick mode (default): find the most recent SHA cited in the existing file. Full rebuild (only if I ask, or there's no file): start from the first commit.
> 2. Run `git log` and `git diff --stat` for everything since that SHA.
> 3. Apply the WIP Decoder — derive intent from diffs when commit messages are vague.
> 4. Group consecutive same-intent commits into single entries; split when intent changes.
> 5. Skip noise (lockfiles, formatter passes, typos, no-op commits).
> 6. Detect version bumps in manifests — if found, move the `[Unreleased]` entries into a `## [vX.Y.Z] — YYYY-MM-DD` section and add its link reference at the bottom.
> 7. Append new entries above existing ones. **Never rewrite past entries** except to fix factual errors or repair the Keep a Changelog shape (and note the correction inline).
> 8. Keep every past section, however old. Never trim, archive or delete history.
> 9. Keep every entry under 2 lines. The file itself has no length limit.
> 10. Add ✅ markers only for tagged versions and for changes I confirmed or a check passed. For "rescue", follow Rescue Mode.
> 11. Follow [Keep a Changelog](https://keepachangelog.com/en/): bucket order, ISO dates, link references, `[YANKED]`, deprecations and breaking changes always listed.
