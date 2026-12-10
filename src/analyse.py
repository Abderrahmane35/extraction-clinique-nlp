"""Chaîne d'analyse utilisée par l'interface.

1. découpage en phrases ;
2. repérage des entités cliniques (provisoirement par lexique, en attendant le modèle NER) ;
3. contexte de chaque entité : affirmé / nié / hypothétique (règles ou modèle fine-tuné) ;
4. âge et sexe du patient (règles), avec le passage du texte qui les justifie.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

from src.contexte_regex import expliquer as expliquer_regex

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- phrases

_ABREVIATIONS = r"(?<!\bDr)(?<!\bPr)(?<!\bM)(?<!\bMme)(?<!\bcf)(?<!\bvs)(?<!\bp)(?<!\bn°)"
_FIN_PHRASE = re.compile(_ABREVIATIONS + r"[.!?]+(?=\s+[A-ZÀ-ÖØ-Ý0-9«(])|\n\s*\n")


def decouper_phrases(texte: str) -> list[tuple[int, int]]:
    phrases, debut = [], 0
    for m in _FIN_PHRASE.finditer(texte):
        fin = m.end()
        if texte[debut:fin].strip():
            phrases.append((debut, fin))
        debut = fin
    if texte[debut:].strip():
        phrases.append((debut, len(texte)))
    # on retire les espaces en bord de phrase
    propres = []
    for d, f in phrases:
        while d < f and texte[d].isspace():
            d += 1
        while f > d and texte[f - 1].isspace():
            f -= 1
        propres.append((d, f))
    return propres


# ---------------------------------------------------------------- entités (lexique)

class Lexique:
    """Termes cliniques annotés dans E3C (layers 1 et 2).

    Un terme absent du corpus ne sera pas repéré : c'est la référence simple face au modèle NER.
    `exclure_ids` : documents à ne pas utiliser (ceux du test, pour une évaluation honnête).
    """

    def __init__(self, fichiers=("annotations_l1.jsonl", "annotations_l2.jsonl"), longueur_min=3,
                 exclure_ids=()):
        exclure_ids = set(exclure_ids)
        termes = set()
        for nom in fichiers:
            chemin = os.path.join(RACINE, "data", "processed", nom)
            if not os.path.exists(chemin):
                continue
            with open(chemin, encoding="utf-8") as fh:
                for ligne in fh:
                    doc = json.loads(ligne)
                    if doc["id"] in exclure_ids:
                        continue
                    for e in doc["entites"]:
                        t = " ".join(e["texte"].split())
                        if len(t) >= longueur_min and not t.isdigit():
                            termes.add(t.lower())
        self.termes = sorted(termes, key=len, reverse=True)
        motif = "|".join(re.escape(t).replace(r"\ ", r"\s+") for t in self.termes)
        self._regex = re.compile(rf"(?<!\w)(?:{motif})(?!\w)", re.IGNORECASE) if self.termes else None

    def __len__(self):
        return len(self.termes)

    def trouver(self, texte: str) -> list[tuple[int, int]]:
        if self._regex is None:
            return []
        return [(m.start(), m.end()) for m in self._regex.finditer(texte)]


# ---------------------------------------------------------------- contexte (modèle)

def modeles_disponibles(prefixe: str = "contexte_") -> dict[str, str]:
    """Dossiers modeles/<prefixe><nom>/ : contexte_ (notebook 04) ou ner_ (notebook 05)."""
    dossier = os.path.join(RACINE, "modeles")
    if not os.path.isdir(dossier):
        return {}
    return {n[len(prefixe):]: os.path.join(dossier, n) for n in sorted(os.listdir(dossier))
            if n.startswith(prefixe) and os.path.exists(os.path.join(dossier, n, "config.json"))}


class ModeleNER:
    """Repérage des entités par le modèle fine-tuné du notebook 05 (remplace le lexique)."""

    def __init__(self, dossier: str):
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer
        self._torch = torch
        self.tok = AutoTokenizer.from_pretrained(dossier)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.modele = AutoModelForTokenClassification.from_pretrained(dossier).eval().to(self.device)
        self.id2label = self.modele.config.id2label

    def trouver(self, texte: str) -> list[tuple[int, int, float]]:
        """Entités (début, fin, confiance). La confiance est la probabilité moyenne que le modèle
        donne à l'étiquette choisie, sur les mots de l'entité."""
        from src.ner_outils import decouper_mots, spans
        resultat = []
        for ps, pf in decouper_phrases(texte):
            mots = decouper_mots(texte[ps:pf])
            if not mots:
                continue
            enc = self.tok([m for m, _, _ in mots], is_split_into_words=True, truncation=True,
                           max_length=256, return_tensors="pt")
            with self._torch.no_grad():
                entree = {k: v.to(self.device) for k, v in enc.items()}
                probas = self._torch.softmax(self.modele(**entree).logits[0], -1)
            meilleures, preds = probas.max(-1)
            meilleures, preds = meilleures.tolist(), preds.tolist()
            tags, conf, precedent = ["O"] * len(mots), [1.0] * len(mots), None
            for pos, m in enumerate(enc.word_ids(0)):
                if m is not None and m != precedent:
                    tags[m] = self.id2label[preds[pos]]
                    conf[m] = meilleures[pos]
                precedent = m
            for a, b in sorted(spans(tags)):
                resultat.append((ps + mots[a][1], ps + mots[b - 1][2], sum(conf[a:b]) / (b - a)))
        return resultat


class ModeleContexte:
    MARQUEURS = ("<e>", "</e>")
    FENETRE = 300

    def __init__(self, dossier: str):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self._torch = torch
        self.tok = AutoTokenizer.from_pretrained(dossier)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.modele = AutoModelForSequenceClassification.from_pretrained(dossier).eval().to(self.device)
        self.id2label = self.modele.config.id2label

    def predire(self, exemples: list[tuple[str, int, int]]) -> list[tuple[str, dict[str, float]]]:
        """Pour chaque entité : (classe prédite, probabilité de chaque classe)."""
        textes = [f"{p[max(0, d - self.FENETRE):d]}{self.MARQUEURS[0]} {p[d:f]} {self.MARQUEURS[1]}{p[f:f + self.FENETRE]}"
                  for p, d, f in exemples]
        sorties = []
        with self._torch.no_grad():
            for i in range(0, len(textes), 32):
                enc = self.tok(textes[i:i + 32], truncation=True, max_length=160, padding=True, return_tensors="pt")
                enc = {k: v.to(self.device) for k, v in enc.items()}
                sorties += self._torch.softmax(self.modele(**enc).logits, -1).tolist()
        resultat = []
        for probas in sorties:
            d = {self.id2label[k]: v for k, v in enumerate(probas)}
            resultat.append((max(d, key=d.get), d))
        return resultat


# ---------------------------------------------------------------- patient

_AGE = re.compile(r"(?:âgée?\s+de\s+|de\s+|,\s*)(\d{1,3})\s*(ans|mois|jours)\b", re.I)
_SEXE = [
    (re.compile(r"\b(patiente|femme|fille|fillette|parturiente|gestante|primipare|multipare|mère)\b", re.I), "Femme"),
    (re.compile(r"\b(homme|garçon|patient|nourrisson de sexe masculin|monsieur)\b", re.I), "Homme"),
]


def infos_patient(texte: str) -> dict:
    """Premières mentions de l'âge et du sexe, avec leur position dans le texte."""
    infos = {}
    m = _AGE.search(texte[:1500])
    if m:
        infos["age"] = {"valeur": f"{m.group(1)} {m.group(2).lower()}", "debut": m.start(1), "fin": m.end(2)}
    candidats = []
    for regex, valeur in _SEXE:
        m = regex.search(texte[:1500])
        if m:
            candidats.append((m.start(), valeur, m))
    if candidats:
        _, valeur, m = min(candidats)
        infos["sexe"] = {"valeur": valeur, "debut": m.start(), "fin": m.end()}
    return infos


# ---------------------------------------------------------------- chaîne complète

@dataclass
class Entite:
    debut: int
    fin: int
    texte: str
    contexte: str
    phrase: str
    confiance_reperage: float | None = None   # modèle NER seulement
    confiance_contexte: float | None = None   # modèle de contexte seulement
    probas_contexte: dict | None = None       # probabilité de chaque classe (modèle de contexte)
    declencheur: str | None = None            # mot qui a déclenché la règle (règles seulement)


def analyser(texte: str, detecteur, modele: ModeleContexte | None = None) -> dict:
    """detecteur : un Lexique ou un ModeleNER (tous deux ont une méthode trouver(texte))."""
    phrases = decouper_phrases(texte)
    trouvees = detecteur.trouver(texte)

    exemples, positions = [], []
    for trouve in trouvees:
        d, f = trouve[0], trouve[1]
        conf_reperage = trouve[2] if len(trouve) > 2 else None   # le lexique ne donne pas de confiance
        ps, pf = next(((a, b) for a, b in phrases if a <= d < b), (0, len(texte)))
        phrase = texte[ps:pf]
        exemples.append((phrase, d - ps, min(f, pf) - ps))
        positions.append((d, f, phrase, conf_reperage))

    entites = []
    if modele is not None and exemples:
        for (d, f, phrase, cr), (classe, probas) in zip(positions, modele.predire(exemples)):
            entites.append(Entite(d, f, texte[d:f], classe, phrase, cr, probas[classe], probas))
    else:
        for (d, f, phrase, cr), (p, a, b) in zip(positions, exemples):
            classe, declencheur = expliquer_regex(p, a, b)
            entites.append(Entite(d, f, texte[d:f], classe, phrase, cr, declencheur=declencheur))
    return {"texte": texte, "entites": entites, "patient": infos_patient(texte), "n_phrases": len(phrases)}
