#!/usr/bin/env python3
"""Liste des thèses FMPM sans spécialité de la liste officielle → CSV.

Une thèse est classée par sa page de garde (theses-fmpm-page-de-garde.csv, page_de_garde.py) ou,
à défaut, comme dans thesis-archive.html : jointure liste officielle ↔ These2.0 par année + N°
(acceptée si le début du titre ou un mot de l'auteur concorde), puis catégorie These2.0 →
spécialité via correspondance-specialites.csv. Chaque thèse non classée reçoit sa raison et une
spécialité PROBABLE (specialite_probable.py : titre + rapporteur + catégorie These2.0) — une
suggestion avec son niveau de confiance et ses indices, jamais une donnée officielle.

    python3 archive/specialites/export_non_classees.py

Écrit archive/fmpm/theses-fmpm-non-classees.csv (à relancer après chaque mise à jour
de la liste FMPM, de la couche These2.0 ou de la table de correspondance). Stdlib seulement.
"""
import csv, re, sys, unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialite_probable as sp  # noqa: E402

ARCHIVE = Path(__file__).resolve().parents[1]
FMPM = ARCHIVE / 'fmpm'
OFFICIAL = sorted(p for p in FMPM.glob('theses-fmpm-*.csv') if re.fullmatch(r'theses-fmpm-\d{4}-\d{4}\.csv', p.name))[-1]
T2 = FMPM / 'these2-fmpm-2006-2024.csv'
TABLE = ARCHIVE / 'specialites' / 'correspondance-specialites.csv'
OUT_CSV = FMPM / 'theses-fmpm-non-classees.csv'
COVER = FMPM / 'theses-fmpm-page-de-garde.csv'      # page_de_garde.py
T2_LAST = (2024, 38)          # These2.0 s'arrête à la thèse 38 de 2024
# Catégorie These2.0 ambiguë → spécialités possibles (contraint la suggestion).
SURG = {k for k, o in sp.OPTION.items() if o == 'Spécialités de chirurgie'}
ALLOWED = {'chirurgie': SURG, 'neurologie': {'Neurologie', 'Neurochirurgie'}, 'urologie-nephrologie': {'Urologie', 'Néphrologie'}}
T2_HTTP500 = {'these10-10', 'these30-14', 'these26-16', 'these193-20', 'these132-21', 'these152-21', 'these219-21'}

COLS = ['Année', 'N°', 'Auteur', 'Titre', 'Raison (non classée)',
        "Spécialité probable (d'après le titre)", 'Option probable', 'Confiance', 'Indices',
        'Option FMPM', 'Catégorie These2.0',
        'Remarque (correspondance)', 'Président', 'Rapporteur', 'Jury', 'Mots-clés', 'Langue',
        'Titre complet (These2.0)', 'PDF (texte intégral)', 'Article (résumé, 2006-2014)', 'Fiche These2.0']


def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub('[’‘`´]', "'", s).replace('œ', 'oe').replace('æ', 'ae')


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def prefix(s):
    return re.sub('[^a-z0-9]', '', norm(s))[:18]


def words(s):
    return {w for w in re.split('[^a-z]+', norm(s)) if len(w) > 2}


def these2_join(o, t2):
    """Fiche These2.0 de la thèse officielle o (année + N°, acceptée si titre ou auteur concorde)."""
    t = t2.get((int(o['Année']), int(o['N°'])))
    if t:
        same_title = prefix(t['Titre (These2.0)']) == prefix(o['Titre']) or prefix(o['Titre']).startswith(prefix(t['Titre (These2.0)']))
        if not same_title and not (words(o['Auteur']) & words(t['Auteur (These2.0)'])):
            return None, True
    return t, False


def these2_specialites():
    """{(année, n°): spécialité FMPM d'après la catégorie These2.0} pour les thèses classées par la table."""
    table = {norm(r['Libellé source']): r for r in read(TABLE) if r['Source'] == 'These2.0 (FMPM)'}
    t2 = {(int(r['Année']), int(r['N°'])): r for r in read(T2)}
    out = {}
    for o in read(OFFICIAL):
        t, _ = these2_join(o, t2)
        cat = t['Catégorie'].split(' > ')[-1].strip() if t else ''
        m = table.get(norm(cat)) if cat and not re.search('not classed|not available', cat, re.I) else None
        if m and m['Spécialité FMPM']:
            out[(int(o['Année']), int(o['N°']))] = m['Spécialité FMPM']
    return out


def cover_specialites():
    """{(année, n°): spécialité FMPM lue sur la page de garde} (theses-fmpm-page-de-garde.csv)."""
    if not COVER.exists():
        return {}
    return {(int(r['Année']), int(r['N°'])): r['Spécialité FMPM'] for r in read(COVER) if r['Spécialité FMPM']}


def main():
    table = {norm(r['Libellé source']): r for r in read(TABLE) if r['Source'] == 'These2.0 (FMPM)'}
    t2 = {(int(r['Année']), int(r['N°'])): r for r in read(T2)}
    cover = cover_specialites()
    rows, reasons, classified = [], Counter(), []
    for o in read(OFFICIAL):
        y, n = int(o['Année']), int(o['N°'])
        t, rejected = these2_join(o, t2)
        if rejected:
            reason = "Fiche These2.0 d'une autre thèse sous ce n° (rejetée)"
        if not t and (y, n) in cover:
            continue                                        # classée par sa page de garde
        if not t:
            if (y, n) > T2_LAST:
                reason = 'Postérieure à These2.0 (s\'arrête en 2024, n° 38)'
            elif f'these{n:02d}-{y % 100:02d}' in T2_HTTP500:
                reason = 'Fiche These2.0 en erreur (HTTP 500)'
            elif (y, n) not in t2:
                reason = 'Absente de These2.0'
            option = cat = rem = ''
        else:
            cat = t['Catégorie'].split(' > ')[-1].strip()
            m = table.get(norm(cat)) if cat and not re.search('not classed|not available', cat, re.I) else None
            if m and m['Spécialité FMPM']:
                classified.append((t['Rapporteur'], m['Spécialité FMPM']))
                continue                                    # classée → pas dans cette liste
            if (y, n) in cover:
                continue                                    # classée par sa page de garde
            option, rem = (m['Option'], m['Remarque']) if m else ('', '')
            if not m:
                reason = 'Catégorie These2.0 absente'
            elif option:
                reason = f"Option seule ({option.replace('Spécialités de ', '')}) : spécialité non précisée"
            else:
                reason = f'Catégorie hors liste ou ambiguë ({cat})'
        reasons[reason.split(' (')[0] if reason.startswith('Catégorie hors') else reason] += 1
        rows.append({
            'Année': o['Année'], 'N°': o['N°'], 'Auteur': o['Auteur'], 'Titre': o['Titre'],
            'Raison (non classée)': reason, 'Option FMPM': option, 'Catégorie These2.0': cat if t else '',
            'Remarque (correspondance)': rem,
            'Président': t['Président'] if t else '', 'Rapporteur': t['Rapporteur'] if t else '',
            'Jury': t['Jury'] if t else '', 'Mots-clés': t['Mots-clés'] if t else '', 'Langue': t['Langue'] if t else '',
            'Titre complet (These2.0)': t['Titre (These2.0)'] if t and norm(t['Titre (These2.0)']) != norm(o['Titre']) else '',
            'PDF (texte intégral)': o['PDF (texte intégral)'], 'Article (résumé, 2006-2014)': o['Article (résumé, 2006-2014)'],
            'Fiche These2.0': f"https://thesefmpm.vercel.app/these/{t['Identifiant These2.0']}" if t else '',
        })
    priors = sp.rapp_priors(classified)
    confs = Counter()
    for r in rows:
        allowed = ALLOWED.get(norm(r['Catégorie These2.0']))
        prior = priors.get(sp.person(r['Rapporteur'])) if r['Rapporteur'] else None
        g, opt, conf, ev = sp.guess(r['Titre complet (These2.0)'] or r['Titre'], allowed, prior)
        r.update({"Spécialité probable (d'après le titre)": g, 'Option probable': opt, 'Confiance': conf or 'aucun indice', 'Indices': ev})
        confs[conf or 'aucun indice'] += 1
    rows.sort(key=lambda r: (-int(r['Année']), int(r['N°'])))
    with open(OUT_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(f'{len(rows)} thèses non classées sur {len(read(OFFICIAL))} → {OUT_CSV.name}')
    for k, v in reasons.most_common():
        print(f'  {v:5}  {k}')
    print('Spécialité probable — confiance :', ', '.join(f'{k} {v}' for k, v in confs.most_common()))


if __name__ == '__main__':
    main()
