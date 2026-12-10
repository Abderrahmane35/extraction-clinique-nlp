"""Outils communs pour la reconnaissance d'entités (NER) au format BIO.

Utilisés par scripts/05_preparer_ner.py (baseline lexique), par le notebook 05
(modèles BERT) et par l'interface, pour que tout le monde soit évalué de la même façon.
"""
from __future__ import annotations

import json
import re

ETIQUETTES = ["O", "B-ety", "I-ety"]

# découpage en mots proche de celui d'E3C : « l' », « d' » restent collés à l'apostrophe
_MOTS = re.compile(r"\w+['’]|\w+(?:[-.]\w+)*|[^\w\s]")


def decouper_mots(texte: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in _MOTS.finditer(texte)]


def lire_jsonl(chemin: str) -> list[dict]:
    with open(chemin, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def spans(etiquettes: list[str]) -> set[tuple[int, int]]:
    """Entités (début, fin exclue) en indices de mots.

    Un I- qui ne suit pas une entité est traité comme un début d'entité
    (les modèles produisent parfois ce genre de séquence invalide).
    """
    res, debut = set(), None
    for i, e in enumerate(list(etiquettes) + ["O"]):
        if e.startswith("B") or (e.startswith("I") and debut is None):
            if debut is not None:
                res.add((debut, i))
            debut = i
        elif e == "O" or not e:
            if debut is not None:
                res.add((debut, i))
            debut = None
    return res


def evaluer(vrais: list[list[str]], preds: list[list[str]]) -> dict:
    """Précision, rappel, F1 au niveau des entités.

    - strict : l'entité prédite doit avoir exactement les mêmes bornes ;
    - souple : il suffit qu'elle chevauche une entité de référence
      (« diabète » au lieu de « diabète non-insulinodépendant » compte juste).
    """
    tp = n_pred = n_vrai = 0
    tp_p_souple = tp_v_souple = 0
    for v, p in zip(vrais, preds):
        sv, sp = spans(v), spans(p)
        tp += len(sv & sp)
        n_pred += len(sp)
        n_vrai += len(sv)
        tp_p_souple += sum(1 for a, b in sp if any(a < d and c < b for c, d in sv))
        tp_v_souple += sum(1 for c, d in sv if any(a < d and c < b for a, b in sp))

    def f1(p, r):
        return 2 * p * r / (p + r) if p + r else 0.0

    p = tp / n_pred if n_pred else 0.0
    r = tp / n_vrai if n_vrai else 0.0
    ps = tp_p_souple / n_pred if n_pred else 0.0
    rs = tp_v_souple / n_vrai if n_vrai else 0.0
    return {"precision": p, "rappel": r, "f1": f1(p, r),
            "precision_souple": ps, "rappel_souple": rs, "f1_souple": f1(ps, rs),
            "n_vrai": n_vrai, "n_pred": n_pred}


class LexiqueNER:
    """Baseline : on étiquette toute séquence de mots qui figure telle quelle
    dans la liste des entités vues à l'entraînement (plus longue correspondance d'abord)."""

    def __init__(self, phrases_train: list[dict], longueur_min: int = 3):
        self.entrees: set[tuple[str, ...]] = set()
        for ph in phrases_train:
            for a, b in spans(ph["tags"]):
                mots = tuple(t.lower() for t in ph["tokens"][a:b])
                if len(" ".join(mots)) >= longueur_min:
                    self.entrees.add(mots)
        self.long_max = max((len(e) for e in self.entrees), default=0)

    def predire(self, tokens: list[str]) -> list[str]:
        bas = [t.lower() for t in tokens]
        tags, i = ["O"] * len(tokens), 0
        while i < len(tokens):
            for n in range(min(self.long_max, len(tokens) - i), 0, -1):
                if tuple(bas[i:i + n]) in self.entrees:
                    tags[i] = "B-ety"
                    for k in range(i + 1, i + n):
                        tags[k] = "I-ety"
                    i += n
                    break
            else:
                i += 1
        return tags
