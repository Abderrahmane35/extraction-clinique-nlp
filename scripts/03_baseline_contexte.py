"""Étape 3 : baseline par règles pour la classification du contexte.

Tâche : pour une entité clinique dans une phrase, dire si elle est
affirmée, niée ou hypothétique (suspectée, évoquée, recherchée...).

- les entités « génériques » (peu nombreuses) sont regroupées avec « affirmé » ;
- le découpage train/test se fait PAR DOCUMENT (pas par entité), pour ne pas
  avoir la même phrase en apprentissage et en test. Le split est sauvegardé
  dans data/processed/split_contexte.json et sera réutilisé par les autres modèles ;
- la règle n'apprend rien, mais on la mesure sur le test pour être comparable.

Usage : python scripts/03_baseline_contexte.py
"""
import json
import os
import random
import sys

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
from src.contexte_regex import predire  # noqa: E402

PROC = os.path.join(RACINE, "data", "processed")
CLASSES = ["affirme", "nie", "hypothetique"]


def charger_split(ctx: pd.DataFrame) -> dict:
    chemin = os.path.join(PROC, "split_contexte.json")
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as fh:
            return json.load(fh)
    docs = sorted(ctx.doc_id.unique())
    random.Random(42).shuffle(docs)
    n_test = round(0.3 * len(docs))
    split = {"test": sorted(docs[:n_test]), "train": sorted(docs[n_test:])}
    with open(chemin, "w", encoding="utf-8") as fh:
        json.dump(split, fh, indent=1)
    return split


def main():
    ctx = pd.read_csv(os.path.join(PROC, "contexte_l1.csv"))
    ctx["contexte"] = ctx.contexte.replace({"generique": "affirme"})
    split = charger_split(ctx)
    test = ctx[ctx.doc_id.isin(split["test"])].copy()
    print(f"train : {ctx.doc_id.isin(split['train']).sum()} entités | test : {len(test)} entités")
    print("répartition test :", test.contexte.value_counts().to_dict())

    test["pred"] = [predire(r.phrase, r.debut_dans_phrase, r.fin_dans_phrase) for r in test.itertuples()]

    rapport = classification_report(test.contexte, test.pred, labels=CLASSES, digits=3, zero_division=0)
    cm = pd.DataFrame(confusion_matrix(test.contexte, test.pred, labels=CLASSES),
                      index=[f"vrai_{c}" for c in CLASSES], columns=[f"pred_{c}" for c in CLASSES])
    f1m = f1_score(test.contexte, test.pred, labels=CLASSES, average="macro")
    print(rapport)
    print(cm)
    print(f"F1 macro : {f1m:.3f}")

    erreurs = test[test.contexte != test.pred]
    with open(os.path.join(RACINE, "resultats", "baseline_contexte.md"), "w", encoding="utf-8") as fh:
        fh.write("# Baseline par règles : contexte des entités\n\n")
        fh.write(f"Test : {len(test)} entités, {len(split['test'])} documents. **F1 macro = {f1m:.3f}**\n\n")
        fh.write("```\n" + rapport + "\n" + cm.to_string() + "\n```\n\n## Exemples d'erreurs\n\n")
        for r in erreurs.head(25).itertuples():
            fh.write(f"- vrai **{r.contexte}**, prédit {r.pred} : *{r.entite}* dans « {r.phrase[:220]} »\n")
    test.to_csv(os.path.join(RACINE, "resultats", "predictions_regex_contexte.csv"), index=False)


if __name__ == "__main__":
    main()
