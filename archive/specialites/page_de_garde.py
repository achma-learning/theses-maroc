#!/usr/bin/env python3
"""Spécialité FMPM d'une thèse lue sur sa PAGE DE GARDE (page 1 du PDF officiel).

La page de garde FMPM liste le jury, chaque membre suivi de son titre :
« Mr. R.BENELKHAIAT … PRÉSIDENT / Professeur de Chirurgie générale ». La spécialité de la thèse
est celle du **président** (règle du propriétaire du dépôt), avec deux corrections lisibles :
  1. président sans spécialité de la liste (anatomie, physiologie…) ou illisible → rapporteur ;
  2. président ≠ rapporteur et le titre désigne nettement la spécialité du rapporteur
     (specialite_probable.guess, confiance élevée, ex. « … Expérience du service de neurologie »
     avec un président radiologue) → rapporteur.
Sans jury lisible : titre seul si la confiance est élevée, sinon non classée.
La colonne « Règle » dit laquelle a servi pour chaque thèse.

Entrée : un dossier de textes page 1 (<année>-<n°>.txt, + <année>-<n°>.png quand le PDF n'a pas de
couche texte → OCR tesseract fra, ara+fra si le texte est en arabe), produit par archive/fmpm/methode/fetch_page1.py. Le PNG est aussi lu
quand le texte ne contient aucun membre du jury (2006-2010 : souvent le titre seul en texte, le jury en image).
Mises en page gérées : nom puis titre, ou titre puis nom ; rôle sur la ligne du nom, du titre ou seul ;
libellé sur deux lignes ; anglais (Chairperson, Supervisor, Judge) ; polices décalées de 29, mots collés
ou coupés (« ProfesseurdeNéphrologie », « Profe sseur ») ; fautes de rôle (« RAPPOTEUR », « Rapporteur s »).

    python3 archive/specialites/page_de_garde.py <dossier_page1>
    python3 archive/specialites/page_de_garde.py --test      # libellés réels → spécialité attendue

Écrit archive/fmpm/theses-fmpm-page-de-garde.csv. Stdlib (+ tesseract en ligne de commande pour l'OCR).
"""
import csv, re, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialite_probable as sp  # noqa: E402
import export_non_classees as enc  # noqa: E402

ARCHIVE = Path(__file__).resolve().parents[1]
FMPM = ARCHIVE / 'fmpm'
OFFICIAL = sorted(p for p in FMPM.glob('theses-fmpm-*.csv') if re.fullmatch(r'theses-fmpm-\d{4}-\d{4}\.csv', p.name))[-1]
OUT = FMPM / 'theses-fmpm-page-de-garde.csv'
COLS = ['Année', 'N°', 'Auteur', 'Titre', 'Spécialité FMPM', 'Option FMPM', 'Règle',
        'Président', 'Titre du président', 'Rapporteur', 'Titre du rapporteur', 'Autres membres du jury',
        'Lecture', 'Spécialité These2.0 (correspondance)', 'PDF (texte intégral)']
norm = sp.norm

# Libellé lu sur la page de garde → spécialité de la liste FMPM. Ordre = priorité (le plus précis d'abord).
# Mêmes choix que correspondance-specialites.csv (microbiologie… → biologie médicale ; disciplines
# fondamentales et toxicologie → non attribuées).
TITLE_MAP = [
    (r'an[ao]th?om\w*\W*patho|anapath|patholog\w* anatom', 'Anatomie-pathologique'),
    (r'chirurgie (?:pediatri|pediari|infantile)|chirurgien pediatre|pediatric surg', 'Chirurgie pédiatrique'),
    (r'chirurgie (?:cardi|cardio)|cardio[- ]?vasculaire|cardio[- ]?vascular|cardiac surg|ccv\b', 'Chirurgie cardio-vasculaire'),
    (r'chirurgie vasculaire|vasculaire periph|vascular surg', 'Chirurgie Vasculaire Périphirique'),
    (r'chirurgie thoraci|thoracic surg', 'Chirurgie Thoracique'),
    (r'maxillo|stomato|odonto', 'Stomatologie et chirurgie Maxillo-faciale'),   # « Maxillo-Faciale et Esthétique »
    (r'plasti(?:que|cien)|reparatrice|esthetique|brule', 'Chirurgie réparatrice'),
    (r'neuro[- ]?chirurg|neuro[- ]?surg|urochirurg', 'Neurochirurgie'),          # « Professeu urochirurg T ur de Neu gie »
    (r'traumato|orthop', 'Traumatologie-orthopédie'),
    (r'urolog|urolo$', 'Urologie'),
    (r'(?:oto|ortho|otho)[- ]?rhino|\bo\.?r\.?l\b|\boto\b', 'Oto-rhino-laryngologie'),
    (r'ophtalm|ophthalm|opthalm|ophatalm', 'Ophtalmologie'),
    (r'gyneco|obstetri', 'Gynécologie-Obstétrique'),
    (r'urgence|catastrophe|emergency', "Médecine d'urgence et de catastrophes"),
    (r'rea\w*ation medicale', 'Réanimation Médicale'),
    (r'anesth|ansth|reanimation|reaniam|intensive care|critical care', 'Anesthésie- Réanimation'),
    (r'radiotherap', 'Radiothérapie'),
    (r'radi?o?log|neuro[- ]?radiolog|imagerie', 'Radiologie'),
    (r'nucleaire|nuclear', 'Médecine nucléaire'),
    (r'medecine physique|readaptation|reeducation|physical medicine|rehabilitation', 'Médecine physique et réadaptation fonctionnelle'),
    (r'legale|medico[- ]?legal|forensic', 'Médecine Légale'),
    (r'medecine ?interne|internal medicine', 'Médecine interne'),
    (r'communautaire|sante publique|epidemiolog|medecine preventive|medecine sociale|community|public health', 'Médecine communautaire'),
    (r'infectieu|infectio', 'Maladies infectieuses'),
    (r'pedo[- ]?psychiatr', 'Pédopsychiatrie'),
    (r'psychiatr|psychitar', 'Psychiatrie'),
    (r'pa?ediat|pediar|neonat', 'Pédiatrie'),                       # « Pédiat » : libellé tronqué
    (r'nepho?rolog', 'Néphrologie'),
    (r'neurol(?:og|$)', 'Neurologie'),
    (r'oncolog|cancerolog', 'Oncologie Médicale'),
    (r'ha?ematolog\w* biolog|hemobiolog', 'Analyses biologies médicales'),
    (r'ha?ematolog|hemalog', 'Hématologie clinique'),
    (r'cardiolog', 'Cardiologie'),
    (r'dermato|venereolog', 'Dermatologie'),
    (r'endocrin|diabeto|metabolique', 'Endocrinologie et Maladies Métaboliques'),
    (r'gastro|hepato', 'Gastro-entérologie'),
    (r'pneumo|phtisio|phtysio|pulmo|respiratory', 'Pneumophtysiologie'),
    (r'rhumato|rheumato|rumatolog|humatolog', 'Rhumatologie'),   # « Rumatologie », « enseignem humatologie »
    (r'biochim|biochem', 'Biochimie'),
    (r'pharmaco\w*[- ]?toxicolog|neuro[- ]?pharmacolog', 'Pharmacologie'),
    (r'bacterio|virolog|parasito|mycolog|microbio|immunolog', 'Analyses biologies médicales'),   # « microbiologie et toxicologie »
    (r'chimie therapeutique|toxicolog|galenique|histo\b|histolog|embryo|physiolog|biophysique|medecine du travail'
     r'|pharmacie|informatique|computer|gestion', None),
    (r'\bchimie|chemistry', 'Biochimie'),
    (r'geneti', 'Génétique'),
    (r'pharmacolog', 'Pharmacologie'),
    (r'biologie|laboratoire', 'Analyses biologies médicales'),
    (r'\bpathology', 'Anatomie-pathologique'),
    (r'chirurgie|surgery|surgical', 'Chirurgie générale'),          # « Professeur de Chirurgie générale / viscérale / digestive »
    (r'anatomie|anatomy|doyen|dean', None),
]
TITLE_RX = [(re.compile(r'(?:^|[^a-z])(?:' + p + ')'), s) for p, s in TITLE_MAP]   # début de mot : « neurologie » ≠ urologie
# Mise en page 2019 (cadres superposés) : lettres doublées à la coupure, « Anes sthésie Re eanimatio on », « Chiirurgie ».
# On compare alors libellé et motifs sans lettres doublées.
TITLE_RX1 = [(re.compile(r'(?:^|[^a-z])(?:' + re.sub(r'([a-z])\1', r'\1', p) + ')'), s) for p, s in TITLE_MAP]
# Pages de garde en arabe (thèses en arabe : 2009-23, 2016-170, 2021-21, 2021-30…) : « اللجنة » = jury,
# « الرئيس(ة) » = président(e), « المشرف(ة) » = rapporteur, « الحكام » = juges ; nom précédé de « السيد(ة) »,
# libellé « أستاذ(ة) [مبرز(ة)] في … ». Texte comparé après ar_norm() (formes de présentation, hamza, ligature lam-alif).
AR_MAP = [
    (r'التشريح المرضي|علم الامراض التشريحي', 'Anatomie-pathologique'),
    (r'جراحه الاطفال', 'Chirurgie pédiatrique'),
    (r'جراحه القلب|القلب والشرايين|القلب و الشرايين', 'Chirurgie cardio-vasculaire'),
    (r'جراحه الشرايين|جراحه الاوعيه', 'Chirurgie Vasculaire Périphirique'),
    (r'جراحه الصدر|جراحه القفص الصدري', 'Chirurgie Thoracique'),
    (r'الوجه والفكين|الوجه و الفكين|الفم والفكين|الفم و الفكين', 'Stomatologie et chirurgie Maxillo-faciale'),
    (r'الجراحه التقويميه|الجراحه التجميليه|جراحه التجميل|الجراحه الترميميه|الجراحه التصنيعيه', 'Chirurgie réparatrice'),
    (r'جراحه الاعصاب|جراحه الدماغ', 'Neurochirurgie'),
    (r'جراحه العظام|العظام والمفاصل والكسور', 'Traumatologie-orthopédie'),
    (r'المسالك البوليه|جراحه الكلي', 'Urologie'),
    (r'الانف والاذن|الانف و الاذن|الاذن والانف', 'Oto-rhino-laryngologie'),
    (r'طب العيون|امراض العيون|جراحه العيون', 'Ophtalmologie'),
    (r'امراض النساء|التوليد', 'Gynécologie-Obstétrique'),
    (r'المستعجلات|طب الطوارئ|الكوارث', "Médecine d'urgence et de catastrophes"),
    (r'الانعاش الطبي', 'Réanimation Médicale'),
    (r'التخدير|الانعاش', 'Anesthésie- Réanimation'),
    (r'العلاج بالاشعه|العلاج الاشعاعي', 'Radiothérapie'),
    (r'الطب النووي', 'Médecine nucléaire'),
    (r'الطب الاشعاعي|علم الاشعه|التصوير الطبي|الاشعه', 'Radiologie'),
    (r'الطب الشرعي', 'Médecine Légale'),
    (r'الطب الباطني|الامراض الباطنيه', 'Médecine interne'),
    (r'طب المجتمع|الصحه العامه|علم الاوبئه', 'Médecine communautaire'),
    (r'الامراض المعديه|الامراض التعفنيه', 'Maladies infectieuses'),
    (r'الطب النفسي للاطفال', 'Pédopsychiatrie'),
    (r'الطب النفسي|الامراض النفسيه|الامراض العقليه', 'Psychiatrie'),
    (r'طب الاطفال|امراض الاطفال', 'Pédiatrie'),
    (r'امراض الكلي|امراض الكلى', 'Néphrologie'),
    (r'طب الاعصاب|امراض الاعصاب|علم الاعصاب', 'Neurologie'),
    (r'طب الاورام|الانكولوجيا|علم الاورام|السرطان', 'Oncologie Médicale'),
    (r'امراض الدم البيولوجي|علم الدم البيولوجي', 'Analyses biologies médicales'),
    (r'امراض الدم|علم الدم', 'Hématologie clinique'),
    (r'امراض القلب|طب القلب', 'Cardiologie'),
    (r'الامراض الجلديه|امراض الجلد|طب الجلد', 'Dermatologie'),
    (r'الغدد|السكري', 'Endocrinologie et Maladies Métaboliques'),
    (r'الجهاز الهضمي|امراض الكبد', 'Gastro-entérologie'),
    (r'الامراض التنفسيه|الجهاز التنفسي|الامراض الصدريه|امراض الصدر|امراض الرئه', 'Pneumophtysiologie'),
    (r'طب العظام|امراض المفاصل|الروماتيزم', 'Rhumatologie'),           # « طب العظام والمفاصل » (≠ جراحة العظام)
    (r'الكيمياء الحيويه', 'Biochimie'),
    (r'علم العقاقير|علم الادويه', 'Pharmacologie'),
    (r'الاحياء الدقيقه|الجراثيم|الطفيليات|الفيروسات|المناعه', 'Analyses biologies médicales'),
    (r'علم الوراثه|الوراثه', 'Génétique'),
    (r'وظائف الاعضاء|علم الانسجه|الفيزياء الحيويه|السموم|الصيدله', None),
    (r'الجراحه العامه|جراحه الجهاز الهضمي|الجراحه', 'Chirurgie générale'),
    (r'التشريح|عميد', None),
]
AR_RX = [(re.compile(p), s) for p, s in AR_MAP]
AR_CHARS = re.compile('[؀-ۿﭐ-﷿ﹰ-﻿]')
AR_ROLE = re.compile(r'(?<!\S)(?:ال)?(رييس|رييسه|مشرف|مشرفه|مقرر|مقرره|حكام|قضاه|اعضاء|عضو)(?!\S)')
AR_ROLE_FR = {'رييس': 'president', 'رييسه': 'presidente', 'مشرف': 'rapporteur', 'مشرفه': 'rapporteur',
              'مقرر': 'rapporteur', 'مقرره': 'rapporteur', 'حكام': 'juges', 'قضاه': 'juges', 'اعضاء': 'juges', 'عضو': 'juges'}
AR_CIV = re.compile(r'(?<!\S)(?:ال)?(?:سيد|سيده)(?!\S)')
AR_PROF = re.compile(r'(?<!\S)(?:ال)?استاذ(?:ه)?(?!\S)')


def ar_norm(s):
    """Arabe comparable : formes de présentation → lettres, sans voyelles ni hamza, ة → ه, ى → ي,
    ligature lam-alif mal extraite (« األمراض » = الأمراض), marques de direction et tatwil retirées."""
    s = unicodedata.normalize('NFKC', s or '')
    s = re.sub('[‎‏‪-‮ـ]', '', s)
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))
    s = s.replace('ة', 'ه').replace('ى', 'ي').replace('ٱ', 'ا')                # ئ → ي (رئيس = رييس)
    s = s.replace('اال', 'الا')                                  # « األ » / « اإل » : alif-hamza extrait avant le lam
    return re.sub(r'[ \t]+', ' ', s).strip()


def spe_of_ar(label):
    n = ar_norm(label)
    for rx, spe in AR_RX:
        if rx.search(n):
            return spe, True
    return None, False


def parse_ar(text):
    """Jury arabe : ligne « [الرئيس] [nom] السيد(ة) » (ordre quelconque) puis « أستاذ(ة) في … »."""
    lines = [ar_norm(l) for l in text.splitlines()]
    start = next((i for i, l in enumerate(lines) if re.search(r'(?<!\S)اللجنه(?!\S)', l)), None)
    if start is None:
        return []
    members, role = [], ''
    for l in lines[start + 1:]:
        if not l:
            continue
        rm = AR_ROLE.search(l)
        if AR_PROF.search(l):
            if members and not members[-1]['label']:
                members[-1]['label'] = AR_ROLE.sub(' ', l).strip()
                if rm and not members[-1]['role']:
                    members[-1]['role'] = AR_ROLE_FR[rm.group(1)]
            continue
        if AR_CIV.search(l) or (re.search(r'\S\s?\.\s?\S', l) and len(l) < 60) or (rm and len(AR_ROLE.sub('', l).strip()) >= 3):
            name = re.sub(r'\s+', ' ', AR_CIV.sub(' ', AR_ROLE.sub(' ', l))).strip()
            members.append({'name': name, 'label': '', 'role': AR_ROLE_FR[rm.group(1)] if rm else role})
            role = ''
        elif rm:
            if members and not members[-1]['role']:
                members[-1]['role'] = AR_ROLE_FR[rm.group(1)]
            else:
                role = AR_ROLE_FR[rm.group(1)]
    return [m for m in members if m['name'] or m['label']]


STEMS = r'cardio|medecine|pediat|chirurgie|radio|neuro|nephro|pneumo|gyneco|urolog|rhumato|derma|endocrino|gastro|hemato|onco' \
        r'|anesth|reanim|ophtalm|traumato|psychiat|microbio|parasito|immuno|pharmaco|biochim|geneti|anatom|histo|physio|oto'

PROF = re.compile(r"(pr{1,2}of ?e ?s ?s ?e ?u(?:re?s?)?|[pf]r[o0]f[ae]ss[ae]u[rf]|professe?(?=\s|$)|\bpro(?:f\w{0,5})?\s*$|profess ?or|p\.? ?e\.? ?s\b|doyen|dean|maitre de conferences?|pr\.? agr\w*|pr\.? de\b|pr\.? en\b|docteur|medecin\b|chef de service)", re.I)
CIV = re.compile(r"^\s*(?:p\s+p\s+)?(?:mr s|mr?s?|m'|mme|mlle|melle|mile|mm|pr|dr|m)\s*[.;]?(?:\s+(?=\S)|\s*$)", re.I)
ROLE = re.compile(r"\b(co-? ?(?:rap\w{0,4}teu\w*|directeu\w*|supervisor|author|auteur)|pr[eé]sid\w*|[eé]siden\w*|rap\w{0,4}t(?:eu|ue)\w*|rappor?t?|a?p?p?orteu\w*|directors?"  # « RAPPOTEUR », coupés
                  r"|advisor|juges?|judges?|directeu\w*|membres?|members?|chair ?person|chair\w*|supervisor)\b", re.I)
SHIFT_HINT = re.compile(r'3URIHVVHXU|5DSSRUWHXU|3UpVLGHQW|-85<')  # « Professeur », « Rapporteur »… codés +29


def shift29(s):
    out = []
    for c in s:
        o = ord(c)
        out.append({'·': "'", '•': "'", 'p': 'é', 'q': 'ê', '{': 'ô', '\x03': ' '}.get(c) or (chr(o + 29) if 0x21 <= o <= 0x5d else c))
    return ''.join(out)


SHIFTED = re.compile(r"[\x21-\x5d·•pq{]*[·•$-=][\x21-\x5d·•pq{]*")   # mot entier codé (« G·$QDWRPLH »)


def shift_words(s):
    """Décale seulement les mots codés : « G·$QDWRPLH Pathologique » = « d'Anatomie Pathologique »."""
    ws = s.split(' ')
    if not any(SHIFTED.fullmatch(w) and re.search(r'[A-Z$-=]', w) for w in ws):
        return s
    return ' '.join(shift29(w) if re.fullmatch(r'[\x21-\x5d·•pq{]+', w) else w for w in ws)   # « HW GH » = « et de »


def unshift(line):
    """Certaines polices Word sortent le texte décalé de 29 (« 3URIHVVHXU » = « Professeur »)."""
    line = line.replace('\x03', ' ').replace('\x10', '-')        # blanc et tiret codés +29 même hors mot codé
    return shift29(line) if SHIFT_HINT.search(line) else line


def ocr(png, lang='fra'):
    try:
        return subprocess.run(['tesseract', str(png), '-', '-l', lang, '--psm', '4'],
                              capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return ''


def spe_of(label):
    """Libellé du membre → (spécialité, reconnu). Essaie aussi les variantes de polices mal codées
    (« G·+pPDWRORJLH » = « d'Hématologie », « anesthpsie » = « anesthésie »)."""
    if not label.strip():
        return None, False
    if len(AR_CHARS.findall(label)) > 3:
        return spe_of_ar(label)
    words = label.split(None, 1)
    rest = words[1] if len(words) > 1 else ''
    base = [label, label.replace('p', 'é'), shift_words(label), words[0] + ' ' + shift29(rest)]
    # « P sychiatrie », « Radiother apy », « G·2 ncologie » : un seul blanc parasite dans un mot
    glued = [v[:m.start()] + v[m.end():] for v in base[:3] for m in re.finditer(r"(?<=[\w'’]) (?=\w)", v)]
    ns = []
    for variant in (*base, *glued):
        n = norm(variant).replace('chirugie', 'chirurgie')                                     # faute fréquente
        n2 = re.sub(r"^(professeu?re?s?|professor)\s*(?:de|d'|du|en|of)\s*", r'\1 de ', n)  # « ProfesseurdeNéphrologie »
        n2 = re.sub(r"\b(de|en|d')(?=" + STEMS + ')', r'\1 ', n2)                       # « agrégé enCardiologie »
        ns += [n, re.sub(r'(chirurgie|medecine)(?=[a-z])', r'\1 ', n2)]                    # « Chirurgieoto-rhino »
    one = re.sub(r'\s[A-Z]{1,3}(?=\s|$)', '', label)                    # débris de rôle (« NT », « JU UGES »)
    one = re.sub(r'\b(\w*)(\w) (?=\2)', lambda m: m[0] if m[1] + m[2] in ('de', 'en', 'et', 'du', 'le', 'la') else m[1], norm(one))
    one = re.sub(r'([a-z])\1', r'\1', one)
    for rx, rx1, spe in ((a, b, c) for (a, c), (b, _) in zip(TITLE_RX, TITLE_RX1)):
        if any(rx.search(n) for n in ns) or rx1.search(one):   # le plus précis d'abord, quelle que soit la variante :
            return spe, True                                     # « Chirurgie P ediatrique » = pédiatrique, pas générale
    return None, False


FRAG = re.compile(r'\b(?:P?P?OR?TEUR|R?TEUR|N?TE|E?NT|DENT|S?IDENTE?|U?GES|RAPP?O?R?T?E?|PRE|SUPERVISO\w*)\b(?!\.)')  # morceaux de rôle


def clean_name(s):
    s = FRAG.sub(' ', ROLE.sub(' ', s))
    s = re.sub(r'[.…_·]{2,}|…', ' ', s)
    c = CIV.sub('', s)
    if '.' in c or not re.match(r'\s*(?:p\s+p\s+)?m\s*\.', s, re.I):
        s = c                                                  # « P P M. ZOUBIR » : ici « M. » est l'initiale
    s = re.sub(r'^\s*(?:p\s+)+', '', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip(' .:-')


def clean_label(s):
    s = re.sub(r'[.…_]{2,}|…', ' ', s)
    s = ROLE.sub(' ', s)
    return re.sub(r'\s+', ' ', s).strip(' .:-')


def parse(text, after_jury=True):
    """→ liste ordonnée de membres {name, label, role}."""
    if after_jury and re.search(r'(?<!\S)اللجنه(?!\S)', ar_norm(text)):
        members = parse_ar(text)
        if members:
            return members
    lines = [unshift(l) for l in text.splitlines()]
    start = next((i for i, l in enumerate(lines) if re.search(r'\b(?:jury|comm?itt?ee)\b', l, re.I)), None) if after_jury else None
    if start is None:
        start = next((i for i, l in enumerate(lines) if PROF.search(norm(l)) and ROLE.search(l)), 0)
        first = next((i for i, l in enumerate(lines) if PROF.search(norm(l))), start)   # président sans rôle sur sa ligne
        start = max(0, min(start, first) - 2)                                          # de titre (2024-214, jury en page 2)
    body = lines[start + 1:] if start else lines
    members, pending_name, pending_role, orphans, last_name = [], '', '', [], False
    for raw in body:
        l = re.sub(r'(?<=[A-Z])(PR[EÉ]SIDENTE?|RAPPORTEUR|JUGES?)\b', r' \1', raw).strip()   # « R.BELBARAKARAPPORTEUR »
        if not l:
            continue
        was_name, last_name = last_name, False
        n = norm(l)
        role = ROLE.search(l) or ROLE.search(n)
        m = PROF.search(n)
        if m:
            before, label = l[:m.start()], l[m.start():]
            if len(label) > 100 or re.search(r'\b[a-zé]{4,}\b', clean_name(before)):
                continue                                       # prose (résumé, article) : « … par le médecin traitant… »
            if members and not pending_name and not clean_name(before) and not spe_of(members[-1]['label'])[0]:
                members[-1]['label'] += ' ' + clean_label(label)   # « …supérieur » / « chef de service de gynécologie »
                continue
            name = clean_name(before) or pending_name
            r = ' '.join(dict.fromkeys(x for x in (pending_role, role.group(1) if role else '') if x))  # président + rapporteur
            label = clean_label(label)
            if pending_name and orphans and not spe_of(label)[1]:
                label += ' ' + ' '.join(orphans)                   # morceau du libellé imprimé avant (colonnes décalées)
            members.append({'name': name, 'label': label, 'role': norm(r)})
            pending_name, pending_role, orphans = '', '', []
            continue
        if re.fullmatch(r'(?:p\s*)+|[ea]|se|e|nte|ent|dent|r?t?eur|ur|u?ges|es', n):   # débris (« P P », « NTE », « TEUR »)
            continue
        nm = clean_name(l)
        frag = re.match(r'[A-Z]{2,}\b', nm)
        if was_name and pending_name and frag and not CIV.match(l) and re.search(r'[A-Z]$', pending_name):
            f0 = frag.group()                                  # 2019 : « N.SOR » / « RAA » = N.SORAA (lettre doublée)
            if f0 not in pending_name:                         # (nom répété sur deux lignes : rien à ajouter)
                pending_name += f0[1:] if pending_name[-1] == f0[0] else ' ' + f0
            if role:
                pending_role = role.group(1)
            continue
        nm = '' if role and len(nm) < 3 else nm                # « Rapporteur s » : reste d'une ligne de rôle
        name_line = CIV.match(l) or re.search(r'\b[A-Z]\s?\.\s?(?:[A-Z][a-z]+\s+)?[A-Z]{2,}', l)
        if (members and not pending_name and not name_line and not (role and not nm)
                and (not spe_of(members[-1]['label'])[0] or re.search(r"(?:chirurgie|\bde|d'|\bet|\ben|-)$", norm(members[-1]['label'])))):
            members[-1]['label'] += ' ' + clean_label(l)          # libellé sur deux lignes
            if role and not members[-1]['role']:
                members[-1]['role'] = norm(role.group(1))
            continue
        if role and (not nm or not name_line and members and not pending_name):   # « - Réanimation   RAPPORTEUR »
            if members and not pending_name and not members[-1]['role']:
                members[-1]['role'] = norm(role.group(1))
            else:
                pending_role = role.group(1)
            continue
        if role and CIV.fullmatch(nm + ' '):
            pending_role = role.group(1)                       # « Mme      PRESIDENT » sous le nom
            continue
        if name_line or (nm.isupper() and 2 < len(nm) < 40):
            if not nm:
                continue                                       # « Mr. » seul : civilité du nom déjà lu
            if pending_name and nm.split()[-1] in pending_name:
                continue                                       # nom répété sur deux lignes
            if len(pending_name) < 9 and re.fullmatch(r'(?:[A-Z]{1,2}\s?\.\s*)*[A-Z]{1,2}\.?', pending_name) and not CIV.match(l):
                nm = pending_name + ' ' + nm                   # « O. » / « HOCAR » sur deux lignes
            pending_name, orphans, last_name = nm, [], True
            if role:
                pending_role = role.group(1)
        elif pending_name:
            orphans.append(clean_label(l))
    if not members and after_jury and start:
        return parse(text, False)                              # « JURY » imprimé sous la liste
    return members


def roles(members):
    pres = next((m for m in members if m['role'].startswith(('presid', 'esiden', 'chair'))), None)
    rapp = next((m for m in members if re.search(r'(?<![\w-])(?:rap\w{0,4}t(?:eu|ue)|rappor|a?p?p?orteu|directeu|director|supervisor|advisor)', m['role'].replace('co- ', 'co-'))), None)
    if pres is None and members:
        pres = members[0]                                      # convention FMPM : président en premier
    if rapp is None:
        rest = [m for m in members if m is not pres]
        rapp = rest[0] if rest else None
    return pres, rapp


# Hématologistes BIOLOGISTES dont la page de garde dit parfois seulement « Professeur d'Hématologie » / « PES d'Hématologie »
# (ex. 2016-113, 2018-39, 2023-357, 2024-480) alors que leurs autres pages de garde disent « Hématologie biologique »
# (relevé 17/10/2026 sur les pages de garde : M. CHAKOUR « biologique » 28 fois sur 105 jurys, M. AIT AMEUR 43 sur 74,
# « clinique » jamais).
# Appliqué seulement au libellé ambigu « hématologie » sans « clinique » ni « biologique ». Clé = nom normalisé sans initiales.
HEMATO_BIOLOGISTES = {'chakour', 'ait ameur'}


def name_key(name):
    n = re.sub(r"[^a-z ]", ' ', norm(name))
    return ' '.join(w for w in n.split() if len(w) > 1 and w not in ('mr', 'mme', 'pr', 'dr', 'mlle'))


# Président dont le libellé ne donne pas de spécialité (« Doyen de la Faculté… », « Professor of » tronqué) :
# M. BOUSKRAOUI = « Pédiatrie » sur 216 de ses pages de garde, « Doyen » sur 6, jamais autre chose (relevé 17/10/2026).
SANS_LIBELLE = {'bouskraoui': 'Pédiatrie'}


def spe_member(m):
    spe = spe_of(m['label'])[0]
    if spe is None and (re.search(r'doyen|dean', norm(m['label'])) or not re.search(STEMS, norm(m['label']))):
        k = name_key(m['name'])
        spe = next((v for p, v in SANS_LIBELLE.items() if re.search(r'(?:^| )' + p + r'(?: |$)', k)), None)
    if spe == 'Hématologie clinique' and not re.search(r'clini|biolog', norm(m['label'])):
        k = name_key(m['name']).replace('aitameur', 'ait ameur')
        if any(re.search(r'(?:^| )' + p + r'(?: |$)', k) for p in HEMATO_BIOLOGISTES):
            return 'Analyses biologies médicales'
    return spe


def decide(title, pres, rapp):
    P = spe_member(pres) if pres else None
    R = spe_member(rapp) if rapp else None
    g, _, conf, _ = sp.guess(title)
    if P and R and P != R and g == R and conf == 'élevée':
        return R, 'rapporteur (le titre désigne sa spécialité)'
    if P:
        return P, 'président'
    if R:
        return R, 'rapporteur (président hors liste ou illisible)' if pres else 'rapporteur'
    if g and conf == 'élevée':
        return g, 'titre seul (jury illisible), confiance élevée'
    return '', 'non classée (jury illisible ou hors liste)'


def read_cover(txt, png):
    """(texte retenu, lecture) d'une page 1 : texte du PDF, sinon OCR du PNG (fra, puis ara+fra si arabe)."""
    txt, png = Path(txt), Path(png)
    if not txt.exists():
        return '', 'non lue (PDF absent ou erreur)'
    text = txt.read_text(encoding='utf-8')
    lecture = 'texte'
    if png.exists() and (len(text.strip()) < 40 or not parse(text)):   # 2006-2010 : souvent titre seul en texte, jury en image
        text, lecture = ocr(png), 'OCR'
        if not parse(text) and len(AR_CHARS.findall(txt.read_text(encoding='utf-8'))) > 10:
            text, lecture = ocr(png, 'ara+fra'), 'OCR arabe'   # page de garde en arabe (2008-15) ; paquet tesseract-ocr-ara
    return text, lecture


def cover_row(o, txt, png, t2spe=None):
    """Une thèse de la liste officielle + sa page 1 (txt, png) → ligne de theses-fmpm-page-de-garde.csv."""
    text, lecture = read_cover(txt, png)
    members = parse(text) if text else []
    pres, rapp = roles(members)
    spe, rule = decide(o['Titre'], pres, rapp) if text else ('', 'non classée (page non lue)')
    others = [m for m in members if m is not pres and m is not rapp]
    return {
        'Année': o['Année'], 'N°': o['N°'], 'Auteur': o['Auteur'], 'Titre': o['Titre'],
        'Spécialité FMPM': spe, 'Option FMPM': sp.OPTION.get(spe, ''), 'Règle': rule,
        'Président': pres['name'] if pres else '', 'Titre du président': pres['label'] if pres else '',
        'Rapporteur': rapp['name'] if rapp else '', 'Titre du rapporteur': rapp['label'] if rapp else '',
        'Autres membres du jury': ' ; '.join(f"{m['name']} ({m['label']})" if m['name'] else m['label'] for m in others),
        'Lecture': lecture, 'Spécialité These2.0 (correspondance)': (t2spe or {}).get((int(o['Année']), int(o['N°'])), ''),
        'PDF (texte intégral)': o['PDF (texte intégral)'],
    }


def main(src):
    src = Path(src)
    rows, rules, reads = [], Counter(), Counter()
    t2spe = enc.these2_specialites()
    with open(OFFICIAL, encoding='utf-8-sig', newline='') as f:
        official = list(csv.DictReader(f))
    for o in official:
        key = f"{o['Année']}-{o['N°']}"
        row = cover_row(o, src / f'{key}.txt', src / f'{key}.png', t2spe)
        rules[row['Règle']] += 1
        reads[row['Lecture']] += 1
        rows.append(row)
    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(f'{len(rows)} thèses → {OUT.name}')
    print('Lecture :', dict(reads))
    for k, v in rules.most_common():
        print(f'  {v:5}  {k}')
    both = [r for r in rows if r['Spécialité FMPM'] and r['Spécialité These2.0 (correspondance)']]
    same = sum(r['Spécialité FMPM'] == r['Spécialité These2.0 (correspondance)'] for r in both)
    if both:
        print(f'Accord avec la catégorie These2.0 : {same}/{len(both)} ({same / len(both):.0%})')


# Libellés réels relevés sur des pages de garde → spécialité attendue (python3 page_de_garde.py --test).
LABEL_TESTS = {
    'Professeur de Neurologie': 'Neurologie', "Professeur d'Urologie": 'Urologie', 'Professeur de Neuroradiologie': 'Radiologie',
    'Professeur d’Oncologie Radiothérapie': 'Radiothérapie', 'Professeur agrégé de Traumatologie Orthopédie': 'Traumatologie-orthopédie',
    'Professeur de Pédo-psychiatrie': 'Pédopsychiatrie', 'Professeur de Chirurgie Pédiatrique': 'Chirurgie pédiatrique',
    'Professeur de Pédiatrie': 'Pédiatrie', 'Professeur de Microbiologie - virologie': 'Analyses biologies médicales',
    'Professeur d’Hématologie Biologique': 'Analyses biologies médicales', 'Professeur d’Hématologie Clinique': 'Hématologie clinique',
    'Professeur de Chirurgie Viscérale': 'Chirurgie générale', 'Professor of Otorhinolaryngology': 'Oto-rhino-laryngologie',
    'Professeur G·+pPDWRORJLH': 'Hématologie clinique', 'Professeur d·RQFRORJLH\x03PpGLFDOH': 'Oncologie Médicale',
    'Professeur de Biochimie - toxicologie': 'Biochimie', 'Professeur de Maladies Infectieuses': 'Maladies infectieuses',
    'Professeur de Chirurgie Cardio - vasculaire': 'Chirurgie cardio-vasculaire', 'Professeur de Cardiologie': 'Cardiologie',
    "Professeur d'Anatomie": None, "Professeur de l'Anatomie pathologique": 'Anatomie-pathologique',
    'Professeur de Gynécologie - Obstétrique': 'Gynécologie-Obstétrique', 'Professeur de Réanimation Médicale': 'Réanimation Médicale',
    'Professeur de P sychiatrie': 'Psychiatrie', 'Professor of Radiother apy': 'Radiothérapie', 'Professeur de Pé diatrie': 'Pédiatrie',
    'Professeur de Stomatologie et Chirurgie maxillo faciale': 'Stomatologie et chirurgie Maxillo-faciale',
    'Professeur de Pneumo-Phtisiologie': 'Pneumophtysiologie', 'Professeur de Médecine Interne': 'Médecine interne',
    'Professeur de Biophysique': None, 'Doyen de la Faculté de Médecine et de Pharmacie': None,
    'Professeur G· Anatomie - pathologique': 'Anatomie-pathologique', 'Professeur d’anatomo‐pathologie': 'Anatomie-pathologique',
    'Professeur G·$QDWRPLH Pathologique': 'Anatomie-pathologique', 'Professeur d ·$QDWRPLH': None, 'Professeur G•$QDWRPLH ': None,
    'Professeur G·2 ncologie médicale': 'Oncologie Médicale', 'Professeur G·+ ématologie clinique': 'Hématologie clinique',
    'Professeur GH O·HQVHLJQHPHQW VXSpULHXU GH 3pGLDW': 'Pédiatrie', 'Professeur GH O·HQVHLJQHPHQW VXSpULHXU GH *pQpWL': 'Génétique',
    'Professeur GH O·HQVHLJQHPHQW VXSpULHXU GH 1HXURO': 'Neurologie', 'ProfesseurdeNéphrologie': 'Néphrologie',
    'ProfesseurdeMédecineinterne': 'Médecine interne', 'Professeure de MédecineInterne': 'Médecine interne',
    'Professeur denéphrologie': 'Néphrologie', 'ProfesseurdeRhumatologie': 'Rhumatologie', 'Professeur d e Médecine interne': 'Médecine interne',
    'Professeur de pharmaco-toxicologie': 'Pharmacologie', "Professeur d'Histo - Embryo - Cytogénétique": None,
    'Professeur e n Histologie - Embryologie Cytogénétique': None, 'Professeur de P hysiologie': None, 'Professeur de Pharmacie': None,
    'Professeur d ·,QIRUPDWLTXH': None, 'Professor of computer science': None, 'Professeur de Sciences de gestion': None,
    'P.E.S de Chirurgie générale': 'Chirurgie générale', 'Professeur de Chirurgie Maxillo-Faciale et Esthétique': 'Stomatologie et chirurgie Maxillo-faciale',
    'Professor of Paediatrics': 'Pédiatrie', 'Professor Head of Cardiovascular Surgery Unit': 'Chirurgie cardio-vasculaire',
    'Professor of Obstetrics and Gynecology': 'Gynécologie-Obstétrique', 'Profess or of micro biology virology': 'Analyses biologies médicales',
    'Professor of Pediatric Critical Care Medicine': 'Anesthésie- Réanimation', 'Professeur de CCV – CHU MOHAMMED VI': 'Chirurgie cardio-vasculaire',
    'Professor of Pathological Anatomy': 'Anatomie-pathologique', 'Professeur d’Anathomie Pathologique': 'Anatomie-pathologique',
    'ProfesseurenCardiologie': 'Cardiologie', 'ProfesseurenMédecineInterne': 'Médecine interne', 'Professeur de R panimation médicale': 'Réanimation Médicale',
    'Professor of Anatomy': None, 'Profe sseur de Rhumatologie': 'Rhumatologie', 'Professeur de Gastrologie': 'Gastro-entérologie',
    'Professeur agrégé D’anatomie et Chirurgien plasticien': 'Chirurgie réparatrice',
    'Professeur d ·DQDWRPLH HW GH FKLUXUJLH SODVWLTXH H': 'Chirurgie réparatrice',
    'Professeur de O·DQDWRPLH SDWKRORJLTXH': 'Anatomie-pathologique', 'Prof esseure de Pneumo - phtisiologie.': 'Pneumophtysiologie',
    'ProfesseurdeChirurgieoto-rhino-laryngologie': 'Oto-rhino-laryngologie', 'Professeur de chirurgie p ediatrique': 'Chirurgie pédiatrique', 'Professeur dePédiatrie': 'Pédiatrie',
    'ProfesseurdeStomatologieetdeChirurgiemaxillo-facial': 'Stomatologie et chirurgie Maxillo-faciale',
    'Professeure en Microbiologie et Toxicologie Environnementale': 'Analyses biologies médicales',
    'Prrofesseur de e Dermatolo ogie et Véné érologie': 'Dermatologie', 'Professeur de Pédiat': 'Pédiatrie',
    'Professeur de Chirugie génerale': 'Chirurgie générale', 'Professeur agrégé d’Anes sthésie Re eanimatio on': 'Anesthésie- Réanimation',
    'Professeur agrégé é de Chirurg gie Générale': 'Chirurgie générale', 'Professeur agrégé de Chiirurgie Th Z horacique': 'Chirurgie Thoracique',
    'Professeu ur de Pédia atrie': 'Pédiatrie', 'Professeur agrégé de nép phrologie': 'Néphrologie', 'Professeur agrégée de néphorologie': 'Néphrologie',
    'Professeur de Neurochiru NT N urgie': 'Neurochirurgie', 'Professeur agrégée de Pn R neumo-ph htisiologie': 'Pneumophtysiologie',
    'Professeuragrégé enCardiologie': 'Cardiologie', 'Professeur en psychitarie': 'Psychiatrie', 'Professeur d’opthalmologie': 'Ophtalmologie',
    'Professeur d’agrégé d’ansthésie-réaniamtion': 'Anesthésie- Réanimation', 'Professeur de Pédiarie': 'Pédiatrie', 'Professeur de Radilogie': 'Radiologie',
    'Professeur agrégé d’Hémalogie': 'Hématologie clinique', 'Professeur agrégé en ortho-rhino-laryngologie': 'Oto-rhino-laryngologie',
    'Professeur agrégée de Pharmacologie-toxicologie': 'Pharmacologie', 'Professeur agrégé de Toxicologie': None,
    # pages de garde en arabe (texte tel qu'extrait, formes de présentation et lam-alif compris)
    'أستاذ في علم األمراض الجلدية': 'Dermatologie', 'أستاذ في علم الجراحة التقويمية': 'Chirurgie réparatrice',
    'أستاذ في علم أمراض النساء والتوليد': 'Gynécologie-Obstétrique', 'أستاذ في علم األمراض التنفسية': 'Pneumophtysiologie',
    'ﺃﺳﺗﺎﺫﺓ ﻓﻲ ﺍﻟﺗﺷﺭﻳﺢ ﺍﻟﻣﺭﺿﻲ': 'Anatomie-pathologique', 'ﺃﺳﺗﺎﺫ ﻓﻲ ﺃﻣﺭﺍﺽ ﺍﻟﺩﻡ ﺍﻟﺳﺭﻳﺭﻳﺔ': 'Hématologie clinique',
    'ﺃﺳﺗﺎﺫﺓ ﻣﺑﺭﺯﺓ ﻓﻲ ﻁﺏ ﺍﻻﻭﺭﺍﻡ ﻭﺍﻷﻧﻛﻭﻟﻭﺟﻳﺎ': 'Oncologie Médicale', 'ﺃﺳﺗﺎﺫﺓ ﻓﻲ ﻋﻠﻡ ﺍﻟﻌﻘﺎﻗﻳﺭ': 'Pharmacologie',
    'ﺃﺳﺘﺎﺫﺓ ﻓﻲ ﺟﺮﺍﺣﺔ ﺍﻟﻮﺟﻪ ﻭﺍﻟﻔﻜﻴﻦ ﻭﺍﻟﺘﺠﻤﻴﻞ': 'Stomatologie et chirurgie Maxillo-faciale',
    'ﺃﺳﺘﺎﺫ ﻣﺒﺮﺯ ﻓﻲ ﺟﺮﺍﺣﺔ ﺍﻟﻌﻈﺎﻡ ﻭﺍﻟﻤﻔﺎﺻﻞ': 'Traumatologie-orthopédie', 'أستاذ في جراحة العظام والمفاصل': 'Traumatologie-orthopédie',
    'أستاذة في طب العظام والمفاصل': 'Rhumatologie', 'أستاذ في الطب اإلشعاعي': 'Radiologie',
    'أستاذ في طب الأطفال': 'Pédiatrie', 'أستاذ في جراحة الأطفال': 'Chirurgie pédiatrique', 'أستاذ في أمراض الدم': 'Hématologie clinique',
    'أستاذ في علم التشريح': None,
    "Professeur agrégée d'anotomie-pathologie": 'Anatomie-pathologique', 'Professeur de Rumatologie': 'Rhumatologie',
    'Maître de conférence agrégé d’Ophatalmologie': 'Ophtalmologie', 'Professeur de l’’enseignem humatologie ment supérrieur de Rh': 'Rhumatologie',
    'Professeu urochirurg T ur de Neu gie': 'Neurochirurgie',
    'Professor of Haematology': 'Hématologie clinique', 'Professeur de Chirurgie Pédiarique': 'Chirurgie pédiatrique',
    "Professeur d'Écologie Humaine": None, 'Professe eur en Nép phrologie': 'Néphrologie', "Professeur d'Otho-rhino-laryngologie": 'Oto-rhino-laryngologie', 'Professeur de Neuroscience': None, 'Professeur de Neuropharmacologie': 'Pharmacologie',
}


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        bad = [(k, spe_of(k)[0], v) for k, v in LABEL_TESTS.items() if spe_of(k)[0] != v]
        print('\n'.join(f'ÉCHEC {k!r} → {got!r}, attendu {exp!r}' for k, got, exp in bad) or f'{len(LABEL_TESTS)} libellés OK')
        sys.exit(1 if bad else 0)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
