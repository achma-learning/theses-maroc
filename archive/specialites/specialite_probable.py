#!/usr/bin/env python3
"""Spécialité FMPM « probable » d'une thèse, déduite de son titre — une SUGGESTION, pas une donnée officielle.

Règles lisibles (pas d'apprentissage opaque) :
  1. mots-clés pondérés par spécialité (racines sans accents, début de mot) ;
  2. bonus fort pour « service / laboratoire / unité de <spécialité> » dans le titre ;
  3. optionnel : spécialités habituelles du rapporteur (apprises sur les thèses déjà classées) ;
  4. optionnel : ensemble autorisé (ex. catégorie These2.0 « Chirurgie » → spécialités de chirurgie).

    python3 archive/specialites/specialite_probable.py --evaluate    # précision sur les thèses déjà classées

Utilisé par export_non_classees.py. Stdlib seulement.
"""
import csv, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub('[’‘`´]', "'", s).replace('œ', 'oe').replace('æ', 'ae')


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


SPECIALITES = read(HERE / 'specialites-fmpm.csv')
OPTION = {r['Spécialité']: r['Option'] for r in SPECIALITES}

# Racines (sans accents) → poids. « a b » = expression. Une racine compte une fois par titre.
KW = {
    'Anesthésie- Réanimation': {'bloc operatoire': 3, 'septique': 2, 'sepsis': 2, 'coagulation': 1, 'don d\'organe': 3, 'prelevement d\'organes': 3, 'mort encephalique': 3, 'traumatises craniens': 1, 'anesthesiste': 3, 'perioperatoire': 3, 'per-operatoire': 2, 'peroperatoire': 2, 'salle de reveil': 3, 'surveillance post-interventionnelle': 3, 'hypothermie': 2, 'remplissage': 3, 'catecholamine': 3, 'noradrenaline': 3, 'voie veineuse centrale': 3, 'catheter': 1, 'pneumopathies acquises sous ventilation': 3, 'ventilation': 1, 'anesthes': 3, 'reanimation': 2, 'sedation': 2, 'analgesie': 2, 'intubation': 3, 'rachianesthes': 3,
                                'peridural': 3, 'curare': 3, 'douleur postoperatoire': 3, 'bloc nerveux': 3, 'bloc du': 2, 'echoguide': 1,
                                'ventilation mecanique': 2, 'choc septique': 2, 'etat de choc': 2, 'transfusion': 1, 'jeune preoperatoire': 3,
                                'nausees et vomissements postoperatoires': 3, 'intubation difficile': 3, 'ketamine': 3, 'propofol': 3, 'morphine': 2},
    'Cardiologie': {'aort': 1, 'cardiaque': 2, 'coeur': 3, 'electrocardiogra': 3, 'holter': 3, 'tamponnade': 3, 'souffle': 1, 'cardiolog': 3, 'cardiopathie': 3, 'infarctus': 3, 'coronar': 3, 'insuffisance cardiaque': 3, 'valvulopathie': 3,
                    'endocardite': 3, 'arythmie': 3, 'fibrillation auriculaire': 3, 'hypertension arterielle': 2, 'echocardiograph': 3,
                    'pericard': 3, 'cardiomyopathie': 3, 'angioplastie': 2, 'syndrome coronarien': 3, 'cardiovasculaire': 1,
                    'stimulateur cardiaque': 3, 'pacemaker': 3, 'embolie pulmonaire': 2, 'rhumatisme articulaire aigu': 2, 'hta': 2},
    'Dermatologie': {'dermato': 3, 'cutane': 2, 'psoriasis': 3, 'pemphig': 3, 'acne': 3, 'vitiligo': 3, 'eczema': 3, 'urticaire': 3,
                     'lepre': 3, 'mycosis fongoide': 3, 'alopecie': 3, 'toxidermie': 3, 'carcinome basocellulaire': 3, 'melanome': 2,
                     'kaposi': 3, 'dermatose': 3, 'pelade': 3, 'lichen': 3, 'leishmaniose cutanee': 3, 'genodermatose': 3, 'peau': 1},
    'Endocrinologie et Maladies Métaboliques': {'diabet': 3, 'thyroid': 2, 'goitre': 2, 'hypophys': 3, 'surrenal': 2, 'cushing': 3,
                     'obesite': 2, 'dyslipid': 2, 'hyperparathyroid': 2, 'acromegal': 3, 'insulin': 3, 'endocrin': 3, 'basedow': 3,
                     'hypothyroid': 3, 'hyperthyroid': 3, 'prolactin': 3, 'metabolique': 2, 'pied diabetique': 2, 'adenome hypophysaire': 2},
    'Gastro-entérologie': {'gastro-enterolog': 3, 'gastroenterolog': 3, 'hepat': 2, 'cirrhose': 3, 'hepatite': 2, 'endoscopie digestive': 3,
                     'crohn': 3, 'rectocolite': 3, 'mici': 3, 'ulcere gastr': 2, 'ulcere duoden': 2, 'pancreatite': 2,
                     'hemorragie digestive': 3, 'helicobacter': 3, 'maladie coeliaque': 3, 'oesophagite': 3, 'varices oesophag': 3,
                     'coloscopie': 3, 'fibroscopie': 2, 'cholangite': 2, 'reflux gastro': 2, 'colite': 2, 'digestive': 1, 'foie': 1},
    'Hématologie clinique': {'leucemie': 3, 'lymphome': 3, 'myelome': 3, 'anemie': 2, 'hemophilie': 3, 'thrombopenie': 2,
                     'drepanocyt': 3, 'thalassem': 3, 'myelodysplas': 3, 'hodgkin': 3, 'aplasie medullaire': 3, 'hemopathie': 3,
                     'purpura thrombopenique': 3, 'syndrome myeloproliferatif': 3, 'neutropenie': 2, 'hematolog': 3, 'hemostase': 2},
    'Médecine interne': {'auto-anticorps': 3, 'anticorps anti': 2, 'lupus': 3, 'sarcoidose': 3, 'vascularite': 3, 'behcet': 3, 'sclerodermie': 3, 'horton': 3,
                     'maladie systemique': 3, 'maladies systemiques': 3, 'fievre prolongee': 3, 'sjogren': 3, 'amylose': 3,
                     'medecine interne': 3, 'dermatomyosite': 3, 'polymyosite': 2, 'auto-immun': 2, 'syndrome des antiphospholipides': 3,
                     'still': 2, 'takayasu': 3, 'maladie de wegener': 3, 'granulomatose': 2, 'adenopathie': 1},
    'Médecine nucléaire': {'scintigraph': 3, 'iode radioactif': 3, 'iratherapie': 3, 'iode 131': 3, 'medecine nucleaire': 3,
                     'tep scan': 3, 'tomographie par emission': 3, 'radio-iode': 3, 'radioiode': 3, 'radiopharmaceutique': 3},
    'Médecine physique et réadaptation fonctionnelle': {'reeducation': 3, 'readaptation': 3, 'handicap': 2, 'kinesither': 3,
                     'hemiplegi': 2, 'appareillage': 3, 'medecine physique': 3, 'paralysie cerebrale': 2, 'infirmite motrice': 2,
                     'amputation': 1, 'spasticite': 3, 'toxine botulique': 2, 'autonomie': 1},
    'Médecine communautaire': {'sante publique': 3, 'enquete': 1, 'connaissances': 1, 'attitudes': 1, 'pratiques': 1, 'prevalence': 1,
                     'epidemiolog': 1, 'depistage': 1, 'milieu scolaire': 3, 'population': 1, 'couverture vaccinale': 3,
                     'qualite de vie': 1, 'satisfaction': 2, 'perception': 2, 'etudiants': 2, 'medecins generalistes': 2,
                     'centres de sante': 3, 'soins de sante primaires': 3, 'professionnels de sante': 2, 'facteurs de risque': 1,
                     'education': 1, 'region de marrakech': 1, 'province': 1, 'milieu rural': 2, 'evaluation de la qualite': 2},
    'Maladies infectieuses': {'vih': 3, 'sida': 3, 'tuberculose': 2, 'paludisme': 3, 'brucellose': 3, 'leishmaniose': 2, 'infection': 1,
                     'typhoide': 3, 'rage': 2, 'covid': 2, 'sars-cov': 2, 'meningite': 2, 'tetanos': 3, 'leptospirose': 3, 'rickettsiose': 3,
                     'infectieuse': 2, 'hepatite virale': 2, 'zona': 2, 'bacteriemie': 2, 'sepsis': 1, 'fievre boutonneuse': 3,
                     'maladies infectieuses': 3, 'antiretrovira': 3, 'hydatidose': 1},
    'Médecine Légale': {'medico-legal': 3, 'medecine legale': 3, 'autopsie': 3, 'certificat medical': 3, 'violence': 2,
                     'agression sexuelle': 3, 'violences sexuelles': 3, 'mort subite': 2, 'deces': 1, 'responsabilite medicale': 3,
                     'thanatolog': 3, 'expertise': 2, 'maltraitance': 2, 'pendaison': 3, 'identification': 1, 'erreur medicale': 2},
    'Néphrologie': {'insuffisance renale': 3, 'hemodialys': 3, 'dialyse': 3, 'glomerul': 3, 'nephropathie': 3, 'transplantation renale': 3,
                     'greffe renale': 3, 'syndrome nephrotique': 3, 'nephrolog': 3, 'maladie renale chronique': 3, 'nephrite': 3,
                     'ponction biopsie renale': 3, 'fistule arterio-veineuse': 1, 'hemodialyse': 3, 'renale': 1},
    'Neurologie': {'epilep': 3, 'accident vasculaire cerebral': 3, 'avc': 3, 'sclerose en plaques': 3, 'parkinson': 3, 'myasthenie': 3,
                     'neuropathie': 3, 'guillain': 3, 'demence': 3, 'alzheimer': 3, 'migraine': 3, 'cephalee': 2, 'myopathie': 2,
                     'polyradiculo': 3, 'neurolog': 3, 'encephalite': 2, 'sclerose laterale': 3, 'thrombophlebite cerebrale': 3,
                     'thrombose veineuse cerebrale': 3, 'neuromyelite': 3, 'dystonie': 3, 'mouvements anormaux': 3, 'ataxie': 3,
                     'neurodegener': 3, 'myelite': 2, 'demyelinis': 3, 'ischemique cerebral': 2, 'thrombolyse': 2},
    'Oncologie Médicale': {'cancer': 2, 'carcinome': 2, 'chimiotherap': 3, 'metasta': 2, 'adenocarcinome': 2, 'oncolog': 3,
                     'therapie ciblee': 3, 'immunotherap': 2, 'hormonotherap': 3, 'tumeur maligne': 2, 'tumeurs malignes': 2,
                     'neoplas': 2, 'sarcome': 1, 'soins palliatifs': 3, 'cancer du sein': 1, 'trastuzumab': 3, 'neutropenie febrile': 2},
    'Pédiatrie': {'congenital': 2, 'vaccinale': 2, 'enfants': 2, 'scolaire': 1, 'neonatale': 3, 'nephrotique de l\'enfant': 3, 'puericult': 3, 'enfant': 2, 'nourrisson': 3, 'neonat': 3, 'nouveau-ne': 3, 'nouveaux-nes': 3, 'pediatr': 3, 'premature': 3,
                     'infantile': 2, 'adolescent': 1, 'mucoviscidose': 3, 'bronchiolite': 3, 'malnutrition': 3, 'rachitisme': 3,
                     'convulsions febriles': 3, 'ictere neonatal': 3, 'detresse respiratoire du nouveau': 3, 'kawasaki': 3,
                     'vaccination': 1, 'allaitement': 2, 'croissance': 1, 'puberte': 2, 'cardiopathies congenitales': 2},
    'Psychiatrie': {'depress': 3, 'anxi': 2, 'schizophren': 3, 'psychiatr': 3, 'suicid': 3, 'addiction': 3, 'toxicomanie': 3,
                     'burn-out': 3, 'burnout': 3, 'stress': 2, 'sante mentale': 3, 'bipolaire': 3, 'psychotrope': 3, 'cannabis': 3,
                     'tabagisme': 1, 'psychotique': 3, 'troubles mentaux': 3, 'troubles anxieux': 3, 'insomnie': 2, 'alcool': 2,
                     'psychosociale': 2, 'psychologique': 2, 'stress post-traumatique': 3, 'troubles du comportement alimentaire': 3},
    'Pédopsychiatrie': {'autisme': 3, 'autistique': 3, 'tdah': 3, 'hyperactivite': 3, 'pedopsychiatr': 3, 'troubles des apprentissages': 3,
                     'dyslexie': 3, 'troubles du spectre': 3, 'enuresie': 2},
    'Pneumophtysiologie': {'thorax': 1, 'poumon': 2, 'respiratoire': 2, 'bronchectasie': 3, 'tuberculose multiresistante': 3, 'asthme': 3, 'bpco': 3, 'bronchopneumopathie chronique': 3, 'tuberculose pulmonaire': 3, 'pneumopathie': 3,
                     'pleur': 2, 'pulmonaire': 2, 'bronch': 2, 'apnee du sommeil': 3, 'fibrose pulmonaire': 3, 'spirometr': 3,
                     'pneumolog': 3, 'dilatation des bronches': 3, 'pneumothorax': 1, 'insuffisance respiratoire': 2, 'sarcoidose thoracique': 2,
                     'tabac': 1, 'cancer bronchique': 2, 'cancer du poumon': 2, 'tuberculeuse': 2},
    'Radiologie': {'imagerie': 3, 'irm': 3, 'scanner': 2, 'tdm': 3, 'tomodensitometr': 3, 'echograph': 2, 'radiolog': 3,
                     'radiographie': 2, 'angioscanner': 3, 'apport de l\'imagerie': 3, 'aspects radiologiques': 3, 'radiologie interventionnelle': 3,
                     'mammograph': 3, 'doppler': 2, 'uro-scanner': 3, 'arthro-irm': 3, 'embolisation': 2, 'imagerie par resonance': 3},
    'Radiothérapie': {'radiotherap': 3, 'curietherap': 3, 'irradiation': 3, 'radio-chimiotherap': 3, 'radiochimiotherap': 3,
                     'radiotherapie conformationnelle': 3, 'dosimetr': 3, 'toxicite radique': 3, 'radique': 2},
    'Réanimation Médicale': {'reanimation medicale': 4, 'soins intensifs': 2, 'unite de soins intensifs': 2, 'defaillance multiviscerale': 3},
    'Rhumatologie': {'polyarthrite': 3, 'spondylarthrite': 3, 'arthrose': 3, 'goutte': 2, 'osteoporose': 3, 'rhumat': 3, 'lombalgie': 3,
                     'sacro-iliite': 3, 'spondylodiscite': 2, 'rhumatisme': 2, 'arthrite': 2, 'fibromyalgie': 3, 'paget': 2,
                     'densitometrie': 3, 'lombosciatique': 2, 'algodystrophie': 3, 'tendinopathie': 1},
    'Chirurgie cardio-vasculaire': {'chirurgie cardiaque': 3, 'pontage aorto-coronarien': 3, 'remplacement valvulaire': 3,
                     'circulation extracorporelle': 3, 'cec': 2, 'chirurgie cardio': 3, 'commissurotomie': 3, 'cardio-vasculaire': 2,
                     'valve mecanique': 3, 'protheses valvulaires': 3, 'dissection aortique': 2},
    'Chirurgie Vasculaire Périphirique': {'anevrysme de l\'aorte': 3, 'anevrysme': 2, 'arteriopathie': 3, 'arterite': 3,
                     'ischemie aigue': 3, 'varices': 3, 'carotid': 2, 'vasculaire peripherique': 3, 'chirurgie vasculaire': 3,
                     'thrombose veineuse': 1, 'acces vasculaire': 2, 'faux anevrysme': 3, 'endarteriectomie': 3, 'pontage femoro': 3,
                     'ischemie critique': 3, 'traumatismes vasculaires': 3},
    'Chirurgie générale': {'pancreatite': 2, 'splenectomie': 3, 'rate ': 1, 'kyste du pancreas': 3, 'pseudokyste': 3, 'splenomegal': 3, 'rate': 2, 'intestin grele': 3, 'grele': 2, 'tumeurs stromales': 3, 'gist': 3, 'biliaire': 2, 'voies biliaires': 3, 'kyste hydatique': 2, 'chirurgicale': 1, 'chirurgie': 1, 'mesentere': 3, 'volvulus': 3, 'hepatectomie': 3, 'hepatique': 1, 'colique': 1, 'anal': 2, 'proctolog': 3, 'pariet': 2, 'appendicite': 3, 'appendicectomie': 3, 'cholecyst': 3, 'lithiase biliaire': 3, 'lithiase de la voie biliaire': 3,
                     'hernie': 2, 'eventration': 3, 'occlusion': 3, 'peritonite': 3, 'kyste hydatique du foie': 3, 'chirurgie digestive': 3,
                     'chirurgie viscerale': 3, 'colectomie': 3, 'laparoscop': 2, 'coelioscop': 2, 'sigmoid': 2, 'hydatique': 1,
                     'cancer gastrique': 2, 'cancer de l\'estomac': 2, 'cancer du colon': 2, 'cancer du rectum': 2, 'cancer colorectal': 2,
                     'pancreas': 1, 'chirurgie generale': 3, 'gastrectomie': 3, 'abdomen aigu': 3, 'traumatismes abdominaux': 3,
                     'contusions abdominales': 3, 'plaies abdominales': 3, 'fistule anale': 3, 'hemorroides': 3, 'sinus pilonidal': 3,
                     'chirurgie bariatrique': 3, 'sleeve': 3, 'oesophagectomie': 3, 'duodenopancreatectomie': 3, 'stomie': 2,
                     'thyroidectomie': 2, 'cholangiocarcinome': 1, 'post-operatoire': 1, 'postoperatoire': 1},
    'Chirurgie pédiatrique': {'chirurgie pediatrique': 4, 'invagination intestinale': 3, 'hypospadias': 3, 'stenose du pylore': 3,
                     'stenose hypertrophique du pylore': 3, 'malformation anorectale': 3, 'malformations anorectales': 3,
                     'hirschsprung': 3, 'cryptorchidie': 3, 'ectopie testiculaire': 3, 'atresie de l\'oesophage': 3, 'atresie': 2,
                     'hernie diaphragmatique': 2, 'hydronephrose congenitale': 2, 'syndrome de jonction': 2, 'nephroblastome': 3,
                     'neuroblastome': 2, 'torsion du testicule': 2, 'brulures chez l\'enfant': 2, 'corps etrangers': 1},
    'Chirurgie réparatrice': {'brule': 3, 'brulure': 3, 'lambeau': 3, 'lambeaux': 3, 'chirurgie plastique': 3, 'esthetique': 3,
                     'cicatrice': 2, 'greffe de peau': 3, 'reconstruction mammaire': 3, 'chirurgie reparatrice': 3, 'fente labio': 2,
                     'escarre': 3, 'perte de substance': 3, 'cheloide': 3, 'liposuccion': 3, 'abdominoplastie': 3, 'rhinoplastie': 2},
    'Chirurgie Thoracique': {'chirurgie thoracique': 4, 'pneumothorax': 2, 'thoracoscop': 3, 'kyste hydatique du poumon': 3,
                     'kyste hydatique pulmonaire': 3, 'mediastin': 3, 'empyeme': 3, 'pleurectomie': 3, 'lobectomie': 3, 'thoracotomie': 3,
                     'traumatismes thoraciques': 3, 'traumatisme thoracique': 3, 'thoracique': 2, 'pectus': 3, 'thymome': 3,
                     'hemothorax': 3, 'pleuresie purulente': 2, 'nodule pulmonaire': 2},
    'Gynécologie-Obstétrique': {'cervical': 1, 'dysplasie': 2, 'col de l\'uterus': 3, 'pelvien': 2, 'annex': 2, 'kyste de l\'ovaire': 3, 'trompe': 3, 'hysteroscop': 3, 'colposcop': 3, 'mammographie': 1, 'grossesse': 3, 'accouchement': 3, 'cesarienne': 3, 'obstetric': 3, 'gynecolog': 3, 'uterus': 3, 'uterin': 3,
                     'ovaire': 3, 'ovarien': 3, 'col uterin': 3, 'endometr': 3, 'placenta': 3, 'preeclampsie': 3, 'pre-eclampsie': 3,
                     'eclampsie': 3, 'menopause': 3, 'fibrome': 3, 'myome': 3, 'avortement': 3, 'post-partum': 3, 'parturiente': 3,
                     'prenatal': 3, 'mort foetale': 3, 'mort in utero': 3, 'infertilite': 3, 'contraception': 3, 'maternite': 3,
                     'maternelle': 2, 'femme enceinte': 3, 'femmes enceintes': 3, 'gestationnel': 3, 'hysterectomie': 3, 'vulv': 3,
                     'vagin': 3, 'foetal': 2, 'foetus': 2, 'perinatal': 2, 'cancer du sein': 2, 'tumeurs du sein': 2, 'sein': 1,
                     'mammaire': 1, 'grossesse extra-uterine': 3, 'dystocie': 3, 'hemorragie de la delivrance': 3, 'gemellaire': 3,
                     'siege': 2, 'menace d\'accouchement': 3, 'rupture prematuree': 3, 'mole hydatiforme': 3, 'prolapsus genital': 3},
    "Médecine d'urgence et de catastrophes": {'urgences': 2, 'urgence': 1, 'polytraumatis': 3, 'samu': 3, 'prehospital': 3, 'triage': 3,
                     'catastrophe': 3, 'medecine d\'urgence': 3, 'arret cardio': 3, 'reanimation cardiopulmonaire': 3, 'accidents de la voie publique': 2,
                     'accidents de la circulation': 2, 'intoxication': 1, 'envenimation': 2, 'piqures de scorpion': 2, 'morsures': 2},
    'Neurochirurgie': {'glio': 3, 'ependymome': 3, 'schwannome': 2, 'neurinome': 3, 'cranien': 2, 'crane': 3, 'intracranien': 3, 'cerebral': 1, 'moelle': 2, 'sciatique': 1, 'vertebr': 2, 'disc': 1, 'neurochirurg': 4, 'hydrocephal': 3, 'meningiome': 3, 'gliome': 3, 'tumeur cerebrale': 3, 'tumeurs cerebrales': 3,
                     'hematome sous-dural': 3, 'hematome extradural': 3, 'hernie discale': 3, 'traumatisme cranien': 3, 'traumatismes craniens': 3,
                     'traumatismes cranio': 3, 'spina bifida': 3, 'medullaire': 2, 'craniostenose': 3, 'anevrysme cerebral': 3,
                     'anevrysmes intracraniens': 3, 'malformation de chiari': 3, 'adenome hypophysaire': 1, 'abces cerebral': 3,
                     'tumeurs intramedullaires': 3, 'canal lombaire etroit': 3, 'rachis cervical': 2, 'traumatismes du rachis': 2,
                     'craniopharyngiome': 3, 'medulloblastome': 3, 'derivation ventriculo': 3, 'neuronavigation': 3, 'cranio-encephalique': 3},
    'Ophtalmologie': {'ophtalm': 3, 'cataracte': 3, 'glaucome': 3, 'retin': 3, 'uveite': 3, 'kerat': 3, 'strabisme': 3, 'oculaire': 3,
                     'orbite': 2, 'orbitaire': 3, 'cornee': 3, 'myopie': 3, 'vision': 2, 'visuel': 2, 'paupiere': 3, 'conjonctiv': 3,
                     'retinoblastome': 3, 'decollement de retine': 3, 'chalazion': 3, 'cecite': 3, 'refraction': 3, 'oeil': 3, 'yeux': 3,
                     'lacrymal': 3, 'nerf optique': 3, 'ptosis': 3, 'amblyopie': 3, 'vitre': 2, 'macula': 3},
    'Oto-rhino-laryngologie': {'tympan': 3, 'cordes vocales': 3, 'nasosinus': 3, 'naso-sinus': 3, 'thyreoglosse': 3, 'endonasal': 3, 'osteomeninge': 3, 'voies aeriennes superieures': 3, 'larynx': 3, 'mastoid': 3, 'rocher': 2, 'cervicale': 1, 'otospongiose': 3, 'paralysie faciale': 2, 'oto-': 3, 'orl': 3, 'otite': 3, 'rhino': 2, 'laryng': 3, 'pharyn': 3, 'surdite': 3, 'sinus': 2, 'sinusite': 3,
                     'cholesteatome': 3, 'amygdal': 3, 'cavum': 3, 'nasopharyn': 3, 'parotid': 3, 'oreille': 3, 'cervico-facial': 3,
                     'cophose': 3, 'implant cochleaire': 3, 'epistaxis': 3, 'polypose naso': 3, 'fosses nasales': 3, 'trachéotomie': 3,
                     'tracheotomie': 3, 'adenoidectomie': 3, 'vertige': 2, 'acouphene': 3, 'audiolog': 3, 'thyroidectomie': 1,
                     'cou': 1, 'glandes salivaires': 2, 'corps etrangers des voies aeriennes': 3, 'dysphonie': 3, 'oesophage': 1},
    'Urologie': {'cryptorchidie': 2, 'orchi': 2, 'epididym': 3, 'circoncision': 2, 'ureter': 3, 'uretero': 3, 'double j': 3, 'sonde jj': 3, 'bricker': 3, 'cystoscop': 3, 'genitaux externes': 3, 'renoscop': 3, 'pyelo': 3, 'bourses': 2, 'hematurie': 3, 'retention urinaire': 3, 'stenose de l\'uretre': 3, 'vessie neurologique': 3, 'urolog': 3, 'prostat': 3, 'vessie': 3, 'vesical': 3, 'lithiase urinaire': 3, 'lithiase renale': 3, 'calcul': 2,
                     'tumeur du rein': 3, 'tumeurs du rein': 3, 'cancer du rein': 3, 'testicul': 2, 'varicocele': 3, 'uretr': 3, 'nephrectomie': 3,
                     'cystectomie': 3, 'incontinence urinaire': 2, 'hypertrophie benigne de la prostate': 3, 'urinaire': 2, 'scrotal': 3,
                     'penis': 3, 'penien': 3, 'priapisme': 3, 'endo-urolog': 3, 'ureteroscop': 3, 'nephrolithotomie': 3, 'hydronephrose': 2,
                     'syndrome de la jonction': 2, 'traumatismes du rein': 3, 'dysfonction erectile': 3, 'carcinome urothelial': 3, 'rein': 1},
    'Traumatologie-orthopédie': {'amput': 2, 'ongle incarne': 3, 'ewing': 2, 'banque d\'os': 3, 'membre': 2, 'osseu': 2, 'os ': 1, 'digital': 2, 'doigt': 3, 'revascularisation': 1, 'achille': 3, 'rotule': 3, 'jambe': 3, 'avant-bras': 3, 'cubitus': 3, 'ulna': 3, 'tibial': 3, 'calcaneum': 3, 'scaphoide': 3, 'astragale': 3, 'plateau tibial': 3, 'membre inferieur': 2, 'membre superieur': 2, 'sport': 1, 'fracture': 3, 'luxation': 3, 'orthoped': 3, 'traumatolog': 3, 'prothese totale': 3, 'arthroplast': 3,
                     'ligament croise': 3, 'osteosynthese': 3, 'pseudarthrose': 3, 'entorse': 3, 'pied bot': 3, 'scoliose': 3, 'tendon': 2,
                     'osteomyelite': 2, 'menisque': 3, 'epaule': 3, 'hanche': 3, 'genou': 3, 'coude': 3, 'poignet': 3, 'cheville': 3,
                     'femur': 3, 'femoral': 2, 'tibia': 3, 'humerus': 3, 'radius': 3, 'clavicule': 3, 'rachis': 1, 'main': 1,
                     'arthroscop': 3, 'enclouage': 3, 'fixateur externe': 3, 'tumeurs osseuses': 2, 'osteosarcome': 2, 'polytraumatise': 1,
                     'plaies de la main': 3, 'traumatismes de la main': 3, 'coiffe des rotateurs': 3, 'genu': 3, 'hallux': 3, 'osteotomie': 3,
                     'osteonecrose': 3, 'arthrite septique': 2, 'paralysie obstetricale': 2, 'cotyle': 3, 'bassin': 2, 'malleol': 3},
    'Stomatologie et chirurgie Maxillo-faciale': {'maxillo': 3, 'stomatolog': 3, 'dentaire': 3, 'mandibul': 3, 'fente labio-palatine': 3,
                     'cavite buccale': 3, 'buccal': 3, 'bucco': 3, 'glandes salivaires': 1, 'face': 2, 'facial': 2, 'faciale': 2,
                     'ameloblastome': 3, 'kyste odontogene': 3, 'odonto': 3, 'langue': 2, 'levre': 3, 'traumatismes faciaux': 3,
                     'fractures du massif facial': 3, 'cellulite cervico-faciale': 3, 'cellulites cervico-faciales': 3, 'noma': 3,
                     'articulation temporo-mandibulaire': 3, 'dents': 3, 'parodont': 3, 'carie': 3, 'orthodont': 3},
    'Anatomie-pathologique': {'anatomopatholog': 3, 'anatomo-patholog': 3, 'immunohistochim': 3, 'histolog': 2, 'histopatholog': 3,
                     'cytolog': 2, 'profil anatomopathologique': 3, 'aspects anatomopathologiques': 3, 'etude histologique': 3,
                     'anatomie pathologique': 3, 'biopsie': 1, 'cytoponction': 2, 'frottis': 2, 'classification histolog': 3},
    'Analyses biologies médicales': {'auto-anticorps': 2, 'anticorps': 1, 'profil microbiolog': 3, 'microbiologique': 3, 'antifongique': 3, 'souches': 3, 'isolees': 2, 'prelevements': 2, 'culture': 1, 'bacteriolog': 3, 'microbiolog': 3, 'parasitolog': 3, 'antibioresistance': 3, 'resistance aux antibiotiques': 3,
                     'hemoculture': 3, 'ecbu': 3, 'biologique': 2, 'laboratoire': 2, 'mycolog': 3, 'serolog': 3, 'bmr': 3, 'germe': 2,
                     'bacterie': 3, 'bacteries multiresistantes': 3, 'klebsiella': 3, 'staphylocoque': 3, 'pseudomonas': 3, 'acinetobacter': 3,
                     'escherichia': 3, 'enterobacter': 3, 'candida': 3, 'parasite': 3, 'parasitose': 3, 'portage': 2, 'antibiogramme': 3,
                     'beta-lactamase': 3, 'blse': 3, 'carbapenem': 3, 'immunolog': 2, 'virolog': 3, 'pcr': 2, 'biologie': 2, 'hemogramme': 2,
                     'profil bacteriologique': 3, 'ecologie bacterienne': 3, 'infections nosocomiales': 2, 'nosocomial': 2, 'hydatidose': 1},
    'Biochimie': {'biochim': 3, 'dosage': 2, 'marqueur': 2, 'vitamine d': 2, 'enzym': 2, 'electrophorese': 3, 'proteinurie': 1,
                     'bilan lipidique': 3, 'hemoglobine glyquee': 2, 'troponine': 2, 'acide urique': 2, 'ferritine': 2, 'carence': 2,
                     'stress oxydant': 3, 'oligo-elements': 3, 'zinc': 2, 'vitamine': 2, 'iode': 1},
    'Génétique': {'genetique': 3, 'mutation': 3, 'chromosom': 3, 'caryotype': 3, 'trisomie': 3, 'consanguin': 3, 'hereditaire': 2,
                     'genotyp': 3, 'polymorphisme': 3, 'syndrome de down': 3, 'conseil genetique': 3, 'genomique': 3, 'adn': 2,
                     'syndrome de turner': 3, 'x fragile': 3, 'maladies rares': 2, 'sequencage': 3, 'malformati': 1},
    'Pharmacologie': {'pharmacolog': 3, 'pharmacovigilance': 3, 'medicament': 3, 'prescription': 2, 'effets indesirables': 3,
                     'automedication': 3, 'toxicolog': 3, 'intoxication': 2, 'plantes medicinales': 3, 'phytotherap': 3, 'antibiotherapie': 2,
                     'iatrogen': 3, 'observance': 2, 'pharmacie': 2, 'generiques': 3, 'posologie': 3, 'interactions medicamenteuses': 3,
                     'centre anti-poison': 3, 'antipoison': 3, 'pharmacocinetique': 3, 'dosage plasmatique': 2, 'medicaments': 3},
}

# « service / laboratoire / unité … de X » : racines qui désignent le service lui-même (bonus fort).
SERVICE = {
    'Anesthésie- Réanimation': ['anesthes', 'reanimation chirurgicale', 'reanimation polyvalente', 'reanimation'],
    'Cardiologie': ['cardiolog'], 'Dermatologie': ['dermatolog'], 'Endocrinologie et Maladies Métaboliques': ['endocrinolog'],
    'Gastro-entérologie': ['gastro-enterolog', 'gastroenterolog', 'hepato-gastro', 'hepato gastro'], 'Hématologie clinique': ['hematolog'],
    'Médecine interne': ['medecine interne'], 'Médecine nucléaire': ['medecine nucleaire'],
    'Médecine physique et réadaptation fonctionnelle': ['medecine physique', 'reeducation'],
    'Médecine communautaire': ['sante publique', 'epidemiologie', 'medecine communautaire'],
    'Maladies infectieuses': ['maladies infectieuses'], 'Médecine Légale': ['medecine legale'],
    'Néphrologie': ['nephrolog', 'hemodialyse', 'dialyse'], 'Neurologie': ['neurologie'], 'Oncologie Médicale': ['oncolog'],
    'Pédiatrie': ['pediatrie', 'neonatolog', 'reanimation pediatrique', 'reanimation neonatale'], 'Psychiatrie': ['psychiatr'],
    'Pédopsychiatrie': ['pedopsychiatr'], 'Pneumophtysiologie': ['pneumolog', 'pneumo-phtisiolog', 'pneumophtisiolog'],
    'Radiologie': ['radiolog'], 'Radiothérapie': ['radiotherap'], 'Réanimation Médicale': ['reanimation medicale'],
    'Rhumatologie': ['rhumatolog'], 'Chirurgie cardio-vasculaire': ['chirurgie cardio', 'chirurgie cardiaque'],
    'Chirurgie Vasculaire Périphirique': ['chirurgie vasculaire'],
    'Chirurgie générale': ['chirurgie generale', 'chirurgie viscerale', 'chirurgie digestive'],
    'Chirurgie pédiatrique': ['chirurgie pediatrique', 'chirurgie infantile'],
    'Chirurgie réparatrice': ['chirurgie plastique', 'chirurgie reparatrice', 'brules', 'brulés'],
    'Chirurgie Thoracique': ['chirurgie thoracique'], 'Gynécologie-Obstétrique': ['gynecolog', 'obstetri', 'maternite'],
    "Médecine d'urgence et de catastrophes": ['urgences'], 'Neurochirurgie': ['neurochirurg'], 'Ophtalmologie': ['ophtalmolog'],
    'Oto-rhino-laryngologie': ['orl', 'oto-rhino'], 'Urologie': ['urolog'], 'Traumatologie-orthopédie': ['traumatolog', 'orthoped'],
    'Stomatologie et chirurgie Maxillo-faciale': ['maxillo', 'stomatolog'], 'Anatomie-pathologique': ['anatomie patholog', 'anatomopatholog'],
    'Analyses biologies médicales': ['microbiolog', 'bacteriolog', 'parasitolog', 'virolog', 'immunolog', 'biologie medicale', 'hematologie biologique'],
    'Biochimie': ['biochim'], 'Génétique': ['genetique'], 'Pharmacologie': ['pharmacolog', 'pharmacovigilance', 'toxicolog', 'anti-poison', 'antipoison'],
}
SERVICE_RE = re.compile(r"(?:service|laboratoire|unite|departement|pole|centre)s?\s+(?:de\s+|d'|des\s+|du\s+)(?:la\s+|l')?(.{0,45})")


def _rx(stem):
    return re.compile(r"(?:^|[^a-z0-9])" + re.escape(stem))


KW_RX = {spe: [(_rx(norm(k)), norm(k), w) for k, w in d.items()] for spe, d in KW.items()}
SV_RX = {spe: [_rx(norm(k)) for k in l] for spe, l in SERVICE.items()}
assert set(KW) == set(OPTION) and set(SERVICE) == set(OPTION), 'chaque spécialité de la liste doit avoir ses règles'


def guess(title, allowed=None, rapp_prior=None):
    """→ (spécialité, option, confiance, indices) ; spécialité '' si aucun indice."""
    t = ' ' + norm(title) + ' '
    score, ev = defaultdict(float), defaultdict(list)
    for spe, rules in KW_RX.items():
        for rx, k, w in rules:
            if rx.search(t):
                score[spe] += w; ev[spe].append(k)
    services = [m.group(1) for m in SERVICE_RE.finditer(t)]
    served = set()
    for chunk in services:
        for spe, rxs in SV_RX.items():
            if any(rx.search(' ' + chunk) for rx in rxs):
                score[spe] += 6; ev[spe].append('service'); served.add(spe)
    if served:                                   # « service de neurochirurgie » l'emporte sur « service … réanimation » plus loin
        for spe in list(score):
            if spe not in served:
                score[spe] *= 0.6
    child = re.search(r"(?:^|[^a-z])(enfant|nourrisson|nouveau-ne|nouveaux-nes|neonat|pediatri|infantile|chez l'enfant)", t)
    if child:                                    # pathologie chirurgicale de l'enfant → chirurgie pédiatrique
        surg = max((v for k, v in score.items() if OPTION[k] == 'Spécialités de chirurgie' and k != 'Gynécologie-Obstétrique'), default=0)
        if surg >= 2 and 'Chirurgie pédiatrique' not in served:
            score['Chirurgie pédiatrique'] += surg + 1; ev['Chirurgie pédiatrique'].append('enfant + chirurgie')
    if rapp_prior:
        for spe, share in rapp_prior.items():
            score[spe] += 4 * share
            if share >= 0.5:
                ev[spe].append(f'rapporteur {share:.0%}')
    if allowed is not None:
        score = defaultdict(float, {k: v for k, v in score.items() if k in allowed})
    ranked = sorted(score.items(), key=lambda kv: -kv[1])
    if not ranked or ranked[0][1] <= 0:
        return '', '', '', ''
    best, s1 = ranked[0]
    s2 = ranked[1][1] if len(ranked) > 1 else 0
    margin = s1 - s2
    strong_rapp = rapp_prior and rapp_prior.get(best, 0) >= 0.7
    if (best in served and margin >= 2) or (s1 >= 6 and margin >= 3) or (strong_rapp and margin >= 2):
        conf = 'élevée'
    elif s1 >= 3 and margin >= 1.5:
        conf = 'moyenne'
    else:
        conf = 'faible'
    return best, OPTION[best], conf, ', '.join(dict.fromkeys(ev[best]))


# ---- rapporteur → spécialités habituelles (comme nameKey/personGroup de la page) -------------------------
NAME_DROP = re.compile(r"\b(?:co[- ]?(?:directeur|rapporteur|encadrant)(?:\s+de\s+th[eè]se)?|encadrant|pr|prof|professeur|dr|docteur|mr|mme|mlle)\b\.?", re.I)


def person(s):
    k = re.sub(r"[.,:'()-]", ' ', NAME_DROP.sub(' ', norm(s)))
    return ' '.join(sorted(w for w in k.split() if len(w) > 1))


def rapp_priors(pairs, min_n=3):
    """pairs = [(rapporteur, spécialité)] → {personne: {spécialité: part}} pour les rapporteurs avec ≥ min_n thèses."""
    c = defaultdict(Counter)
    for r, spe in pairs:
        if r and spe:
            c[person(r)][spe] += 1
    return {p: {s: n / sum(cnt.values()) for s, n in cnt.items()} for p, cnt in c.items() if sum(cnt.values()) >= min_n}


def loo_prior(priors_counts, who, spe):
    """Prior du rapporteur sans la thèse évaluée (validation honnête)."""
    cnt = Counter(priors_counts.get(who, {}))
    if spe in cnt:
        cnt[spe] -= 1
    total = sum(cnt.values())
    return {s: n / total for s, n in cnt.items() if n > 0} if total >= 3 else None


# ---- évaluation sur les thèses déjà classées ------------------------------------------------------------
def evaluate():
    archive = HERE.parent
    table = defaultdict(dict)
    for r in read(HERE / 'correspondance-specialites.csv'):
        table[r['Source']][norm(r['Libellé source'])] = r['Spécialité FMPM']
    sets = {}
    fes_titles = {r['PDF (texte intégral)']: r['Titre'] for r in read(archive / 'fmpdf' / 'theses-fmpf-2007-2026.csv')}
    fes = [(fes_titles.get(r['PDF (texte intégral)'], ''), table['FMP Fès (CDIM)'].get(norm(r['Spécialité']), ''), r['Rapporteur'])
           for r in read(archive / 'fmpdf' / 'theses-fmpf-2007-2026-specialites.csv')]
    sets['Fès (spécialité CDIM)'] = [x for x in fes if x[0] and x[1]]
    t2 = [(r['Titre (These2.0)'], table['These2.0 (FMPM)'].get(norm(r['Catégorie'].split(' > ')[-1]), ''), r['Rapporteur'])
          for r in read(archive / 'fmpm' / 'these2-fmpm-2006-2024.csv')]
    sets['FMPM (catégorie These2.0)'] = [x for x in t2 if x[0] and x[1]]
    for name, rows in sets.items():
        counts = defaultdict(Counter)
        for _, spe, r in rows:
            if r:
                counts[person(r)][spe] += 1
        for use_rapp in (False, True):
            by_conf, tot = defaultdict(lambda: [0, 0]), [0, 0]
            for title, spe, r in rows:
                prior = loo_prior(counts, person(r), spe) if use_rapp and r else None
                g, _, conf, _ = guess(title, rapp_prior=prior)
                conf = conf or 'aucune'
                by_conf[conf][1] += 1; by_conf[conf][0] += g == spe
                tot[1] += 1; tot[0] += g == spe
            label = 'titre + rapporteur' if use_rapp else 'titre seul'
            print(f'\n{name} — {label} : {tot[0]}/{tot[1]} justes ({tot[0] / tot[1]:.0%})')
            for conf in ('élevée', 'moyenne', 'faible', 'aucune'):
                ok, n = by_conf[conf]
                if n:
                    print(f'  {conf:8} {n:5} thèses ({n / tot[1]:.0%})  justes {ok / n:.0%}')


if __name__ == '__main__':
    if '--evaluate' in sys.argv:
        evaluate()
    else:
        for line in sys.stdin:
            print(guess(line.strip()))
