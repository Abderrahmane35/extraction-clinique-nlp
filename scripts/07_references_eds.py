"""Étape 7 : références EDS-NLP (AP-HP), calculées sur ordinateur, sans GPU.

Les règles ne s'entraînent pas : pas besoin de Colab. Le script calcule, avec nos règles et
avec celles d'EDS-NLP :
- le contexte sur les 1 012 mentions annotées (équivalent de la validation croisée du notebook 04,
  puisque des règles n'apprennent rien) et sur le test fixe ;
- deux systèmes de bout en bout du notebook 06 : lexique + règles, vraies mentions + règles,
  sur les 45 documents de test.

Usage (environnement activé, edsnlp installé) : python scripts/07_references_eds.py
Sortie : resultats/references_eds.md
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
from src.analyse import Lexique, analyser  # noqa: E402
from src.comparaison import comparer, verite_terrain  # noqa: E402
from src.contexte_eds import ContexteEDS  # noqa: E402
from src.contexte_regex import predire as predire_regex  # noqa: E402

DONNEES = os.path.join(RACINE, "data", "processed")
CLASSES = ["affirme", "nie", "hypothetique"]


def scores_contexte(vrai, pred):
    f1 = f1_score(vrai, pred, labels=CLASSES, average=None, zero_division=0)
    return {"f1_macro": float(np.mean(f1)), **{f"f1_{c}": float(v) for c, v in zip(CLASSES, f1)},
            "exactitude": float(np.mean(np.array(vrai) == np.array(pred)))}


class MentionsAnnotees:
    def __init__(self, verite):
        self.verite = verite

    def trouver(self, texte):
        return [(v["debut"], v["fin"]) for v in self.verite]


def bout_en_bout(docs_test, verites, fabrique, modele_contexte):
    """Même calcul que la section 5 du notebook 06."""
    c = dict(n_pred=0, n_vrai=0, exact=0, trouves=0, bout_strict=0, bout_souple=0)
    vrais_ctx, preds_ctx = [], []
    nie = dict(vrai=0, pred=0, juste=0)
    for doc in docs_test:
        comp = comparer(analyser(doc["texte"], fabrique(doc), modele_contexte)["entites"], verites[doc["id"]])
        r = comp["reperage"]
        c["n_pred"] += r["n_pred"]
        c["n_vrai"] += r["n_vrai"]
        c["exact"] += r["exact"]
        c["trouves"] += r["exact"] + r["bornes"]
        for l in comp["lignes"]:
            trouvee = l.statut in ("exact", "bornes")
            ctx_ok = l.vrai_contexte is None or l.pred_contexte == l.vrai_contexte
            c["bout_strict"] += l.statut == "exact" and ctx_ok
            c["bout_souple"] += trouvee and ctx_ok
            if trouvee and l.vrai_contexte is not None:
                vrais_ctx.append(l.vrai_contexte)
                preds_ctx.append(l.pred_contexte)
            nie["vrai"] += l.vrai_contexte == "nie"
            nie["pred"] += (l.statut == "en trop" or l.vrai_contexte is not None) and l.pred_contexte == "nie"
            nie["juste"] += trouvee and l.vrai_contexte == "nie" and l.pred_contexte == "nie"

    def f1(tp, n_pred, n_vrai):
        p, r = (tp / n_pred if n_pred else 0.0), (tp / n_vrai if n_vrai else 0.0)
        return 2 * p * r / (p + r) if p + r else 0.0

    return {"reperage_f1_strict": f1(c["exact"], c["n_pred"], c["n_vrai"]),
            "reperage_f1_souple": f1(c["trouves"], c["n_pred"], c["n_vrai"]),
            "contexte_f1_macro": f1_score(vrais_ctx, preds_ctx, labels=CLASSES, average="macro", zero_division=0),
            "bout_en_bout_f1_strict": f1(c["bout_strict"], c["n_pred"], c["n_vrai"]),
            "bout_en_bout_f1_souple": f1(c["bout_souple"], c["n_pred"], c["n_vrai"]),
            "nie_f1_bout_en_bout": f1(nie["juste"], nie["pred"], nie["vrai"])}


def tableau(lignes):
    df = pd.DataFrame(lignes).set_index("methode").round(3)
    entete = "| " + " | ".join([df.index.name] + list(df.columns)) + " |"
    sep = "|" + "---|" * (len(df.columns) + 1)
    corps = ["| " + " | ".join([str(i)] + [str(v) for v in ligne]) + " |" for i, ligne in zip(df.index, df.values)]
    return "\n".join([entete, sep] + corps)


def main():
    eds = ContexteEDS()
    print("Vérification d'EDS-NLP sur trois phrases simples :")
    if not eds.verifier():
        print("ATTENTION : au moins une vérification échoue, résultats à interpréter avec prudence.")

    # --- contexte
    ctx = pd.read_csv(os.path.join(DONNEES, "contexte_l1.csv"))
    ctx["contexte"] = ctx.contexte.replace({"generique": "affirme"})
    print(f"\nContexte : {len(ctx)} mentions...")
    ctx["pred_regles"] = [predire_regex(r.phrase, r.debut_dans_phrase, r.fin_dans_phrase) for r in ctx.itertuples()]
    ctx["pred_eds"] = [eds.classer(r.phrase, r.debut_dans_phrase, r.fin_dans_phrase) for r in ctx.itertuples()]
    with open(os.path.join(DONNEES, "split_contexte.json"), encoding="utf-8") as fh:
        test = ctx[ctx.doc_id.isin(json.load(fh)["test"])]
    lignes_ctx = []
    for nom, col in [("regles", "pred_regles"), ("regles_eds_nlp", "pred_eds")]:
        lignes_ctx.append({"methode": f"{nom} (1 012 mentions)", **scores_contexte(ctx.contexte, ctx[col])})
        lignes_ctx.append({"methode": f"{nom} (test fixe, {len(test)})", **scores_contexte(test.contexte, test[col])})
    ctx[["doc_id", "entite", "contexte", "pred_regles", "pred_eds", "phrase"]].to_csv(
        os.path.join(RACINE, "resultats", "predictions_eds_contexte.csv"), index=False)

    # --- bout en bout
    with open(os.path.join(DONNEES, "split_bout_en_bout.json"), encoding="utf-8") as fh:
        split = json.load(fh)
    with open(os.path.join(DONNEES, "annotations_l1.jsonl"), encoding="utf-8") as fh:
        documents = {d["id"]: d for d in map(json.loads, fh)}
    docs_test = [documents[i] for i in split["test"]]
    verites = {d["id"]: verite_terrain(d) for d in docs_test}
    lexique = Lexique(exclure_ids=split["test"])
    print(f"Bout en bout : {len(docs_test)} documents...")
    lignes_bout = []
    for nom_sys, fabrique in [("Lexique", lambda d: lexique),
                              ("Vraies mentions", lambda d: MentionsAnnotees(verites[d["id"]]))]:
        for nom_regles, modele in [("règles", None), ("règles EDS-NLP", eds)]:
            lignes_bout.append({"methode": f"{nom_sys} + {nom_regles}",
                                **bout_en_bout(docs_test, verites, fabrique, modele)})

    texte = ("# Références par règles : nos règles et EDS-NLP (AP-HP)\n\n"
             "## Contexte\n\n" + tableau(lignes_ctx) +
             "\n\nLes règles n'apprennent rien : le score sur les 1 012 mentions est directement comparable "
             "à la validation croisée du notebook 04.\n\n"
             "## Bout en bout (45 documents de test, comme le notebook 06)\n\n" + tableau(lignes_bout) + "\n")
    with open(os.path.join(RACINE, "resultats", "references_eds.md"), "w", encoding="utf-8") as fh:
        fh.write(texte)
    print("\n" + texte)


if __name__ == "__main__":
    main()
