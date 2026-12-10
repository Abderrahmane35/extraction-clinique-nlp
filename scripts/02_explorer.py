"""Étape 2 : exploration du corpus.

- taille des documents ;
- fréquence de quelques variables candidates (âge, tabac, IMC...) par expressions régulières,
  pour décider lesquelles sont assez présentes pour être extraites et évaluées ;
- statistiques des entités annotées et de leur contexte.

Usage : python scripts/02_explorer.py
Sortie : resultats/exploration.md
"""
import json
import os
import re
from collections import Counter

import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(RACINE, "data", "processed")

VARIABLES = {
    "âge": r"\b\d{1,3}\s?(ans|mois)\b",
    "sexe": r"\b(patiente?|femme|homme|garçon|fille|nourrisson|parturiente)\b",
    "antécédents": r"\b(antécédents?|ATCD)\b",
    "fièvre / température": r"\b(température|fièvre|fébrile|°C)",
    "état général / OMS": r"\b(ECOG|OMS\s?[0-4]|performance status|état général)",
    "tabac": r"\b(tabagi\w*|fum(eur|euse|ait)|cigarettes?|paquets?[- ]années?)",
    "tension artérielle": r"\b(tension artérielle|pression artérielle|TA)\b.{0,15}\d",
    "HTA": r"\b(HTA|hypertension artérielle|hypertendue?)\b",
    "diabète": r"\bdiab[éè]t\w*",
    "poids": r"\b(pes(ait|ant)|poids)\b.{0,20}\d+\s?(kg|kilo)",
    "IMC": r"\b(IMC|indice de masse corporelle|kg/m2|kg/m²)",
    "alcool": r"\b(alcool\w*|éthyli\w*|oenoli\w*)",
    "score de Glasgow": r"\b(Glasgow|GCS)\b",
}
SENSIBLE_CASSE = {"tension artérielle", "HTA", "IMC", "score de Glasgow"}


def lire_jsonl(nom):
    with open(os.path.join(PROC, nom), encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def main():
    cas = lire_jsonl("cas_cliniques.jsonl")
    n = len(cas)
    longueurs = pd.Series([len(c["texte"].split()) for c in cas])

    lignes = ["# Exploration du corpus E3C (français)", "",
              f"**{n} cas cliniques uniques** (doublons retirés), "
              f"{longueurs.median():.0f} mots en médiane (min {longueurs.min()}, max {longueurs.max()}).", "",
              "## Fréquence des variables candidates", "",
              "| Variable | Documents | % |", "|---|---:|---:|"]
    for nom, motif in VARIABLES.items():
        flags = 0 if nom in SENSIBLE_CASSE else re.I
        k = sum(1 for c in cas if re.search(motif, c["texte"], flags))
        lignes.append(f"| {nom} | {k} | {100 * k / n:.1f} |")

    for couche in ("l1", "l2"):
        docs = lire_jsonl(f"annotations_{couche}.jsonl")
        ents = [e for d in docs for e in d["entites"]]
        lignes += ["", f"## Entités cliniques annotées ({couche})", "",
                   f"{len(docs)} documents, {len(ents)} entités, "
                   f"{len({e['cui'] for e in ents if e['cui']})} codes UMLS différents.", "",
                   "Entités les plus fréquentes : " +
                   ", ".join(f"{t} ({k})" for t, k in Counter(e['texte'].lower() for e in ents).most_common(15))]

    ctx = pd.read_csv(os.path.join(PROC, "contexte_l1.csv"))
    lignes += ["", "## Contexte des entités (layer1)", "",
               "| Contexte | Entités | % |", "|---|---:|---:|"]
    for k, v in ctx["contexte"].value_counts().items():
        lignes.append(f"| {k} | {v} | {100 * v / len(ctx):.1f} |")
    lignes += ["", "Exemples d'entités niées :", ""]
    for _, r in ctx[ctx.contexte == "nie"].head(5).iterrows():
        lignes.append(f"- **{r.entite}** : « {r.phrase[:200]} »")
    lignes += ["", "Exemples d'entités hypothétiques :", ""]
    for _, r in ctx[ctx.contexte == "hypothetique"].head(5).iterrows():
        lignes.append(f"- **{r.entite}** : « {r.phrase[:200]} »")

    os.makedirs(os.path.join(RACINE, "resultats"), exist_ok=True)
    chemin = os.path.join(RACINE, "resultats", "exploration.md")
    with open(chemin, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lignes) + "\n")
    print("\n".join(lignes))


if __name__ == "__main__":
    main()
