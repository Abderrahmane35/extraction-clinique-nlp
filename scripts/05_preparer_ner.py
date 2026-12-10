"""Étape 5 : données pour la reconnaissance d'entités cliniques (NER) + baseline lexique.

Le corpus E3C fournit les phrases déjà découpées en mots et étiquetées au format BIO
(B = début d'entité, I = suite, O = hors entité) dans preprocessed_data/clinical_entities :
- layer1 : annotation manuelle, découpage officiel train / test ;
- layer2 : annotation semi-automatique, plus volumineuse mais moins fiable (« silver »).

Usage :
    python scripts/05_preparer_ner.py --e3c CHEMIN/E3C-Corpus
    python scripts/05_preparer_ner.py            # télécharge E3C dans data/raw/ si besoin

Sorties :
    data/processed/ner_l1_train.jsonl, ner_l1_test.jsonl, ner_l2.jsonl
    resultats/baseline_ner.md
"""
import argparse
import json
import os
import sys
from collections import Counter

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
from src.ner_outils import LexiqueNER, evaluer, spans  # noqa: E402

SOURCES = {
    "ner_l1_train.jsonl": "layer1/French/train.txt",
    "ner_l1_test.jsonl": "layer1/French/test.txt",
    "ner_l2.jsonl": "layer2/French/text.txt",
}


def lire_bio(chemin: str) -> list[dict]:
    phrases, tokens, tags = [], [], []
    with open(chemin, encoding="utf-8") as fh:
        for ligne in fh:
            ligne = ligne.rstrip("\n")
            if not ligne.strip():
                if tokens:
                    phrases.append({"tokens": tokens, "tags": tags})
                    tokens, tags = [], []
                continue
            mot, tag = ligne.rsplit(" ", 1)
            tokens.append(mot)
            tags.append(tag)
    if tokens:
        phrases.append({"tokens": tokens, "tags": tags})
    return phrases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e3c", help="chemin d'un E3C-Corpus déjà téléchargé")
    args = ap.parse_args()
    if args.e3c:
        e3c = args.e3c
    else:
        from importlib import import_module
        e3c = import_module("scripts.01_preparer_donnees").telecharger(os.path.join(RACINE, "data", "raw"))
    base = os.path.join(e3c, "preprocessed_data", "clinical_entities")

    donnees = {}
    for nom, rel in SOURCES.items():
        phrases = lire_bio(os.path.join(base, rel))
        donnees[nom] = phrases
        with open(os.path.join(RACINE, "data", "processed", nom), "w", encoding="utf-8") as fh:
            for ph in phrases:
                fh.write(json.dumps(ph, ensure_ascii=False) + "\n")
        n_ent = sum(len(spans(p["tags"])) for p in phrases)
        print(f"{nom} : {len(phrases)} phrases, {sum(len(p['tokens']) for p in phrases)} mots, {n_ent} entités")

    train, test, l2 = donnees["ner_l1_train.jsonl"], donnees["ner_l1_test.jsonl"], donnees["ner_l2.jsonl"]
    vrais = [p["tags"] for p in test]

    lignes = ["# Baseline lexique pour la NER (test layer1)", "",
              "On étiquette toute suite de mots identique (casse ignorée) à une entité vue à l'entraînement.",
              "Strict : bornes exactes. Souple : l'entité prédite chevauche une entité de référence.", "",
              "| Lexique construit sur | Termes | Précision | Rappel | F1 strict | F1 souple |",
              "|---|---:|---:|---:|---:|---:|"]
    for nom, source in [("layer1 train", train), ("layer1 train + layer2", train + l2)]:
        lex = LexiqueNER(source)
        s = evaluer(vrais, [lex.predire(p["tokens"]) for p in test])
        lignes.append(f"| {nom} | {len(lex.entrees)} | {s['precision']:.3f} | {s['rappel']:.3f} | "
                      f"{s['f1']:.3f} | {s['f1_souple']:.3f} |")

    # combien d'entités du test ont déjà été vues à l'entraînement ?
    vus = {tuple(t.lower() for t in p["tokens"][a:b]) for p in train for a, b in spans(p["tags"])}
    ents_test = [tuple(t.lower() for t in p["tokens"][a:b]) for p in test for a, b in spans(p["tags"])]
    deja = sum(e in vus for e in ents_test)
    lignes += ["", f"Entités du test déjà vues telles quelles dans layer1 train : {deja} / {len(ents_test)} "
               f"({100 * deja / len(ents_test):.0f} %). Le reste ne peut pas être trouvé par un lexique : "
               "c'est là qu'un modèle doit faire la différence.", "",
               "Entités les plus fréquentes du test : " +
               ", ".join(f"{' '.join(e)} ({k})" for e, k in Counter(ents_test).most_common(12))]

    with open(os.path.join(RACINE, "resultats", "baseline_ner.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lignes) + "\n")
    print("\n".join(lignes))


if __name__ == "__main__":
    main()
