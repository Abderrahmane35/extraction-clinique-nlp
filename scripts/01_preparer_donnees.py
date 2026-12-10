"""Étape 1 : télécharger E3C (si besoin) et produire des fichiers JSONL simples.

Usage :
    python scripts/01_preparer_donnees.py            # télécharge E3C dans data/raw/
    python scripts/01_preparer_donnees.py --e3c CHEMIN_VERS_E3C-Corpus

Sorties (data/processed/) :
    cas_cliniques.jsonl     ~1 770 cas cliniques français, texte brut (non annotés)
    annotations_l1.jsonl    81 documents annotés à la main (entités + contexte)
    annotations_l2.jsonl    168 documents annotés semi-automatiquement (entités)
    contexte_l1.csv         une ligne par entité de layer1 avec sa phrase et son contexte
"""
import argparse
import csv
import json
import os
import subprocess
import sys
from collections import Counter

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
from src.e3c import charger_annotations, charger_cas_cliniques  # noqa: E402

URL_E3C = "https://github.com/hltfbk/E3C-Corpus.git"


def telecharger(dest: str) -> str:
    chemin = os.path.join(dest, "E3C-Corpus")
    if not os.path.isdir(chemin):
        os.makedirs(dest, exist_ok=True)
        print("Téléchargement d'E3C (environ 1 Go, quelques minutes)...")
        subprocess.run(["git", "clone", "--depth", "1", URL_E3C, chemin], check=True)
    return chemin


def ecrire_jsonl(chemin, lignes):
    with open(chemin, "w", encoding="utf-8") as fh:
        for l in lignes:
            fh.write(json.dumps(l, ensure_ascii=False) + "\n")


def phrase_de(doc, entite):
    for d, f in doc.phrases:
        if d <= entite.debut < f:
            return d, doc.texte[d:f]
    return 0, doc.texte


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e3c", help="chemin d'un E3C-Corpus déjà téléchargé")
    args = ap.parse_args()

    e3c = args.e3c or telecharger(os.path.join(RACINE, "data", "raw"))
    sortie = os.path.join(RACINE, "data", "processed")
    os.makedirs(sortie, exist_ok=True)

    cas = charger_cas_cliniques(e3c)
    ecrire_jsonl(os.path.join(sortie, "cas_cliniques.jsonl"), cas)
    print(f"cas_cliniques.jsonl : {len(cas)} documents")

    docs = charger_annotations(e3c)
    for couche in ("layer1", "layer2"):
        sel = [d.to_dict() for d in docs if d.couche == couche]
        nom = f"annotations_{couche.replace('layer', 'l')}.jsonl"
        ecrire_jsonl(os.path.join(sortie, nom), sel)
        print(f"{nom} : {len(sel)} documents, {sum(len(d['entites']) for d in sel)} entités")

    # Jeu de données pour la classification du contexte (affirmé / nié / hypothétique)
    lignes = []
    for doc in docs:
        if doc.couche != "layer1":
            continue
        for e in doc.entites:
            if e.contexte is None:
                continue
            debut_phrase, phrase = phrase_de(doc, e)
            lignes.append({"doc_id": doc.id, "entite": e.texte, "cui": e.cui,
                           "debut_dans_phrase": e.debut - debut_phrase,
                           "fin_dans_phrase": e.fin - debut_phrase,
                           "phrase": phrase, "contexte": e.contexte})
    with open(os.path.join(sortie, "contexte_l1.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lignes[0].keys()))
        w.writeheader()
        w.writerows(lignes)
    print(f"contexte_l1.csv : {len(lignes)} entités ->", dict(Counter(l['contexte'] for l in lignes)))


if __name__ == "__main__":
    main()
