"""Interface de lecture de cas cliniques.

Lancer avec :  streamlit run app.py
Tout se passe en local : aucun texte n'est envoyé sur internet.
"""
import html
import io
import json
import os

import pandas as pd
import streamlit as st

from src.analyse import Lexique, ModeleContexte, ModeleNER, analyser, modeles_disponibles
from src.comparaison import comparer, verite_terrain
from src.contexte_eds import ContexteEDS, disponible as eds_disponible
from src.lecture import lire_fichier

RACINE = os.path.dirname(os.path.abspath(__file__))
EXEMPLES = {"EN101604": "Douleur de l'hypochondre droit, femme de 63 ans",
            "EN101211": "Douleurs abdominales aiguës, homme de 45 ans",
            "EN101295": "Myalgies et érythroœdème du visage, femme de 37 ans"}
LIBELLES = {"affirme": "Affirmé", "nie": "Nié", "hypothetique": "Hypothétique"}
STATUTS = {"exact": "Trouvée", "bornes": "Bornes différentes", "en trop": "En trop", "manquee": "Manquée"}

st.set_page_config(page_title="Lecture de cas cliniques", layout="wide", initial_sidebar_state="collapsed")

# ------------------------------------------------------------------ style
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap');

:root {
  --encre: #1C2733;
  --encre-douce: #5A6672;
  --filet: #D8DEE4;
  --page: #EEF1F4;
  --feuille: #FFFFFF;
  --affirme-fond: #DCEFE3; --affirme-trait: #2F7A52;
  --nie-fond: #F5DEDB;     --nie-trait: #A6402F;
  --hypo-fond: #FCEFC7;    --hypo-trait: #A87A12;
}
html, body, [class*="css"], .stApp { font-family: 'IBM Plex Sans', sans-serif; color: var(--encre); }
.stApp { background: var(--page); }
.block-container { padding-top: 2.2rem; max-width: 1280px; }
h1, h2, h3 { font-family: 'IBM Plex Sans', sans-serif; letter-spacing: -0.01em; }

.entete h1 { font-size: 1.65rem; font-weight: 600; margin: 0 0 .25rem 0; }
.entete p { color: var(--encre-douce); margin: 0 0 1.6rem 0; max-width: 62ch; }

/* la feuille : le compte rendu annoté */
.feuille {
  background: var(--feuille);
  border: 1px solid var(--filet);
  border-radius: 3px;
  padding: 2.2rem 2.6rem 2.4rem;
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.06rem;
  line-height: 1.85;
  max-width: 72ch;
}
.feuille p { margin: 0 0 1em 0; }
.feuille mark {
  background: none; color: inherit; padding: .05em .12em; border-radius: 2px;
  cursor: help;
}

.legende { display: flex; gap: 1.4rem; flex-wrap: wrap; font-size: .9rem; color: var(--encre-douce); margin: 0 0 .9rem 0; }
.legende mark { font-family: 'Source Serif 4', Georgia, serif; font-size: 1rem; color: var(--encre);
                padding: 0 .25em; border-radius: 2px; background: none; }
.legende mark.affirme, .feuille mark.affirme { background: var(--affirme-fond); box-shadow: inset 0 -2px 0 var(--affirme-trait); }
.legende mark.nie, .feuille mark.nie { background: var(--nie-fond); text-decoration: line-through;
                                       text-decoration-color: var(--nie-trait); text-decoration-thickness: 1.5px; }
.legende mark.hypothetique, .feuille mark.hypothetique { background: var(--hypo-fond); border-bottom: 2px dashed var(--hypo-trait); }

/* comparaison avec la vérité terrain */
.legende mark.inconnu, .feuille mark.inconnu { background: #E6E9ED; box-shadow: inset 0 -2px 0 #9AA4AE; }
.feuille mark.faux, .legende mark.faux { outline: 2px solid var(--nie-trait); outline-offset: 1px; }
.feuille mark.bornes, .legende mark.bornes { outline: 1.5px dashed var(--encre-douce); outline-offset: 1px; }
.feuille mark.entrop, .legende mark.entrop { opacity: .55; }
.feuille mark.manquee, .legende mark.manquee { background: none; border: 1.5px dashed var(--nie-trait);
                                               color: var(--nie-trait); }
.scores { display: flex; gap: 2.6rem; flex-wrap: wrap; margin: 0 0 1.1rem 0; }
.scores h4 { font-size: .85rem; font-weight: 500; color: var(--encre-douce); margin: 0 0 .3rem 0; }
.scores .chiffres { display: flex; gap: 1.6rem; }
.scores .chiffres div span { display: block; font-size: .8rem; color: var(--encre-douce); }
.scores .chiffres div b { font-size: 1.35rem; font-weight: 600; }
.avertissement { font-size: .85rem; color: var(--encre-douce); border-left: 3px solid var(--hypo-trait);
                 padding: .3rem .8rem; margin: 0 0 1.2rem 0; max-width: 72ch; }

.patient { display: flex; gap: 2.2rem; margin: 0 0 1.1rem 0; font-size: .95rem; }
.patient div b { display: block; font-weight: 600; font-size: 1.05rem; }
.patient div span { color: var(--encre-douce); }

.compte { font-size: .95rem; color: var(--encre-douce); margin: 1.6rem 0 .5rem 0; }
.compte b { color: var(--encre); }

.vide { color: var(--encre-douce); border: 1px dashed var(--filet); border-radius: 3px; padding: 2.4rem;
        text-align: left; max-width: 72ch; background: rgba(255,255,255,.5); }

div[data-testid="stTabs"] button p { font-size: .95rem; }
.stButton > button[kind="primary"] { background: var(--encre); border-color: var(--encre); border-radius: 3px; }
.stButton > button[kind="primary"]:hover { background: #2D3E50; border-color: #2D3E50; }
textarea { font-family: 'Source Serif 4', Georgia, serif !important; font-size: 1rem !important; line-height: 1.6 !important; }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ ressources
@st.cache_resource(show_spinner="Chargement du lexique...")
def charger_lexique():
    return Lexique()


@st.cache_resource(show_spinner="Chargement du modèle...")
def charger_modele(dossier):
    return ModeleContexte(dossier)


@st.cache_resource(show_spinner="Chargement des règles EDS-NLP...")
def charger_eds():
    return ContexteEDS()


@st.cache_resource(show_spinner="Chargement du modèle de repérage...")
def charger_ner(dossier):
    return ModeleNER(dossier)


@st.cache_data
def charger_exemples():
    textes = {}
    chemin = os.path.join(RACINE, "data", "processed", "cas_cliniques.jsonl")
    with open(chemin, encoding="utf-8") as fh:
        for ligne in fh:
            d = json.loads(ligne)
            if d["id"] in EXEMPLES:
                textes[d["id"]] = d["texte"]
    return textes


@st.cache_data
def charger_documents_annotes():
    """Les 81 documents de layer1, annotés à la main (mentions + contexte)."""
    chemin = os.path.join(RACINE, "data", "processed", "annotations_l1.jsonl")
    with open(chemin, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def libelle(contexte) -> str:
    return LIBELLES.get(contexte, "non annoté")


def spans_prediction(resultat):
    return [(e.debut, e.fin, e.contexte, f"Prédit : {libelle(e.contexte)}") for e in resultat["entites"]]


def spans_verite(verite):
    return [(v["debut"], v["fin"], v["contexte"] or "inconnu", f"Annoté : {libelle(v['contexte'])}") for v in verite]


def spans_ecarts(comparaison):
    spans = []
    for l in comparaison["lignes"]:
        if l.statut == "manquee":
            spans.append((l.debut, l.fin, "manquee", f"Manquée (annotée {libelle(l.vrai_contexte)})"))
            continue
        classes = [l.pred_contexte]
        titre = f"Prédit : {libelle(l.pred_contexte)}"
        if l.statut == "en trop":
            classes.append("entrop")
            titre += " | absente de l'annotation"
        else:
            titre += f" | annoté : {libelle(l.vrai_contexte)}"
            if l.statut == "bornes":
                classes.append("bornes")
                titre += f" | mention annotée : « {l.vrai_texte} »"
            if l.contexte_juste is False:
                classes.append("faux")
        spans.append((l.debut, l.fin, " ".join(classes), titre))
    return spans


def rendre_document(texte, spans) -> str:
    morceaux, pos = [], 0
    for debut, fin, classes, titre in sorted(spans):
        if debut < pos:          # chevauchement : on garde la première mention
            continue
        morceaux.append(html.escape(texte[pos:debut]))
        morceaux.append(f'<mark class="{classes}" title="{html.escape(titre)}">{html.escape(texte[debut:fin])}</mark>')
        pos = fin
    morceaux.append(html.escape(texte[pos:]))
    corps = "".join(morceaux).replace("$", "&#36;")  # Streamlit interprète $...$ comme du LaTeX
    paragraphes = "".join(f"<p>{p}</p>" for p in corps.split("\n\n") if p.strip())
    return f'<div class="feuille">{paragraphes.replace(chr(10), "<br>")}</div>'


def afficher_legende(vue):
    base = ('<span><mark class="affirme">affirmé</mark> présent chez le patient</span>'
            '<span><mark class="nie">nié</mark> explicitement absent</span>'
            '<span><mark class="hypothetique">hypothétique</mark> suspecté, évoqué ou recherché</span>')
    if vue == "Vérité terrain":
        base += '<span><mark class="inconnu">mention</mark> contexte non annoté</span>'
    if vue == "Écarts":
        base += ('<span><mark class="affirme faux">contexte faux</mark></span>'
                 '<span><mark class="affirme bornes">bornes différentes</mark></span>'
                 '<span><mark class="affirme entrop">en trop</mark></span>'
                 '<span><mark class="manquee">manquée</mark></span>')
    st.markdown(f'<div class="legende">{base}</div>', unsafe_allow_html=True)


def pourcent(x):
    return f"{100 * x:.0f} %"


def afficher_scores(comparaison):
    r, c = comparaison["reperage"], comparaison["contexte"]
    nie, hyp = c["par_classe"]["nie"], c["par_classe"]["hypothetique"]
    contexte = pourcent(c["justes"] / c["juges"]) if c["juges"] else "n.d."
    bloc = f"""
<div class="scores">
  <div><h4>Repérage des mentions</h4><div class="chiffres">
    <div><span>F1 strict</span><b>{r['f1']:.2f}</b></div>
    <div><span>F1 souple</span><b>{r['f1_souple']:.2f}</b></div>
    <div><span>Trouvées</span><b>{r['exact'] + r['bornes']}/{r['n_vrai']}</b></div>
    <div><span>En trop</span><b>{r['en_trop']}</b></div>
  </div></div>
  <div><h4>Contexte des mentions trouvées</h4><div class="chiffres">
    <div><span>Justes</span><b>{contexte}</b></div>
    <div><span>Négations</span><b>{nie[0]}/{nie[1]}</b></div>
    <div><span>Hypothèses</span><b>{hyp[0]}/{hyp[1]}</b></div>
  </div></div>
</div>
<p class="avertissement">Ce document fait partie des données qui ont servi à construire le lexique et à
entraîner les modèles de l'interface : ce score est optimiste. Il sert à voir où l'outil se trompe,
pas à l'évaluer. Les scores fiables, mesurés sur des données jamais vues, sont dans le README.</p>
"""
    # sans indentation : sinon le Markdown de Streamlit pourrait lire certaines lignes comme du code
    st.markdown(" ".join(l.strip() for l in bloc.splitlines()), unsafe_allow_html=True)


def afficher_tableau_mentions(resultat):
    entites = resultat["entites"]
    if not entites:
        st.markdown('<p class="compte">Aucune mention clinique repérée dans ce texte.</p>', unsafe_allow_html=True)
        return
    nb = pd.Series([e.contexte for e in entites]).value_counts()
    st.markdown(f'<p class="compte"><b>{len(entites)}</b> mentions repérées : '
                f'{nb.get("affirme", 0)} affirmées, {nb.get("nie", 0)} niées, '
                f'{nb.get("hypothetique", 0)} hypothétiques. Repérage : {st.session_state.get("detecteur", "lexique")}, '
                f'contexte : {st.session_state["methode"]}.</p>', unsafe_allow_html=True)
    tableau = pd.DataFrame([{"Mention": e.texte, "Contexte": LIBELLES[e.contexte], "Phrase": e.phrase}
                            for e in entites])
    filtre = st.multiselect("Afficher", list(LIBELLES.values()), default=list(LIBELLES.values()),
                            label_visibility="collapsed")
    st.dataframe(tableau[tableau.Contexte.isin(filtre)], hide_index=True,
                 column_config={"Phrase": st.column_config.TextColumn(width="large")})
    telecharger(tableau, "mentions_cliniques.csv")


def afficher_tableau_comparaison(comparaison):
    st.markdown(f'<p class="compte">Repérage : {st.session_state.get("detecteur", "lexique")}, '
                f'contexte : {st.session_state["methode"]}.</p>', unsafe_allow_html=True)
    juste = {True: "oui", False: "non", None: ""}
    tableau = pd.DataFrame([{
        "Statut": STATUTS[l.statut],
        "Mention prédite": l.pred_texte or "",
        "Contexte prédit": libelle(l.pred_contexte) if l.pred_contexte else "",
        "Mention annotée": l.vrai_texte or "",
        "Contexte annoté": libelle(l.vrai_contexte) if l.vrai_texte else "",
        "Contexte juste": juste[l.contexte_juste],
    } for l in comparaison["lignes"]])
    if st.toggle("Seulement les erreurs"):
        tableau = tableau[(tableau.Statut != "Trouvée") | (tableau["Contexte juste"] == "non")]
    st.dataframe(tableau, hide_index=True)
    telecharger(tableau, "comparaison_verite_terrain.csv")


def telecharger(tableau, nom):
    tampon = io.StringIO()
    tableau.to_csv(tampon, index=False)
    st.download_button("Télécharger le tableau (CSV)", tampon.getvalue().encode("utf-8-sig"),
                       file_name=nom, mime="text/csv")


# ------------------------------------------------------------------ en-tête
st.markdown("""
<div class="entete">
  <h1>Lecture de cas cliniques</h1>
  <p>Repère les pathologies et symptômes d'un texte médical en français, et indique pour chacun
  s'il est affirmé, nié ou seulement suspecté.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### Méthode")
    modeles_ner = modeles_disponibles("ner_")
    options_ner = ["Lexique E3C"] + [f"Modèle {n}" for n in modeles_ner]
    choix_ner = st.radio("Repérage des entités", options_ner, index=len(options_ner) - 1,
                         help="Le modèle apparaît ici une fois copié dans modeles/ (notebook 05).")
    modeles = modeles_disponibles()
    REGLES_EDS = "Règles EDS-NLP (AP-HP)"
    options = (["Règles (type NegEx)"] + ([REGLES_EDS] if eds_disponible() else [])
               + [f"Modèle {n}" for n in modeles])
    choix = st.radio("Détection du contexte", options, index=len(options) - 1,
                     help="Les modèles apparaissent ici une fois copiés dans le dossier modeles/ (notebook 04).")
    if not modeles:
        st.caption("Aucun modèle trouvé dans modeles/. Copiez-y le dossier produit par le notebook 04 "
                   "pour utiliser CamemBERT-bio.")
    st.markdown("### À propos")
    st.caption("Projet de cours de NLP, M2, sur le corpus E3C. Avec le lexique (1 400 termes du corpus), "
               "un terme absent du corpus n'est pas surligné ; le modèle de repérage n'a pas cette limite. "
               "Tout le traitement est fait en local.")

gauche, droite = st.columns([5, 7], gap="large")

# ------------------------------------------------------------------ saisie
with gauche:
    onglet_texte, onglet_fichier, onglet_annote = st.tabs(["Coller un texte", "Déposer un fichier",
                                                           "Document annoté (E3C)"])
    with onglet_texte:
        exemples = charger_exemples()
        choix_ex = st.selectbox("Partir d'un exemple du corpus", ["Aucun"] + list(EXEMPLES),
                                format_func=lambda k: k if k == "Aucun" else EXEMPLES[k])
        if choix_ex != "Aucun" and st.session_state.get("exemple_charge") != choix_ex:
            st.session_state["saisie"] = exemples.get(choix_ex, "")
            st.session_state["exemple_charge"] = choix_ex
        st.text_area("Texte du cas clinique", key="saisie", height=360,
                     placeholder="Collez ici un compte rendu, un courrier ou un cas clinique en français.")
        lancer_texte = st.button("Analyser le texte", type="primary")

    with onglet_fichier:
        fichier = st.file_uploader("Fichier .txt, .pdf ou .docx", type=["txt", "pdf", "docx"])
        lancer_fichier = st.button("Analyser le fichier", type="primary",
                                   disabled=fichier is None)

    with onglet_annote:
        st.caption("Un des 81 cas annotés à la main dans E3C : les prédictions sont comparées "
                   "à l'annotation de référence, avec un score pour le document.")
        documents = charger_documents_annotes()
        index_doc = st.selectbox(
            "Document", range(len(documents)),
            format_func=lambda i: f"{documents[i]['id']} : {' '.join(documents[i]['texte'].split()[:9])}...")
        st.markdown(f'<div class="feuille" style="font-size:.92rem;line-height:1.6;padding:1rem 1.2rem;'
                    f'max-height:260px;overflow:auto">{html.escape(documents[index_doc]["texte"])}</div>',
                    unsafe_allow_html=True)
        lancer_annote = st.button("Analyser et comparer", type="primary")

texte, erreur, verite = None, None, None
if lancer_annote:
    texte = documents[index_doc]["texte"]
    verite = verite_terrain(documents[index_doc])
elif lancer_texte:
    texte = st.session_state.get("saisie", "").strip()
    if not texte:
        erreur = "Le champ est vide : collez un texte ou choisissez un exemple."
elif lancer_fichier and fichier is not None:
    try:
        texte = lire_fichier(fichier.name, fichier.getvalue())
    except ValueError as exc:
        erreur = str(exc)

if texte:
    modele, nom_methode = None, "règles"
    if choix == REGLES_EDS:
        try:
            modele, nom_methode = charger_eds(), "règles EDS-NLP"
        except Exception as exc:
            st.sidebar.warning(f"EDS-NLP n'a pas pu être chargé ({exc}). Utilisation de nos règles.")
    elif choix.startswith("Modèle"):
        nom = choix.replace("Modèle ", "")
        try:
            modele = charger_modele(modeles[nom])
        except Exception as exc:  # torch/transformers absents, dossier incomplet...
            st.sidebar.warning(f"Le modèle n'a pas pu être chargé ({exc}). Utilisation des règles.")
    detecteur, nom_detecteur = charger_lexique(), "lexique"
    if choix_ner.startswith("Modèle"):
        nom = choix_ner.replace("Modèle ", "")
        try:
            detecteur, nom_detecteur = charger_ner(modeles_ner[nom]), nom
        except Exception as exc:
            st.sidebar.warning(f"Le modèle de repérage n'a pas pu être chargé ({exc}). Utilisation du lexique.")
    with st.spinner("Analyse..."):
        st.session_state["resultat"] = analyser(texte, detecteur, modele)
        st.session_state["methode"] = choix.replace("Modèle ", "") if choix.startswith("Modèle") and modele else nom_methode
        st.session_state["detecteur"] = nom_detecteur
        st.session_state["verite"] = verite
        st.session_state["comparaison"] = comparer(st.session_state["resultat"]["entites"], verite) if verite else None

# ------------------------------------------------------------------ résultat
with droite:
    if erreur:
        st.error(erreur)
    resultat = st.session_state.get("resultat")
    if resultat is None:
        st.markdown('<div class="vide">Le texte annoté apparaîtra ici. Collez un cas clinique à gauche, '
                    'ou choisissez un des exemples tirés du corpus E3C.</div>', unsafe_allow_html=True)
    else:
        patient = resultat["patient"]
        age = patient.get("age", {}).get("valeur", "non trouvé")
        sexe = patient.get("sexe", {}).get("valeur", "non trouvé")
        st.markdown(f'<div class="patient"><div><span>Sexe</span><b>{sexe}</b></div>'
                    f'<div><span>Âge</span><b>{age}</b></div></div>', unsafe_allow_html=True)
        comparaison = st.session_state.get("comparaison")
        if comparaison:
            afficher_scores(comparaison)
            vue = st.radio("Affichage", ["Écarts", "Prédiction", "Vérité terrain"], horizontal=True,
                           label_visibility="collapsed")
        else:
            vue = "Prédiction"

        afficher_legende(vue)
        if vue == "Écarts":
            spans = spans_ecarts(comparaison)
        elif vue == "Vérité terrain":
            spans = spans_verite(st.session_state["verite"])
        else:
            spans = spans_prediction(resultat)
        st.markdown(rendre_document(resultat["texte"], spans), unsafe_allow_html=True)

        if comparaison:
            afficher_tableau_comparaison(comparaison)
        else:
            afficher_tableau_mentions(resultat)
