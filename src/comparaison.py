"""Comparaison des prédictions de l'interface avec la vérité terrain (documents annotés d'E3C layer1).

Pour chaque mention, on regarde :
- le repérage : la mention prédite a-t-elle les mêmes bornes qu'une mention annotée (exact),
  la chevauche-t-elle seulement (bornes différentes), ou n'existe-t-elle pas dans l'annotation (en trop) ?
  Les mentions annotées que rien ne chevauche sont « manquées » ;
- le contexte : pour une mention trouvée dont le contexte est annoté, la classe prédite est-elle la bonne ?
"""
from __future__ import annotations

from dataclasses import dataclass

NORMALISATION = {"generique": "affirme"}   # comme dans les notebooks


@dataclass
class Ligne:
    statut: str                 # exact / bornes / en trop / manquee
    pred_texte: str | None
    pred_contexte: str | None
    vrai_texte: str | None
    vrai_contexte: str | None   # None : contexte non annoté dans E3C
    debut: int
    fin: int

    @property
    def contexte_juste(self) -> bool | None:
        if self.pred_contexte is None or self.vrai_contexte is None:
            return None
        return self.pred_contexte == self.vrai_contexte


def verite_terrain(doc: dict) -> list[dict]:
    """Mentions annotées d'un document, sans chevauchements (on garde la plus longue)."""
    entites = sorted(doc["entites"], key=lambda e: (-(e["fin"] - e["debut"]), e["debut"]))
    gardees = []
    for e in entites:
        if all(e["fin"] <= g["debut"] or g["fin"] <= e["debut"] for g in gardees):
            ctx = e.get("contexte")
            gardees.append({"debut": e["debut"], "fin": e["fin"], "texte": e["texte"],
                            "contexte": NORMALISATION.get(ctx, ctx)})
    return sorted(gardees, key=lambda e: e["debut"])


def comparer(predites, vraies: list[dict]) -> dict:
    """predites : objets Entite de src.analyse ; vraies : sortie de verite_terrain."""
    lignes, utilisees = [], set()
    for p in predites:
        exact = next((i for i, v in enumerate(vraies) if (v["debut"], v["fin"]) == (p.debut, p.fin)), None)
        chevauche = exact if exact is not None else next(
            (i for i, v in enumerate(vraies) if v["debut"] < p.fin and p.debut < v["fin"] and i not in utilisees), None)
        if chevauche is None:
            lignes.append(Ligne("en trop", p.texte, p.contexte, None, None, p.debut, p.fin))
        else:
            v = vraies[chevauche]
            utilisees.add(chevauche)
            lignes.append(Ligne("exact" if exact is not None else "bornes", p.texte, p.contexte,
                                v["texte"], v["contexte"], p.debut, p.fin))
    for i, v in enumerate(vraies):
        if i not in utilisees:   # (si elle chevauche une prédiction déjà appariée, l'affichage la saute)
            lignes.append(Ligne("manquee", None, None, v["texte"], v["contexte"], v["debut"], v["fin"]))
    lignes.sort(key=lambda l: l.debut)

    n_pred = len(predites)
    n_vrai = len(vraies)
    exacts = sum(l.statut == "exact" for l in lignes)
    trouves = sum(l.statut in ("exact", "bornes") for l in lignes)

    def f1(p, r):
        return 2 * p * r / (p + r) if p + r else 0.0

    p_strict = exacts / n_pred if n_pred else 0.0
    r_strict = exacts / n_vrai if n_vrai else 0.0
    p_souple = trouves / n_pred if n_pred else 0.0
    r_souple = trouves / n_vrai if n_vrai else 0.0

    juges = [l for l in lignes if l.contexte_juste is not None]
    par_classe = {}
    for c in ("affirme", "nie", "hypothetique"):
        vraies_c = [l for l in juges if l.vrai_contexte == c]
        par_classe[c] = (sum(l.pred_contexte == c for l in vraies_c), len(vraies_c))

    return {
        "lignes": lignes,
        "reperage": {"precision": p_strict, "rappel": r_strict, "f1": f1(p_strict, r_strict),
                     "f1_souple": f1(p_souple, r_souple), "n_pred": n_pred, "n_vrai": n_vrai,
                     "exact": exacts, "bornes": trouves - exacts,
                     "en_trop": sum(l.statut == "en trop" for l in lignes),
                     "manquees": sum(l.statut == "manquee" for l in lignes)},
        "contexte": {"justes": sum(l.contexte_juste for l in juges), "juges": len(juges),
                     "par_classe": par_classe},
    }
