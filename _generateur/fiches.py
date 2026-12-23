#!/usr/bin/env python3
"""Génère les fiches plantes du site à partir des fiches de l'application.

Usage :
    python3 _generateur/fiches.py <chemin du dépôt permaroots>

Lit :
  - <permaroots>/assets/fiches/fiches.json (fiches de l'appli, photos et crédits)
  - <permaroots>/assets/fiches/photos/<id>.webp
  - <permaroots>/functions/data/fiches_plantes/<id>.json (famille de rotation)
  - les pages déjà en ligne pour les 31 premières fiches : on y garde la frise
    (tirée du calendrier des semis de l'appli, comme les pages mensuelles),
    l'introduction, les associations expliquées et les questions existantes.

Écrit permafarmer/plantes/<slug>/index.html, permafarmer/plantes/index.html,
permafarmer/img/plantes/<slug>.webp et met à jour sitemap.xml.

Le dossier commence par « _ » : GitHub Pages (Jekyll) ne le publie pas.
"""
import html
import json
import os
import re
import shutil
import unicodedata
import sys
from datetime import date

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTES = os.path.join(SITE, "permafarmer", "plantes")
IMG = os.path.join(SITE, "permafarmer", "img", "plantes")
BASE = "https://abcompagny.fr"
AUJ = date.today().isoformat()

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_URL = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
            "aout", "septembre", "octobre", "novembre", "decembre"]

# Pages déjà en ligne -> fiche de l'appli. Le chou-rave n'a pas de fiche.
EXISTANTES = {
    "ail": "ail", "aubergine": "aubergine", "basilic": "basilic",
    "betterave": "betterave", "blette": "blette", "brocoli": "brocoli",
    "carotte": "carotte", "celeri": "celeri_branche", "chou-cabus": "chou_pomme",
    "chou-de-bruxelles": "chou_bruxelles", "chou-rave": None,
    "concombre": "concombre", "courge": "courge_musquee",
    "courgette": "courgette", "epinard": "epinard", "feve": "feve",
    "haricot": "haricot", "laitue": "laitue", "mache": "mache",
    "mais": "mais_doux", "melon": "melon", "navet": "navet",
    "oignon": "oignon", "pasteque": "pasteque", "persil": "persil",
    "poireau": "poireau", "pois": "pois", "poivron-piment": "poivron",
    "potimarron-potiron": "courge_hiver", "radis": "radis", "tomate": "tomate",
}

# Article + nom, pour les nouvelles pages (« Cultiver l'achillée millefeuille »).
ARTICLE = {
    "achillee_millefeuille": "l'achillée millefeuille", "ail_des_ours": "l'ail des ours",
    "artichaut": "l'artichaut", "asperge": "l'asperge", "avoine": "l'avoine",
    "bourrache": "la bourrache", "capucine": "la capucine", "cassissier": "le cassissier",
    "celeri_rave": "le céleri-rave", "chicoree": "la chicorée salade",
    "kale": "le chou kale", "chou_fleur": "le chou-fleur", "ciboulette": "la ciboulette",
    "consoude": "la consoude", "coriandre": "la coriandre",
    "cresson_alenois": "le cresson alénois", "cresson_fontaine": "le cresson de fontaine",
    "echalote": "l'échalote", "endive": "l'endive", "fenouil": "le fenouil de Florence",
    "fenouil_sauvage": "le fenouil sauvage", "fraisier": "le fraisier",
    "framboisier": "le framboisier", "groseillier": "le groseillier à grappes",
    "lavande": "la lavande", "lentille": "la lentille", "luzerne": "la luzerne",
    "menthe": "la menthe", "moutarde_blanche": "la moutarde blanche",
    "myrtillier": "le myrtillier arbustif", "oeillet_inde": "l'œillet d'Inde",
    "ortie": "l'ortie", "oseille": "l'oseille", "pak_choi": "le pak-choï",
    "panais": "le panais", "patate_douce": "la patate douce", "phacelie": "la phacélie",
    "pissenlit": "le pissenlit", "pois_chiche": "le pois chiche",
    "pomme_de_terre": "la pomme de terre", "radis_fourrager": "le radis fourrager",
    "reine_des_pres": "la reine-des-prés", "rhubarbe": "la rhubarbe",
    "roquette": "la roquette", "salsifis": "le salsifis", "sarrasin": "le sarrasin",
    "seigle": "le seigle", "soja_edamame": "le soja edamame", "souci": "le souci",
    "tanaisie": "la tanaisie", "thym": "le thym", "topinambour": "le topinambour",
    "trefle_blanc": "le trèfle blanc", "trefle_incarnat": "le trèfle incarnat",
    "vesce_commune": "la vesce commune",
}

FAMILLE = {
    "solanacees": "Solanacées", "brassicacees": "Brassicacées", "alliacees": "Alliacées",
    "apiacees": "Apiacées", "cucurbitacees": "Cucurbitacées", "fabacees": "Fabacées",
    "asteracees": "Astéracées", "amaranthacees": "Amaranthacées",
    "lamiacees": "Lamiacées", "poacees": "Poacées",
}
FAMILLE_EYEBROW = {
    "brassicacees": "famille des brassicacées (la famille des choux)",
    "fabacees": "famille des fabacées (légumineuses)",
    "poacees": "famille des poacées (graminées)",
}
CATEGORIE = {
    "legume": "Légume", "aromatique": "Aromatique", "fruit": "Fruit",
    "engrais_vert": "Engrais vert", "auxiliaire": "Plante compagne",
    "mellifere": "Plante mellifère", "sauvage": "Plante sauvage",
}
NIVEAU = {"debutant": "Facile", "intermediaire": "Un peu d'expérience", "expert": "Pour jardiniers aguerris"}
GEL = {
    "craint_le_gel": "Craint le gel",
    "supporte_gelees_legeres": "Supporte de petites gelées",
    "rustique": "Rustique, résiste au froid",
}
TYPE_PB = {"maladie": "Maladie", "ravageur": "Ravageur", "stress": "Trouble de culture",
           "carence": "Carence", "autre": ""}
LICENCES = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/deed.fr",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/deed.fr",
    "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/deed.fr",
    "CC BY 3.0 US": "https://creativecommons.org/licenses/by/3.0/us/deed.fr",
    "CC BY 2.5": "https://creativecommons.org/licenses/by/2.5/deed.fr",
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/deed.fr",
}

GROUPES = [  # ordre de l'index
    ("Solanacées", "Tomate, aubergine, poivron, pomme de terre"),
    ("Cucurbitacées", ""), ("Fabacées", ""), ("Amaranthacées", ""),
    ("Brassicacées", ""), ("Apiacées", ""), ("Astéracées", ""),
    ("Alliacées", ""), ("Poacées", ""), ("Autres légumes", ""),
    ("Aromatiques", ""), ("Petits fruits", ""), ("Engrais verts", ""),
    ("Plantes compagnes et mellifères", ""), ("Plantes sauvages", ""),
]

e = lambda s: html.escape(s or "", quote=True)


def slug_de(fid):
    for s, f in EXISTANTES.items():
        if f == fid:
            return s
    return fid.replace("_", "-")


def mois_texte(ms):
    """[2,3,4,5,6,7] -> « de février à juillet » ; gère le passage de l'an."""
    ms = sorted(set(ms))
    if not ms:
        return ""
    if len(ms) == 12:
        return "toute l'année"
    runs, cur = [], [ms[0]]
    for m in ms[1:]:
        if m == cur[-1] + 1:
            cur.append(m)
        else:
            runs.append(cur)
            cur = [m]
    runs.append(cur)
    if len(runs) > 1 and runs[0][0] == 1 and runs[-1][-1] == 12:
        runs[0] = runs.pop() + runs[0]
    parts = []
    for r in runs:
        if len(r) == 1:
            parts.append(f"en {MOIS[r[0]-1]}")
        elif len(r) == 2:
            parts.append(f"en {MOIS[r[0]-1]} et {MOIS[r[1]-1]}")
        else:
            parts.append(f"de {MOIS[r[0]-1]} à {MOIS[r[-1]-1]}")
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " et " + parts[-1]


def phrase1(t):
    t = (t or "").strip()
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    return m.group(1) if m else t


def frise_fiche(s):
    lignes = [("Semis sous abri", s.get("sousAbri", []), "op-sous_abri"),
              ("Semis en pleine terre", s.get("pleinChamp", []), "op-plein_champ"),
              ("Plantation", s.get("repiquage", []), "op-repiquage"),
              ("Récolte", s.get("recolte", []), "op-recolte")]
    tete = "".join(f'<th scope="col" title="{m}">{m[0].upper()}</th>' for m in MOIS)
    corps = ""
    for lib, ms, cl in lignes:
        if not ms:
            continue
        cells = "".join(f'<td class="{"on" if i+1 in ms else ""}" title="{MOIS[i]}"></td>' for i in range(12))
        corps += f'<tr class="{cl}"><th scope="row">{lib}</th>{cells}</tr>'
    if not corps:
        return ""
    return (f'<div class="frise-wrap"><table class="frise"><thead><tr><th></th>{tete}</tr></thead>'
            f'<tbody>{corps}</tbody></table></div>'
            '<p class="legende"><span class="sw on"></span> semis ou plantation <span class="sw" style="background:var(--courge)"></span> récolte · repères moyens pour la France</p>')


def extraire(slug):
    """Morceaux à garder d'une page déjà en ligne."""
    p = os.path.join(PLANTES, slug, "index.html")
    if not os.path.exists(p):
        return None
    t = open(p, encoding="utf-8").read()
    g = lambda rx: (re.search(rx, t, re.S).group(1) if re.search(rx, t, re.S) else "")
    faq_ld = []
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        for o in json.loads(blk):
            if o.get("@type") == "FAQPage":
                faq_ld = o["mainEntity"]
    return {
        "h1": html.unescape(g(r"<h1>(.*?)</h1>")),
        "eyebrow": g(r'<span class="eyebrow"><a href="/permafarmer/plantes/">Fiches plantes</a> · (.*?)</span>'),
        "lead": html.unescape(g(r'<p class="lead">(.*?)</p>')),
        "frise": g(r'(<div class="frise-wrap">.*?</p>)'),
        "espacement": g(r'<h3>Espacement</h3><p>(.*?)</p>'),
        "famille": g(r'<h3>Famille</h3><p>(.*?)</p>'),
        "assoc": g(r'<h3>Associations</h3><ul class="assoc">(.*?)</ul>'),
        "mois": g(r'(<p class="intro" style="margin-top:28px">Voir ce qu.*?</p>)'),
        "faq": faq_ld,
        "head_css": g(r"(<style>.*?</style>)"),
    }


CSS_EN_PLUS = """
/* Fiches détaillées (déc. 2026) */
.fiche-hero{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;align-items:center}
.photo{margin:0}
.photo img{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;border-radius:16px;border:1px solid var(--bordure);background:var(--coquille)}
.photo figcaption{font-size:.75rem;color:var(--ecorce);margin-top:8px;line-height:1.4}
.photo figcaption a{color:var(--ecorce)}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.tag{font-size:.82rem;font-weight:500;color:var(--humus);background:var(--coquille);border:1px solid var(--bordure);border-radius:999px;padding:4px 12px}
.tag.gel{border-color:#9FB8C8}
.latin{font-style:italic;color:var(--ecorce);margin:-.2em 0 .8em}
.quand{margin-top:18px;max-width:760px}
.quand p{color:var(--ecorce)}
.quand strong{color:var(--humus)}
ol.gestes{list-style:none;counter-reset:g;padding:0;margin:18px 0 0;max-width:820px}
ol.gestes li{counter-increment:g;position:relative;padding:14px 0 14px 52px;border-top:1px solid var(--bordure)}
ol.gestes li::before{content:counter(g);position:absolute;left:0;top:12px;width:34px;height:34px;border-radius:50%;background:rgba(157,190,141,.35);color:var(--sauge);font-family:"Fraunces",Georgia,serif;font-weight:600;display:grid;place-items:center}
ol.gestes .q{display:block;color:var(--ecorce);font-size:.92rem;margin-top:2px}
.pbs details summary{align-items:baseline}
.pbs .typ{font-size:.72rem;font-weight:500;text-transform:uppercase;letter-spacing:.06em;color:var(--ecorce);margin-left:8px}
.pbs h4{font-size:.95rem;margin:14px 0 4px;font-family:"Albert Sans",sans-serif;font-weight:600}
.pbs ul{margin:0;padding-left:20px;color:var(--ecorce)}
.pbs ul li{margin:2px 0}
.pbs .persiste{font-size:.9rem;color:var(--terre);margin-top:12px}
.alerte{margin-top:22px;padding:18px 22px;border-left:4px solid var(--terre);background:var(--coquille);border-radius:0 12px 12px 0;max-width:820px}
.alerte h3{font-size:1.05rem;color:var(--terre)}
.alerte p,.alerte li{color:var(--humus);font-size:.95rem}
.alerte ul{margin:0;padding-left:20px}
ul.prec{margin:8px 0 0;padding-left:20px;color:var(--ecorce);max-width:820px}
.card p.small{font-size:.95rem}
@media (max-width:860px){.fiche-hero{grid-template-columns:1fr;gap:24px}}
"""


def page(slug, f, fam, ancien):
    """Construit une page complète. f = fiche de l'appli (fiches.json)."""
    nom = f["nom"]
    fid = f["id"]
    if ancien and ancien["h1"]:
        h1 = ancien["h1"]
    elif f["categorie"] == "sauvage":
        h1 = "Reconnaître et cultiver " + ARTICLE[fid]
    else:
        h1 = "Cultiver " + ARTICLE[fid]
    objet = h1.split(" ", 1)[1] if h1.startswith("Cultiver ") else ARTICLE.get(fid, nom.lower())
    if h1.startswith("Reconnaître et cultiver "):
        objet = h1[len("Reconnaître et cultiver "):]
    nom_court = re.sub(r"^(le |la |les |l')", "", objet)
    s = f["semis"]

    # Introduction
    if ancien and ancien["lead"]:
        lead = ancien["lead"]
    else:
        lead = ""
        if f.get("role"):
            r = f["role"][0].strip().rstrip(".")
            lead = r[0].upper() + r[1:] + ". "
        lead += phrase1(s.get("declencheurs")) or phrase1(f.get("exposition"))
    lead = lead.strip()

    if ancien and ancien["eyebrow"]:
        eyebrow = ancien["eyebrow"]
    elif fam in FAMILLE:
        eyebrow = FAMILLE_EYEBROW.get(fam, f"famille des {FAMILLE[fam].lower()}")
    else:
        eyebrow = CATEGORIE[f["categorie"]].lower()

    # Étiquettes
    tags = [CATEGORIE[f["categorie"]], NIVEAU.get(f["niveau"], "")]
    if f.get("gel") in GEL:
        tags.append(GEL[f["gel"]])
    tags_html = "".join(f'<span class="tag{" gel" if t in GEL.values() else ""}">{e(t)}</span>' for t in tags if t)

    # Photo
    ph = f.get("photo") or {}
    photo_html = ""
    if ph:
        lic = ph.get("licence", "")
        lic_html = f'<a href="{LICENCES[lic]}" rel="noopener license">{e(lic)}</a>' if lic in LICENCES else e(lic)
        fichier = "https://commons.wikimedia.org/wiki/File:" + ph["titre"].replace(" ", "_")
        auteur = e(ph.get("auteur") or "auteur inconnu")
        photo_html = (f'<figure class="photo"><img src="/permafarmer/img/plantes/{slug}.webp" width="960" height="640" '
                      f'alt="{e(ph.get("legende") or nom)}" loading="eager">'
                      f'<figcaption>{e(ph.get("legende") or nom)}. Photo : {auteur}, {lic_html}, '
                      f'<a href="{e(fichier)}" rel="noopener">Wikimedia Commons</a>.</figcaption></figure>')

    # Frise
    frise = (ancien or {}).get("frise") or frise_fiche(s)
    quand = ""
    if s.get("declencheurs") or s.get("noteRegionale"):
        quand = '<div class="quand">'
        if s.get("declencheurs"):
            quand += f'<p><strong>Le bon moment.</strong> {e(s["declencheurs"])}</p>'
        if s.get("noteRegionale"):
            quand += f'<p><strong>Selon votre région.</strong> {e(s["noteRegionale"])}</p>'
        quand += "</div>"

    # Cartes culture
    def carte(titre, txt):
        return f'<div class="card"><h3>{titre}</h3><p class="small">{e(txt)}</p></div>' if txt else ""
    cartes1 = carte("Exposition", f.get("exposition")) + carte("Sol", f.get("sol")) + carte("Arrosage", f.get("arrosage"))

    if ancien and ancien.get("espacement"):
        # Garder les valeurs déjà publiées, reprises dans « En bref ».
        esp_html = ancien["espacement"]
    elif f.get("ligneCm") or f.get("rangCm"):
        esp = []
        if f.get("ligneCm"):
            esp.append(f'<strong>{f["ligneCm"]:g} cm</strong> entre les pieds sur le rang')
        if f.get("rangCm"):
            esp.append(f'<strong>{f["rangCm"]:g} cm</strong> entre les rangs')
        esp_html = "<br>".join(esp)
    else:
        esp_html = (ancien or {}).get("espacement", "")
    fam_html = (ancien or {}).get("famille", "")
    if not fam_html and fam in FAMILLE:
        fam_html = (f"{FAMILLE[fam]}. Évitez de cultiver deux années de suite des plantes de la même famille "
                    "au même endroit : elles partagent les mêmes maladies.")
    if f.get("eviterApres"):
        fam_html += " <br><strong>À ne pas cultiver juste après :</strong> " + e(", ".join(f["eviterApres"])) + "."
    if f.get("retourAns"):
        fam_html += f" Revenez au même endroit au bout de {f['retourAns']} ans au moins."

    assoc = (ancien or {}).get("assoc", "")
    if f.get("bonsVoisins"):
        assoc += f'<li><strong>Bons voisins</strong> : {voisins(f["bonsVoisins"])}.</li>'
    if f.get("mauvaisVoisins"):
        assoc += f'<li><strong>À éviter à côté</strong> : {voisins(f["mauvaisVoisins"])}.</li>'

    cartes2 = ""
    if esp_html:
        cartes2 += f'<div class="card"><h3>Espacement</h3><p>{esp_html}</p></div>'
    if fam_html:
        cartes2 += f'<div class="card"><h3>Rotation</h3><p class="small">{fam_html}</p></div>'
    if assoc:
        cartes2 += f'<div class="card"><h3>Associations</h3><ul class="assoc">{assoc}</ul></div>'

    # Gestes clés
    gestes = ""
    if f.get("gestes"):
        items = "".join(f'<li>{e(g["geste"])}<span class="q">{e(g.get("quand"))}</span></li>' for g in f["gestes"])
        gestes = f'<h2 style="margin-top:48px">Les gestes clés</h2><ol class="gestes">{items}</ol>'

    # Problèmes
    pbs = ""
    if f.get("problemes"):
        blocs = ""
        for p in f["problemes"]:
            typ = TYPE_PB.get(p.get("type"), "")
            b = f'<details><summary><span>{e(p["nom"])}{f"<span class=typ>{typ}</span>" if typ else ""}</span></summary>'
            if p.get("signes"):
                b += "<h4>Ce qu'on observe</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["signes"]) + "</ul>"
            if p.get("confusions"):
                b += "<h4>À ne pas confondre avec</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["confusions"]) + "</ul>"
            if p.get("prevention"):
                b += "<h4>Prévenir</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["prevention"]) + "</ul>"
            if p.get("avantAction"):
                b += "<h4>Avant d'agir</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["avantAction"]) + "</ul>"
            if p.get("persiste"):
                b += '<p class="persiste">Peut se maintenir dans le sol ou les débris d\'une saison à l\'autre.</p>'
            blocs += b + "</details>"
        pbs = (f'<h2 style="margin-top:48px">Maladies, ravageurs et soucis courants</h2>'
               f'<div class="faq pbs">{blocs}</div>')

    # Consommation
    conso = ""
    if f.get("confusionsDangereuses"):
        conso += ('<div class="alerte"><h3>Attention aux confusions dangereuses</h3>'
                  "<p>Cette plante peut être confondue avec des espèces toxiques :</p><ul>"
                  + "".join(f"<li>{e(x)}</li>" for x in f["confusionsDangereuses"])
                  + "</ul><p>Ne consommez jamais une plante sans l'avoir identifiée avec certitude.</p></div>")
    if f.get("comestible") or f.get("precautions"):
        conso_txt = ""
        if f.get("comestible"):
            conso_txt += f'<p><strong>Ce qui se mange :</strong> {e(", ".join(f["comestible"]).lower())}.</p>'
        if f.get("precautions"):
            conso_txt += '<ul class="prec">' + "".join(f"<li>{e(x)}</li>" for x in f["precautions"]) + "</ul>"
        conso = f'<h2 style="margin-top:48px">À la récolte et en cuisine</h2>' + conso + f'<div class="quand">{conso_txt}</div>'
    elif conso:
        conso = '<h2 style="margin-top:48px">Avant de cueillir</h2>' + conso

    # Questions fréquentes
    faq = list((ancien or {}).get("faq") or [])
    noms_q = {q["name"] for q in faq}

    def ajoute(q, r):
        if q not in noms_q and r:
            faq.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}})
            noms_q.add(q)
    semer = sorted(set(s.get("pleinChamp", []) + s.get("sousAbri", [])))
    if not ancien:
        if semer:
            ajoute(f"Quand semer {objet} ?",
                   f"En moyenne pour la France, {objet} se sème {mois_texte(semer)}, selon la méthode (sous abri ou en pleine terre) et votre région.")
        if s.get("repiquage"):
            ajoute(f"Quand planter {objet} ?", f"La plantation se fait {mois_texte(s['repiquage'])}.")
        if s.get("recolte"):
            ajoute(f"Quand récolter {objet} ?", f"La récolte a lieu {mois_texte(s['recolte'])}.")
    ajoute(f"Quelle exposition et quel sol pour {objet} ?",
           " ".join(x for x in [f.get("exposition"), f.get("sol")] if x))
    if f.get("problemes"):
        ajoute(f"Quelles maladies et quels ravageurs touchent {objet} ?",
               "Les plus courants : " + ", ".join(re.sub(r"\s*\(.*?\)", "", p["nom"]) for p in f["problemes"][:5]) + ".")
    faq_html = "".join(f'<details><summary>{e(q["name"])}</summary><p>{e(q["acceptedAnswer"]["text"])}</p></details>' for q in faq)

    titre = f"{h1} : calendrier, sol, gestes et maladies | PermaFarmer"
    noms_pb = [re.sub(r"\s*\(.*?\)", "", p["nom"]).lower() for p in f.get("problemes", [])[:2]]
    desc = (f"{nom} au potager : quand semer et récolter, exposition, sol, arrosage, gestes clés"
            + (f" et soucis courants ({', '.join(noms_pb)})" if noms_pb else "") + ".")
    url = f"{BASE}/permafarmer/plantes/{slug}/"
    ld = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "PermaFarmer", "item": f"{BASE}/permafarmer/"},
            {"@type": "ListItem", "position": 2, "name": "Fiches plantes", "item": f"{BASE}/permafarmer/plantes/"},
            {"@type": "ListItem", "position": 3, "name": nom, "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq},
    ]
    og_img = f'<meta property="og:image" content="{BASE}/permafarmer/img/plantes/{slug}.webp">' if ph else ""

    corps = f"""<main>
<section class="hero" style="padding-bottom:24px">
  <div class="wrap fiche-hero" style="max-width:1000px">
    <div>
      <span class="eyebrow"><a href="/permafarmer/plantes/">Fiches plantes</a> · {eyebrow}</span>
      <h1>{e(h1)}</h1>
      <p class="latin">{e(f.get("nomLatin"))}</p>
      <p class="lead">{e(lead)}</p>
      <div class="tags">{tags_html}</div>
    </div>
    {photo_html}
  </div>
</section>
<section style="padding-top:8px">
  <div class="wrap" style="max-width:1000px">
    <h2>Le calendrier de culture</h2>
    {frise}
    {quand}
    <h2 style="margin-top:48px">Exposition, sol et arrosage</h2>
    <div class="cal-grid">{cartes1}</div>
    <div class="cal-grid" style="margin-top:18px">{cartes2}</div>
    {(ancien or {}).get("mois", "")}
    {gestes}
    {pbs}
    {conso}
    <h2 style="margin-top:48px">En bref</h2>
    <div class="faq">{faq_html}</div>
    <nav class="month-nav" aria-label="Navigation"><a href="/permafarmer/plantes/">← Toutes les fiches</a><a href="/permafarmer/que-semer/">Calendrier mois par mois →</a></nav>
  </div>
</section>
{CTA}
</main>"""
    return entete(titre, desc, url, ld, og_img) + corps + PIED


CTA = """<section class="cta">
  <div class="wrap">
    <h2>Le bon geste, au bon moment, chez vous.</h2>
    <p class="intro" style="margin:0 auto 6px">Cette fiche donne des repères pour la France entière. L'application PermaFarmer date vos semis et vos récoltes selon votre commune et votre météo, vous envoie un rappel la veille, et reconnaît une plante en une photo. Gratuitement.</p>
    <div class="actions">
      <a class="btn btn-primary" href="https://play.google.com/store/apps/details?id=com.permaroots.permaroots" rel="noopener">Télécharger sur Google Play</a>
      <a class="btn btn-primary" href="https://apps.apple.com/fr/app/permafarmer-potager-semis/id6837992199" rel="noopener">Télécharger sur l'App Store</a>
    </div>
  </div>
</section>"""

PIED = """
<footer>
  <div class="wrap">
    <div>PermaFarmer est éditée par <a href="/">ABCompagny</a>.</div>
    <div>
      <a href="/permafarmer/plantes/">Fiches plantes</a>
      <a href="/permafarmer/que-semer/">Calendrier des semis</a>
      <a href="/mentions-legales/">Mentions légales</a>
      <a href="mailto:contact@abcompagny.fr">contact@abcompagny.fr</a>
    </div>
  </div>
</footer>
</body>
</html>
"""

HEAD_CSS = None
SLUG_DE_NOM = {}


def voisins(lst):
    out = []
    for n in lst:
        sl = SLUG_DE_NOM.get(n.lower())
        out.append(f'<a href="/permafarmer/plantes/{sl}/">{e(n)}</a>' if sl else e(n))
    return ", ".join(out)


def entete(titre, desc, url, ld, extra=""):
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="PermaFarmer">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
{extra}
<meta name="theme-color" content="#3E6B4F">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Albert+Sans:wght@400;500;600&family=Fraunces:ital,opsz,wght@0,9..144,600;1,9..144,500&display=swap" rel="stylesheet">
{HEAD_CSS}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"><link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"></head>
<body>
<header class="top">
  <div class="wrap">
    <a class="brand" href="/permafarmer/">PermaFarmer<small>par ABCompagny</small></a>
    <nav aria-label="Navigation principale">
      <a href="/permafarmer/plantes/">Fiches plantes</a>
      <a href="/permafarmer/que-semer/">Que semer ?</a>
      <a href="/permafarmer/">L'application</a>
    </nav>
  </div>
</header>
"""


def groupe(f, fam):
    c = f["categorie"]
    if c == "aromatique":
        return "Aromatiques"
    if c == "engrais_vert":
        return "Engrais verts"
    if c in ("auxiliaire", "mellifere"):
        return "Plantes compagnes et mellifères"
    if c == "sauvage":
        return "Plantes sauvages"
    if c == "fruit" and fam not in FAMILLE:
        return "Petits fruits"
    return FAMILLE.get(fam, "Autres légumes")


def main():
    global HEAD_CSS
    repo = sys.argv[1]
    fiches = json.load(open(os.path.join(repo, "assets/fiches/fiches.json"), encoding="utf-8"))["fiches"]
    famille = {}
    for fi in fiches:
        src = os.path.join(repo, "functions/data/fiches_plantes", fi["id"] + ".json")
        famille[fi["id"]] = json.load(open(src, encoding="utf-8"))["famille_rotation"]

    # Les morceaux des 31 premières pages sont relevés une seule fois, puis gardés
    # dans anciennes_pages.json : relancer le script ne les extrait pas deux fois.
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anciennes_pages.json")
    if os.path.exists(cache):
        anciens = json.load(open(cache, encoding="utf-8"))
    else:
        anciens = {s: extraire(s) for s in EXISTANTES}
        with open(cache, "w", encoding="utf-8") as out:
            json.dump(anciens, out, ensure_ascii=False, indent=1)
    css = anciens["carotte"]["head_css"]
    if "Fiches détaillées" not in css:
        css = css.replace("</style>", CSS_EN_PLUS + "</style>")
    HEAD_CSS = css

    for fi in fiches:
        sl = slug_de(fi["id"])
        SLUG_DE_NOM[fi["nom"].lower()] = sl
        for t in fi.get("termes", []):
            SLUG_DE_NOM.setdefault(t.lower(), sl)
    SLUG_DE_NOM.update({"courges": "courge", "chou": "chou-cabus"})

    os.makedirs(IMG, exist_ok=True)
    liste = []  # (groupe, nom affiché, slug)
    for fi in fiches:
        sl = slug_de(fi["id"])
        fam = famille[fi["id"]]
        ancien = anciens.get(sl)
        src_ph = os.path.join(repo, "assets/fiches/photos", fi["id"] + ".webp")
        if os.path.exists(src_ph):
            shutil.copyfile(src_ph, os.path.join(IMG, sl + ".webp"))
        else:
            fi["photo"] = None
        os.makedirs(os.path.join(PLANTES, sl), exist_ok=True)
        with open(os.path.join(PLANTES, sl, "index.html"), "w", encoding="utf-8") as out:
            out.write(page(sl, fi, fam, ancien))
        nom_aff = {"poivron-piment": "Poivron et piment", "potimarron-potiron": "Potimarron et potiron",
                   "courge": "Courge", "celeri": "Céleri", "chou-cabus": "Chou cabus",
                   "mais": "Maïs", "pois": "Pois"}.get(sl, fi["nom"])
        liste.append((groupe(fi, fam), nom_aff, sl))
    liste.append(("Brassicacées", "Chou-rave", "chou-rave"))  # page sobre, sans fiche dans l'appli

    ecrire_index(liste)
    ecrire_sitemap([sl for _, _, sl in liste])
    print(len(liste), "fiches")


def ecrire_index(liste):
    n = len(liste)
    cartes = ""
    for g, _ in GROUPES:
        items = sorted([x for x in liste if x[0] == g], key=lambda x: unicodedata.normalize("NFD", x[1].lower()).encode("ascii", "ignore"))
        if not items:
            continue
        li = "".join(f'<li><a href="/permafarmer/plantes/{sl}/">{e(nm)}</a></li>' for _, nm, sl in items)
        cartes += f'<div class="card"><h3>{g}</h3><ul class="crops">{li}</ul></div>'
    url = f"{BASE}/permafarmer/plantes/"
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "PermaFarmer", "item": f"{BASE}/permafarmer/"},
        {"@type": "ListItem", "position": 2, "name": "Fiches plantes", "item": url}]}]
    titre = f"Fiches plantes : {n} légumes, fruits et plantes du potager | PermaFarmer"
    desc = (f"{n} fiches de culture : quand semer et récolter, exposition, sol, arrosage, gestes clés, "
            "maladies et ravageurs. Légumes, aromatiques, petits fruits, engrais verts et plantes compagnes.")
    corps = f"""<main>
<section class="hero" style="padding-bottom:24px">
  <div class="wrap" style="max-width:1000px">
    <span class="eyebrow">Fiches plantes</span>
    <h1>Quand semer, planter et récolter, et comment réussir</h1>
    <p class="lead">{n} fiches de culture : le calendrier, l'exposition, le sol, l'arrosage, les gestes clés et les soucis courants de chaque plante. Légumes classés par famille, puis aromatiques, petits fruits, engrais verts et plantes compagnes.</p>
  </div>
</section>
<section style="padding-top:8px"><div class="wrap" style="max-width:1000px"><div class="cal-grid">{cartes}</div></div></section>
{CTA}
</main>"""
    with open(os.path.join(PLANTES, "index.html"), "w", encoding="utf-8") as out:
        out.write(entete(titre, desc, url, ld).replace('content="article"', 'content="website"') + corps + PIED)


def ecrire_sitemap(slugs):
    p = os.path.join(SITE, "sitemap.xml")
    t = open(p, encoding="utf-8").read()
    t = re.sub(r"\s*<url><loc>https://abcompagny\.fr/permafarmer/plantes/[^<]+</loc><lastmod>[^<]*</lastmod></url>", "", t)
    lignes = [f"  <url><loc>{BASE}/permafarmer/plantes/</loc><lastmod>{AUJ}</lastmod></url>"]
    lignes += [f"  <url><loc>{BASE}/permafarmer/plantes/{s}/</loc><lastmod>{AUJ}</lastmod></url>" for s in sorted(slugs)]
    t = t.replace("</urlset>", "\n".join(lignes) + "\n</urlset>")
    with open(p, "w", encoding="utf-8") as out:
        out.write(t)


if __name__ == "__main__":
    main()
