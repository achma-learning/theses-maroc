#!/usr/bin/env python3
"""Classe automatiquement les NOUVELLES thèses FMPM (job quotidien .github/workflows/update-these2.yml).

Une thèse est nouvelle quand la liste officielle du jour (these2/data/theses.json, écrite par
pipeline/scripts/update_theses.py) a un n° qu'archive/fmpm/theses-fmpm-specialites.csv n'a pas encore
(un n° donné à deux thèses : celle dont l'auteur manque). Pour chacune :
  1. page 1 de son PDF (archive/fmpm/methode/fetch_page1.py : HTTP Range, une requête à la fois) ;
  2. jury lu sur la page de garde (page_de_garde.cover_row : texte, sinon OCR tesseract fra / ara+fra)
     → ligne ajoutée à archive/fmpm/theses-fmpm-page-de-garde.csv ;
  3. même vote que pour les 4 013 thèses d'octobre (classer_fmpm.classify : barycentre rapporteur, président,
     catégorie de la bibliothèque, titre ; mêmes règles de statut) → ligne ajoutée à theses-fmpm-specialites.csv,
     marquée dans « Note » : « classée automatiquement le AAAA-MM-JJ ».
Les lignes déjà présentes ne sont jamais revotées, sauf une ligne automatique dont le PDF n'était pas encore
en ligne : sa page de garde est relue chaque jour pendant RETRY_DAYS jours, puis la ligne est revotée.
Le revote complet (après une vérification manuelle, un changement de poids…) se fait à la main dans le dépôt
privé achma-learning/these (classer_fmpm.py), puis les deux CSV sont recopiés ici sans leur colonne These2.0.

    python3 archive/specialites/classer_nouvelles.py            # classe, écrit les deux CSV
    python3 archive/specialites/classer_nouvelles.py --list     # nombre de thèses à traiter, rien n'est écrit
    python3 archive/specialites/classer_nouvelles.py --dry-run  # lit les pages de garde, n'écrit rien

Ajoute « changed=true|false » et « count=N » (une fois) à $GITHUB_OUTPUT, et un résumé à $GITHUB_STEP_SUMMARY.
Stdlib + pdftotext/pdftoppm (poppler-utils) + tesseract (fra, ara) pour les pages de garde scannées.
"""
import argparse, csv, datetime, json, os, re, sys, tempfile, time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'archive' / 'fmpm' / 'methode'))
import specialite_probable as sp  # noqa: E402
import page_de_garde as pdg  # noqa: E402
import classer_fmpm as cfm  # noqa: E402
import fetch_page1 as fp  # noqa: E402

JSON = ROOT / 'these2' / 'data' / 'theses.json'
SPE = cfm.OUT                       # archive/fmpm/theses-fmpm-specialites.csv
COVER = pdg.OUT                     # archive/fmpm/theses-fmpm-page-de-garde.csv
AUTO = 'classée automatiquement le '
RETRY_DAYS = 45                     # le PDF d'une thèse récente est souvent mis en ligne après la liste
MAX_PER_RUN = 40                    # politesse et durée du job : au plus 40 PDF par jour (le reste le lendemain)
PAUSE = 1.0                         # secondes entre deux PDF


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write_csv(path, cols, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, cols, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def key(r):
    return int(r['Année']), int(r['N°'])


def official_rows(path):
    """theses.json → lignes au format de la liste officielle (Année, N°, Auteur, Titre, PDF)."""
    out = []
    for t in json.loads(Path(path).read_text(encoding='utf-8'))['data']:
        out.append({'Année': str(t['year']), 'N°': str(t['ord']), 'Auteur': t.get('author') or '',
                    'Titre': t.get('title') or '', 'PDF (texte intégral)': t.get('href') or ''})
    return out


def auto_date(row):
    m = re.search(AUTO + r'(\d{4}-\d{2}-\d{2})', row.get('Note', ''))
    return datetime.date.fromisoformat(m.group(1)) if m else None


def todo(official, spe_rows, cover_by_key, today):
    """(nouvelles thèses, lignes automatiques à relire) ; chaque élément = ligne officielle."""
    per_key = Counter(key(o) for o in official)
    have = {}
    for r in spe_rows:
        have.setdefault(key(r), []).append(cfm.author_key(r['Auteur']))
    new, retry = [], []
    for o in official:
        k = key(o)
        authors = have.get(k, [])
        if not authors:
            new.append(o)
        elif per_key[k] > len(authors) and cfm.author_key(o['Auteur']) not in authors:
            new.append(o)                                   # n° donné à deux thèses : la deuxième arrive
    for r in spe_rows:
        d = auto_date(r)
        c = cover_by_key.get(key(r))
        if d and (today - d).days <= RETRY_DAYS and c and c.get('Lecture', '').startswith('non lue'):
            retry.append(next((o for o in official if key(o) == key(r)
                               and cfm.author_key(o['Auteur']) == cfm.author_key(r['Auteur'])), None) or r)
    return new, retry


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--json', default=str(JSON))
    ap.add_argument('--list', action='store_true', help='compter seulement')
    ap.add_argument('--dry-run', action='store_true', help='ne rien écrire')
    ap.add_argument('--max', type=int, default=MAX_PER_RUN)
    args = ap.parse_args()
    today = datetime.date.today()

    official = official_rows(args.json)
    spe_cols, spe_rows = read_csv(SPE)
    cover_cols, cover_rows = read_csv(COVER)
    cover_by_key = {key(r): r for r in cover_rows}
    new, retry = todo(official, spe_rows, cover_by_key, today)
    targets = (new + retry)[:args.max]
    print(f'{len(new)} nouvelle(s) thèse(s), {len(retry)} page(s) de garde à relire ; {len(targets)} traitée(s) aujourd\'hui')
    if args.list or not targets:
        output(changed=False, count=len(new) + len(retry))
        return

    # 1-2. pages de garde
    cover_changed = False
    with tempfile.TemporaryDirectory() as work:
        page_dir, tmp = Path(work) / 'p1', Path(work) / 'tmp'
        page_dir.mkdir(), tmp.mkdir()
        for o in targets:
            k, name = key(o), f"{o['Année']}-{o['N°']}"
            if k in cover_by_key and cover_by_key[k].get('Lecture') and not cover_by_key[k]['Lecture'].startswith('non lue'):
                continue                                    # n° partagé : la page de garde est déjà lue (pdf-partage.csv)
            url = o['PDF (texte intégral)']
            try:
                if url:
                    fp.fetch_one(url, name, str(page_dir), str(tmp))
            except Exception as e:                          # 404 = PDF pas encore en ligne : relu les jours suivants
                print(f'  {name} : page 1 non lue ({e!r})')
            row = pdg.cover_row(o, page_dir / f'{name}.txt', page_dir / f'{name}.png')
            print(f"  {name} : {row['Lecture']} · {row['Règle']} · président {row['Président'] or '?'} · rapporteur {row['Rapporteur'] or '?'}")
            if k in cover_by_key:
                if any((cover_by_key[k].get(c) or '') != (row.get(c) or '') for c in cover_cols):
                    cover_by_key[k].update(row)
                    cover_changed = True
            else:
                cover_by_key[k] = row
                cover_rows.append(row)
                cover_changed = True
            time.sleep(PAUSE)
    if cover_changed and not args.dry_run:
        write_csv(COVER, cover_cols, sorted(cover_rows, key=lambda r: (-key(r)[0], key(r)[1])))

    # 3. vote (même règles que classer_fmpm.py ; pas de couche These2.0 dans ce dépôt public)
    ctx = cfm.context(args.json, t2={})
    ctx['pg'] = {key(r): r for r in cover_rows}
    ctx['usual'] = cfm.usual_specialties(ctx['pg'])
    first_of = {}
    for o in official:
        first_of.setdefault((o['Année'], cfm.author_key(o['Auteur']), sp.norm(o['Titre'])), o['N°'])
    vote_cols = [c for c in spe_cols if c != 'Note']
    added, summary = 0, []
    for o in targets:
        row = cfm.classify(o, ctx, first_of[(o['Année'], cfm.author_key(o['Auteur']), sp.norm(o['Titre']))])
        if any(key(r) == key(o) and cfm.author_key(r['Auteur']) != cfm.author_key(o['Auteur']) for r in spe_rows) \
                and key(o) not in ctx['shared_pdf']:
            # n° donné à deux thèses : la page de garde peut être celle de l'autre (2025-214, 2026-26/36/63)
            row.update({'Statut': 'à vérifier', 'Raison (à vérifier)': "n° donné à deux thèses : à quelle thèse est "
                        "la page de garde ? (archive/specialites/pdf-partage.csv du dépôt achma-learning/these)"})
        old = next((r for r in spe_rows if key(r) == key(o) and cfm.author_key(r['Auteur']) == cfm.author_key(o['Auteur'])), None)
        if old and all((old.get(c) or '') == (row.get(c) or '') for c in vote_cols):
            print(f"  → {o['Année']}-{o['N°']} inchangée (PDF toujours non lu)")
            continue
        first = auto_date(old) if old else None
        row['Note'] = '; '.join(x for x in (AUTO + (first or today).isoformat()
                                             + ('' if not first else f', revotée le {today.isoformat()}'), row['Note']) if x)
        if old:
            old.clear()
            old.update(row)
        else:
            spe_rows.append(row)
            added += 1
        summary.append(row)
        print(f"  → {o['Année']}-{o['N°']} {row['Spécialité FMPM'] or '(aucune)'} · {row['Statut']} · {row['Source retenue']}")
    if args.dry_run:
        output(changed=False, count=len(summary))
        return
    if summary:
        write_csv(SPE, spe_cols, sorted(spe_rows, key=lambda r: (-key(r)[0], key(r)[1])))
        write_summary(summary, added)
    output(changed=bool(summary) or cover_changed, count=len(summary))


def output(changed, count):
    path = os.environ.get('GITHUB_OUTPUT')
    if path:
        with open(path, 'a') as f:
            f.write(f'changed={"true" if changed else "false"}\ncount={count}\n')


def write_summary(rows, added):
    path = os.environ.get('GITHUB_STEP_SUMMARY')
    if not path:
        return
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f'### Nouvelles thèses classées : {added} ajoutée(s), {len(rows) - added} revotée(s)\n\n'
                '| Thèse | Auteur | Spécialité | Statut | Source | Page de garde |\n|---|---|---|---|---|---|\n')
        for r in rows:
            f.write(f"| {r['Année']}-{r['N°']} | {r['Auteur']} | {r['Spécialité FMPM'] or '—'} | {r['Statut']} | "
                    f"{r['Source retenue'] or '—'} | {r['Règle page de garde'] or '—'} |\n")
        f.write('\nÀ vérifier à la main : statut « à vérifier » (copier la ligne dans '
                'archive/specialites/verifications-manuelles.csv du dépôt achma-learning/these).\n')


if __name__ == '__main__':
    main()
