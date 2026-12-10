"""Contexte des mentions avec les règles d'EDS-NLP (AP-HP).

EDS-NLP est la bibliothèque de l'entrepôt de données de santé de l'AP-HP. Ses composants
`eds.negation` et `eds.hypothesis` sont des règles de type NegEx, écrites et validées sur de
vrais comptes rendus hospitaliers. On les utilise comme seconde référence par règles, à côté
de nos propres règles (src/contexte_regex.py).

Installation : pip install edsnlp

Même interface que ModeleContexte (src/analyse.py) : predire(exemples) renvoie, pour chaque
mention, (classe, probabilités). Les règles ne donnent pas de probabilité : on met 1 sur la classe.
"""
from __future__ import annotations

CLASSES = ("affirme", "nie", "hypothetique")


def disponible() -> bool:
    try:
        import edsnlp  # noqa: F401
        return True
    except ImportError:
        return False


class ContexteEDS:
    def __init__(self):
        import edsnlp
        import edsnlp.pipes as eds
        self.nlp = edsnlp.blank("eds")
        self.nlp.add_pipe(eds.sentences())
        self.nlp.add_pipe(eds.negation())
        self.nlp.add_pipe(eds.hypothesis())

    def _doc_vide(self, texte):
        """Texte découpé en tokens, sans encore appliquer les composants."""
        if hasattr(self.nlp, "make_doc"):
            return self.nlp.make_doc(texte)
        return self.nlp.tokenizer(texte)

    def _composants(self):
        if hasattr(self.nlp, "pipeline"):
            return [c for _, c in self.nlp.pipeline]
        return [self.nlp.get_pipe(n) for n in self.nlp.pipe_names]

    def verifier(self) -> bool:
        """Petit test sur trois phrases évidentes, avant de s'en servir pour évaluer."""
        cas = [("Le scanner ne montre pas d'embolie pulmonaire.", "embolie pulmonaire", "nie"),
               ("Une embolie pulmonaire est suspectée.", "embolie pulmonaire", "hypothetique"),
               ("Le scanner montre une embolie pulmonaire.", "embolie pulmonaire", "affirme")]
        ok = True
        for phrase, mention, attendu in cas:
            d = phrase.index(mention)
            obtenu = self.classer(phrase, d, d + len(mention))
            print(f"  EDS-NLP : {obtenu:13s} (attendu {attendu}) | {phrase}")
            ok &= obtenu == attendu
        return ok

    def classer(self, texte: str, debut: int, fin: int) -> str:
        doc = self._doc_vide(texte)
        # une étiquette est obligatoire : spaCy ignore les entités sans étiquette
        span = doc.char_span(debut, fin, label="MENTION", alignment_mode="expand")
        if span is None:
            return "affirme"
        doc.ents = [span]
        for composant in self._composants():   # sentences, negation, hypothesis
            doc = composant(doc)
        mention = doc.ents[0] if doc.ents else span
        if mention._.negation:
            return "nie"
        if mention._.hypothesis:
            return "hypothetique"
        return "affirme"

    def predire(self, exemples: list[tuple[str, int, int]]) -> list[tuple[str, dict[str, float]]]:
        """Une mention à la fois : chaque mention est jugée dans sa phrase."""
        resultat = []
        for phrase, debut, fin in exemples:
            classe = self.classer(phrase, debut, fin)
            resultat.append((classe, {c: float(c == classe) for c in CLASSES}))
        return resultat
