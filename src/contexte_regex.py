"""Baseline par règles pour le contexte d'une entité clinique (inspirée de NegEx).

Principe : on regarde une fenêtre de mots AVANT l'entité (et quelques-uns après)
à la recherche de déclencheurs de négation ou d'hypothèse. Une ponctuation forte
ou un mot de rupture (« mais », « cependant »...) arrête la portée du déclencheur.

C'est volontairement simple : le but est d'avoir un point de comparaison
pour les modèles appris (CamemBERT-bio / DrBERT) et le LLM.
"""
import re

NEGATION_AVANT = [
    r"pas de", r"pas d'", r"pas d’", r"sans", r"absence de", r"absence d'", r"aucune?",
    r"\bni\b", r"ne \w+ pas", r"n'\w+ pas", r"n’\w+ pas", r"ne \w+ plus", r"n'\w+ plus",
    r"ne \w+ aucune?", r"n'\w+ aucune?", r"négati(f|ve|fs|ves) pour", r"éliminée? ?:?",
    r"exclue?", r"non retrouvée?", r"\bnon\b", r"jamais", r"ni de", r"ni d'",
]
NEGATION_APRES = [
    r"(était|étaient|est|sont|a été|ont été|fut|furent) (éliminée?s?|écartée?s?|exclue?s?|absente?s?|négati(f|ve)s?)",
    r"absente?s?", r"négati(f|ve)s?", r"non retrouvée?s?",
]
HYPOTHESE_AVANT = [
    r"suspicion d[e']", r"suspecté(e|s|es)?", r"suspectait", r"évoqu(é|ée|és|ées|ant|ait)",
    r"probable", r"possible", r"éventuel(le)?", r"hypothèse d[e']", r"évocat(eur|rice)s? d[e']",
    r"en faveur d[e']", r"faisant (suspecter|évoquer|penser à)", r"compatibles? avec",
    r"à la recherche d[e']", r"recherch(é|ée|er)", r"risque d[e']", r"suggér(ant|ait)",
    r"diagnostic différentiel", r"\bsi\b", r"pourrait", r"aurait",
]
HYPOTHESE_APRES = [
    r"(a été|fut|était|est) (évoqué|suspecté|suspectée|évoquée|recherché|recherchée)",
    r"(fut|a été|était) (alors )?(évoqué|évoquée|suspecté|suspectée)",
    r"\?",
]
RUPTURE = r"[.;:!?]|\bmais\b|\bcependant\b|\btoutefois\b|\bpar contre\b|\bpuis\b|\bavec\b|\bet une?\b"

FENETRE_AVANT = 7   # mots
FENETRE_APRES = 4


def _fenetre_avant(phrase: str, debut: int) -> str:
    gauche = phrase[:debut]
    # on coupe à la dernière rupture
    morceaux = re.split(RUPTURE, gauche, flags=re.I)
    gauche = morceaux[-1]
    return " ".join(gauche.split()[-FENETRE_AVANT:]).lower()


def _fenetre_apres(phrase: str, fin: int) -> str:
    droite = phrase[fin:]
    m = re.search(r"[.;!]|\bmais\b", droite, flags=re.I)
    if m:
        droite = droite[:m.end()]
    return " ".join(droite.split()[:FENETRE_APRES]).lower()


def predire(phrase: str, debut: int, fin: int) -> str:
    avant, apres = _fenetre_avant(phrase, debut), _fenetre_apres(phrase, fin)
    if any(re.search(p, avant) for p in NEGATION_AVANT) or any(re.match(r"\s*" + p, apres) for p in NEGATION_APRES):
        return "nie"
    if any(re.search(p, avant) for p in HYPOTHESE_AVANT) or any(re.search(p, apres) for p in HYPOTHESE_APRES):
        return "hypothetique"
    return "affirme"


def expliquer(phrase: str, debut: int, fin: int) -> tuple[str, str | None]:
    """Même décision que `predire`, avec en plus le déclencheur trouvé (pour l'interface)."""
    avant, apres = _fenetre_avant(phrase, debut), _fenetre_apres(phrase, fin)
    for motifs, texte, mode, classe in [(NEGATION_AVANT, avant, "search", "nie"),
                                        (NEGATION_APRES, apres, "match", "nie"),
                                        (HYPOTHESE_AVANT, avant, "search", "hypothetique"),
                                        (HYPOTHESE_APRES, apres, "search", "hypothetique")]:
        for p in motifs:
            m = re.match(r"\s*" + p, texte) if mode == "match" else re.search(p, texte)
            if m:
                return classe, m.group(0).strip()
    return "affirme", None
