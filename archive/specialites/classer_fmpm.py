#!/usr/bin/env python3
"""Classement FINAL de chaque thèse FMPM dans les 42 spécialités officielles + liste à vérifier à la main.

Un barycentre : chaque source pose une masse sur UNE spécialité, la thèse va là où la masse est la plus grande.
  rapporteur   3    spécialité du rapporteur (directeur), lue sur la page de garde ;
  président    1,5  spécialité du président du jury, lue sur la page de garde ;
  catégorie    2  bibliothèque (OPAC FMPM, via theses-maroc : export CSV du tableau de bord ou theses.json),
                  à défaut catégorie These2.0 (correspondance-specialites.csv) ; 1 chacune si elles diffèrent ;
  titre        2 / 1 / 0,5  specialite_probable.guess (titre seul), confiance élevée / moyenne / faible.
Page de garde absente ou sans libellé : le président / rapporteur nommés par la bibliothèque (theses.json) ou
par jury-opac.csv votent avec leur spécialité HABITUELLE (la plus fréquente sur leurs autres pages de garde,
≥ 3 fois et ≥ 80 %), poids 2 / 1,5.
Pourquoi ces poids : sur 60 conflits président ≠ catégorie tirés au hasard et jugés à la main (17/10/2026),
la thèse est celle du rapporteur 56 fois, de la catégorie 46, du président 8 — le président vient souvent
d'un autre service. La spécialité retenue = le plus grand total.
En deux temps (18/10/2026) : d'abord l'OPTION (médecine / chirurgie / biologie) = la plus lourde, puis la spécialité
la plus lourde DANS cette option. La catégorie « Analyses biologies médicales » (souvent le libellé générique
« Biologie » de la bibliothèque) ne compte que pour l'option biologie : sinon elle tirait toutes les thèses
d'anatomie pathologique vers la biologie médicale. Si rien d'autre ne désigne une spécialité de biologie, elle reste
la réponse. Président 2 → 1,5 : seul poids que tous les ajustements font bouger, et il casse 26 égalités sur 29.
Validé sur verite-terrain-fmpm.csv (113 thèses dont le service est lu dans le corps du PDF, indépendant du vote) :
85/113 avant, 93/113 après (tester_classement.py).

Colonnes du barycentre : Confiance = part de la masse sur la spécialité retenue (0-1) ; Spécialité secondaire =
la suivante si elle porte au moins 1/3 de la masse ; Répartition = toutes les parts (« Spé=0.72; Autre=0.28 »),
pour un comptage fractionnaire (chaque thèse vaut 1, répartie selon ses masses).

Statut :
  vérifiée     → ligne de verifications-manuelles.csv (passe avant tout) ;
  confirmée    → au moins deux sources d'accord et 2 points d'avance sur la suivante ;
  probable     → en tête d'au moins 1 point (une seule source, ou avance courte) ;
  à vérifier   → égalité en tête (proposition : rapporteur > titre > catégorie > président), ou aucune source.
Les « à vérifier » sont écrits à part, avec une colonne vide « Spécialité vérifiée » à remplir ;
recopier les lignes remplies dans verifications-manuelles.csv puis relancer.

    python3 archive/specialites/classer_fmpm.py [export-these2.csv | theses.json]

Écrit archive/fmpm/theses-fmpm-specialites.csv (toutes les thèses) et
archive/fmpm/theses-fmpm-a-verifier.csv. Stdlib seulement.
"""
import csv, json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialite_probable as sp  # noqa: E402
import export_non_classees as enc  # noqa: E402
import page_de_garde as pdg  # noqa: E402

HERE = Path(__file__).resolve().parent
FMPM = HERE.parent / 'fmpm'
OUT = FMPM / 'theses-fmpm-specialites.csv'
OUT_CHECK = FMPM / 'theses-fmpm-a-verifier.csv'
MANUAL = HERE / 'verifications-manuelles.csv'
DEFAULT_BIB = HERE.parents[2] / 'theses-maroc' / 'these2' / 'data' / 'theses.json'   # dépôt voisin
COLS = ['Année', 'N°', 'Auteur', 'Titre', 'Spécialité FMPM', 'Option FMPM', 'Statut', 'Source retenue',
        'Page de garde', 'Règle page de garde', 'Titre du président', 'Titre du rapporteur',
        'Bibliothèque (OPAC)', 'These2.0', "D'après le titre", 'Confiance titre', 'Indices titre',
        'Rapporteur', 'Raison (à vérifier)', 'PDF (texte intégral)', 'Spécialité du rapporteur', 'Note', 'Président',
        'Confiance', 'Spécialité secondaire', 'Répartition']
CHECK_COLS = ['Année', 'N°', 'Auteur', 'Titre', 'Raison (à vérifier)', 'Proposition', 'Spécialité vérifiée',
              'Page de garde', 'Titre du président', 'Titre du rapporteur', 'Bibliothèque (OPAC)', 'These2.0',
              "D'après le titre", 'Confiance titre', 'Indices titre', 'Rapporteur', 'PDF (texte intégral)', 'Spécialité du rapporteur', 'Note', 'Président']
MANUAL_COLS = ['Année', 'N°', 'Spécialité vérifiée', 'Note']
W = {'rapporteur': 3, 'président': 1.5, 'catégorie': 2, 'rapporteur (habituel)': 2, 'président (habituel)': 1.5}
JURY_OPAC = HERE / 'jury-opac.csv'
# N° donné à deux thèses avec le MÊME lien PDF (liste officielle) : la page de garde n'appartient qu'à une des deux.
SHARED_PDF = HERE / 'pdf-partage.csv'
W_TITRE = {'élevée': 2, 'moyenne': 1, 'faible': 0.5}
TIE_ORDER = ['rapporteur', 'titre', 'bibliothèque', 'These2.0', 'président']   # rapporteur 56/60, catégorie 46/60, président 8/60
RS_UNK = '(hors liste ou illisible)'   # libellé présent mais hors liste (anatomie, histologie…) : ne vote pas
GENERIC_CAT = 'Analyses biologies médicales'   # catégorie bibliothèque générique : vote pour l'option seulement
SECOND_MIN = 1 / 3                              # part minimale de la spécialité secondaire

# Libellés du tableau de bord These2.0 (orthographe corrigée) → libellé exact de la liste officielle.
SPELL = {sp.norm(re.sub(r'[^\w]', '', k)): k for k in sp.OPTION}
SPELL.update({'pneumophtisiologie': 'Pneumophtysiologie', 'chirurgievasculaireperipherique': 'Chirurgie Vasculaire Périphirique',
              'analysesbiologiquesmedicales': 'Analyses biologies médicales'})


def official(label):
    if not label or label == 'Non classée':
        return ''
    k = sp.norm(re.sub(r'[^\w]', '', label))
    if k not in SPELL:
        sys.exit(f'Spécialité inconnue : {label!r} (ajouter à SPELL)')
    return SPELL[k]


def key_of_pdf(url):
    m = re.search(r'these(\d+)-(\d\d)\.pdf', url or '', re.I)
    return (2000 + int(m.group(2)), int(m.group(1))) if m else None


def read_bib(path):
    """{(année, n°): (catégorie bibliothèque, 'catalogue', rapporteur, président)} (export CSV du tableau de bord ou theses.json)."""
    path = Path(path)
    if not path.exists():
        print(f'(pas de source bibliothèque : {path})')
        return {}
    out = {}
    if path.suffix == '.json':
        for t in json.loads(path.read_text(encoding='utf-8'))['data']:
            k = key_of_pdf(t.get('href'))
            if k:
                cat = t.get('specialiteCatalogue') or (t.get('specialite') if t.get('specialiteSource') == 'catalogue' else '')
                out[k] = (official(cat), 'catalogue', t.get('rapporteur') or '', t.get('president') or '')
    else:
        for r in sp.read(path):
            out[(int(r['Année']), int(r['N°']))] = (official(r['Spécialité (liste officielle)']),
                                                    r['Source de la spécialité'], r['Rapporteur'], '')
    return out


def read_manual():
    if not MANUAL.exists():
        return {}
    out = {}
    for r in sp.read(MANUAL):
        spe = r['Spécialité vérifiée'].strip()
        if spe and spe not in sp.OPTION and spe != 'Hors liste':
            sys.exit(f'{MANUAL.name} : spécialité inconnue {spe!r} ({r["Année"]}-{r["N°"]}) — copier le libellé exact de specialites-fmpm.csv')
        if spe:
            out[(int(r['Année']), int(r['N°']))] = spe
    return out


def author_key(name):
    """Same person whatever the accents, case or word order (« IMANE EL OUAFRI » = « EL OUAFRI IMANE »)."""
    return ' '.join(sorted(re.findall(r'[a-z]+', sp.norm(name or ''))))


def usual_specialties(pg):
    """{personne: spécialité} lue ≥ 3 fois et ≥ 80 % sur les pages de garde où elle préside ou rapporte."""
    c = {}
    for r in pg.values():
        for name, lab in ((r['Président'], r['Titre du président']), (r['Rapporteur'], r['Titre du rapporteur'])):
            spe = pdg.spe_of(lab)[0] if lab else None
            if name and spe:
                c.setdefault(sp.person(name), Counter())[spe] += 1
    return {p: n.most_common(1)[0][0] for p, n in c.items()
            if sum(n.values()) >= 3 and n.most_common(1)[0][1] / sum(n.values()) >= 0.8}


def decide(votes):
    """votes = [(source, spécialité, poids)] → (spécialité, statut, source retenue, raison, note, parts).

    Barycentre en deux temps : option la plus lourde, puis spécialité la plus lourde dans cette option."""
    opt, score, who, generic = Counter(), Counter(), {}, 0
    for src, spe, w in votes:
        if not spe or spe == RS_UNK or not w:
            continue
        opt[sp.OPTION[spe]] += w
        if spe == GENERIC_CAT and src in ('bibliothèque', 'These2.0'):
            generic += w                                   # masse posée sur l'option biologie, pas sur un point
        else:
            score[spe] += w
            who.setdefault(spe, []).append(src)
    if not opt:
        return '', 'à vérifier', '', 'aucune source', '', {}
    rank = lambda s: min(TIE_ORDER.index(x.split(' (')[0]) for x in who[s])
    top_o = max(opt.values())
    tied_o = [o for o, v in opt.items() if v == top_o]
    best_o = tied_o[0] if len(tied_o) == 1 else min(
        tied_o, key=lambda o: min((rank(s) for s in score if sp.OPTION[s] == o), default=len(TIE_ORDER)))
    inside = {s: v for s, v in score.items() if sp.OPTION[s] == best_o}
    if not inside:                                         # seule la catégorie générique désigne la biologie
        score[GENERIC_CAT] = generic
        return GENERIC_CAT, 'probable', 'catégorie', '', '', parts(score, GENERIC_CAT, 0)
    s1 = max(inside.values())
    tied = [s for s, v in inside.items() if v == s1]
    best = min(tied, key=rank)
    if best == GENERIC_CAT and generic:                    # la catégorie confirme alors la biologie médicale
        s1 += generic
        who[best] += [src for src, spe, w in votes if spe == GENERIC_CAT and src in ('bibliothèque', 'These2.0')]
    shares = parts(score, best if sp.OPTION[best] == sp.OPTION[GENERIC_CAT] else GENERIC_CAT, generic)
    rest = sorted((s for s in score if s != best), key=lambda s: -score[s])
    note = ' ; '.join(f"{s} ({', '.join(who[s])})" for s in rest)
    src = ' + '.join(who[best])
    if len(tied) > 1:                                      # égalité : proposer selon l'ordre de fiabilité mesuré
        tie = ' = '.join(f"{s} ({', '.join(who[s])})" for s in tied)
        return best, 'à vérifier', src, f'égalité : {tie}', note, shares
    s2 = max((v for s, v in score.items() if s != best), default=0)
    if len(who[best]) >= 2 and s1 - s2 >= 2:
        return best, 'confirmée', src, '', note, shares
    return best, 'probable', src, '', note, shares


def parts(score, generic_to, generic):
    """Parts de masse par spécialité (somme 1) ; la masse générique va à la spécialité de biologie retenue."""
    m = Counter(score)
    if generic:
        m[generic_to] += generic
    tot = sum(m.values())
    return {s: v / tot for s, v in m.most_common() if v}


def barycentre_cols(spe, shares):
    """Confiance, Spécialité secondaire, Répartition."""
    if not spe:
        return {'Confiance': '', 'Spécialité secondaire': '', 'Répartition': ''}
    second = next(((s, v) for s, v in shares.items() if s != spe), ('', 0))
    return {'Confiance': f'{shares.get(spe, 0):.2f}',
            'Spécialité secondaire': second[0] if second[1] >= SECOND_MIN else '',
            'Répartition': '; '.join(f'{s}={v:.2f}' for s, v in shares.items())}


def context(bib_path, t2=None):
    """Toutes les sources du vote, lues une fois. t2 = {} quand la couche These2.0 n'est pas là (dépôt public)."""
    pg = {(int(r['Année']), int(r['N°'])): r for r in sp.read(enc.COVER)} if enc.COVER.exists() else {}
    return {
        'bib': read_bib(bib_path),
        't2': enc.these2_specialites() if t2 is None else t2,
        'pg': pg,
        'manual': read_manual(),
        'opac': {(int(r['Année']), int(r['N°'])): r for r in sp.read(JURY_OPAC)} if JURY_OPAC.exists() else {},
        'shared_pdf': {(int(r['Année']), int(r['N°'])): author_key(r['Auteur de la page de garde'])
                       for r in sp.read(SHARED_PDF)} if SHARED_PDF.exists() else {},
        'usual': usual_specialties(pg),
    }


def classify(o, ctx, first=None):
    """Une thèse de la liste officielle (Année, N°, Auteur, Titre, PDF) → ligne de theses-fmpm-specialites.csv.
    first = n° de la première ligne de l'année avec le même auteur et le même titre (ligne recopiée), si connu."""
    k = (int(o['Année']), int(o['N°']))
    p = ctx['pg'].get(k, {})
    # the other thesis of a shared PDF: neither that cover page nor the library record of that N° describes it
    foreign = k in ctx['shared_pdf'] and author_key(o['Auteur']) != ctx['shared_pdf'][k]
    if foreign:
        p = {}
    pgs = '' if p.get('Règle', '').startswith('titre seul') else p.get('Spécialité FMPM', '')   # jury illisible : pas un fait
    b = ('', '', '', '') if foreign else ctx['bib'].get(k, ('', '', '', ''))
    bibs = b[0] if b[1] == 'catalogue' else ''
    t2s = ctx['t2'].get(k, '')
    op = {} if foreign else ctx['opac'].get(k, {})
    rapp = p.get('Rapporteur') or b[2] or op.get('Rapporteur', '')
    pres = p.get('Président') or b[3] or op.get('Président', '')
    lab = lambda col: (pdg.spe_of(p[col])[0] or RS_UNK) if p.get(col) else ''
    rs, ps = lab('Titre du rapporteur'), lab('Titre du président')
    usual = ctx['usual']
    rs_u = '' if rs else usual.get(sp.person(rapp), '') if rapp else ''
    ps_u = '' if ps else usual.get(sp.person(pres), '') if pres else ''
    ti, _, conf, ev = sp.guess(o['Titre'])
    cats = [c for c in dict.fromkeys((bibs or t2s, t2s if bibs and t2s != bibs else '')) if c]
    votes = [('rapporteur', rs, W['rapporteur']), ('président', ps, W['président']),
             ('rapporteur (habituel)', rs_u, W['rapporteur (habituel)']), ('président (habituel)', ps_u, W['président (habituel)'])]
    votes += [('bibliothèque' if c == bibs else 'These2.0', c, W['catégorie'] / len(cats)) for c in cats]
    votes += [('titre', ti, W_TITRE.get(conf, 0))]
    if k in ctx['manual']:
        spe, st, src, why, note = ctx['manual'][k], 'vérifiée', 'vérification manuelle', '', ''
        if spe == 'Hors liste':
            spe = ''
        shares = {spe: 1.0} if spe else {}
    else:
        spe, st, src, why, note, shares = decide(votes)
    if foreign:
        note = '; '.join(x for x in (f"PDF partagé : sa page de garde est celle d'une autre thèse du n° {o['N°']} (pdf-partage.csv), non utilisée", note) if x)
    if first and first != o['N°']:
        note = '; '.join(x for x in (f"liste officielle : auteur et titre recopiés du n° {first} (le PDF de ce n° peut être une autre thèse)", note) if x)
    return {
        'Année': o['Année'], 'N°': o['N°'], 'Auteur': o['Auteur'], 'Titre': o['Titre'],
        'Spécialité FMPM': spe, 'Option FMPM': sp.OPTION.get(spe, ''), 'Statut': st, 'Source retenue': src,
        'Page de garde': pgs, 'Règle page de garde': p.get('Règle', ''),
        'Titre du président': p.get('Titre du président', ''), 'Titre du rapporteur': p.get('Titre du rapporteur', ''),
        'Bibliothèque (OPAC)': bibs, 'These2.0': t2s, "D'après le titre": ti, 'Confiance titre': conf,
        'Indices titre': ev, 'Rapporteur': rapp, 'Raison (à vérifier)': why,
        'PDF (texte intégral)': o['PDF (texte intégral)'], 'Spécialité du rapporteur': rs, 'Note': note, 'Président': pres, 'prop': spe,
        **barycentre_cols(spe, shares),
    }


def main(bib_path):
    ctx = context(bib_path)
    official_rows = sp.read(enc.OFFICIAL)
    rows, status = [], Counter()
    # Same author + same title under two N° of a year: the official list copied a line by mistake, but the N° is
    # a real thesis (2018-138 and 2021-213: the PDF is another thesis; 2026-100: PDF 404, content unknown). Keep
    # every N°, flag the copy.
    first_of = {}
    for o in official_rows:
        first_of.setdefault((o['Année'], author_key(o['Auteur']), sp.norm(o['Titre'])), o['N°'])
    for o in official_rows:
        row = classify(o, ctx, first_of[(o['Année'], author_key(o['Auteur']), sp.norm(o['Titre']))])
        status[row['Statut']] += 1
        rows.append(row)
    write(OUT, COLS, rows)
    check = [dict(r, **{'Proposition': r['prop'], 'Spécialité vérifiée': ''}) for r in rows if r['Statut'] == 'à vérifier']
    write(OUT_CHECK, CHECK_COLS, check)
    if not MANUAL.exists():
        write(MANUAL, MANUAL_COLS, [])
    n = len(rows)
    print(f'{n} thèses → {OUT.name} ; {len(check)} à vérifier → {OUT_CHECK.name}')
    for s, v in status.most_common():
        print(f'  {v:5}  {s}')
    print('Sans spécialité :', sum(not r['Spécialité FMPM'] for r in rows))
    print('Raisons :', Counter(re.sub(r' \(.*|: .*', '', r['Raison (à vérifier)']) for r in check).most_common())


def write(path, cols, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, cols, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BIB)
