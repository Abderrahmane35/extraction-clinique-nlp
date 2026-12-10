"""Lecture du corpus E3C (partie française).

Deux sources dans le corpus :
- data_collection/French/layer*/ : fichiers JSON, texte brut + métadonnées ;
- data_annotation/French/layer1|layer2/ : fichiers XMI (format UIMA/WebAnno)
  avec les annotations manuelles (layer1) ou semi-automatiques (layer2).

Dans les XMI, on récupère :
- CLINENTITY : entités cliniques (maladies, symptômes...), avec un code UMLS (CUI) ;
- EVENT (layer1 uniquement) : événements avec leur polarité (POS/NEG)
  et leur modalité (ACTUAL / HEDGED / GENERIC...). C'est ce qui permet de savoir
  si une pathologie est affirmée, niée ou seulement suspectée.
"""
from __future__ import annotations

import glob
import json
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict

NS_CUSTOM = "http:///webanno/custom.ecore"
NS_CAS = "http:///uima/cas.ecore"
NS_SEG = "http:///de/tudarmstadt/ukp/dkpro/core/api/segmentation/type.ecore"


@dataclass
class Entite:
    debut: int
    fin: int
    texte: str
    cui: str | None = None
    # contexte déduit des EVENT qui recouvrent l'entité (layer1 seulement)
    polarite: str | None = None      # POS / NEG
    modalite: str | None = None      # ACTUAL / HEDGED / GENERIC / HYPOTHETICAL
    contexte: str | None = None      # affirme / nie / hypothetique / generique


@dataclass
class Document:
    id: str
    couche: str
    texte: str
    phrases: list[tuple[int, int]] = field(default_factory=list)
    entites: list[Entite] = field(default_factory=list)
    source: str = ""
    date: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _contexte(polarite: str | None, modalite: str | None) -> str | None:
    """Ramène polarité + modalité à 4 classes lisibles."""
    if polarite is None and modalite is None:
        return None
    if polarite == "NEG":
        return "nie"
    if modalite in ("HEDGED", "HYPOTHETICAL"):
        return "hypothetique"
    if modalite == "GENERIC":
        return "generique"
    return "affirme"


def lire_xmi(chemin: str, couche: str) -> Document:
    racine = ET.parse(chemin).getroot()
    sofa = racine.find(f"{{{NS_CAS}}}Sofa")
    texte = sofa.get("sofaString")

    meta = racine.find(f"{{{NS_CUSTOM}}}METADATA")
    doc_id = meta.get("docName") if meta is not None else os.path.basename(chemin)[:-4]

    phrases = [(int(s.get("begin")), int(s.get("end")))
               for s in racine.iter(f"{{{NS_SEG}}}Sentence")]

    events = [(int(e.get("begin")), int(e.get("end")), e.get("polarity"), e.get("contextualModality"))
              for e in racine.iter(f"{{{NS_CUSTOM}}}EVENT")]

    entites = []
    for c in racine.iter(f"{{{NS_CUSTOM}}}CLINENTITY"):
        d, f = int(c.get("begin")), int(c.get("end"))
        # l'EVENT associé est celui qui chevauche l'entité (souvent sa tête nominale)
        recouvrants = [e for e in events if e[0] < f and d < e[1]]
        pol = mod = None
        if recouvrants:
            # si un des événements est nié, l'entité est niée
            pol = "NEG" if any(e[2] == "NEG" for e in recouvrants) else recouvrants[0][2]
            mods = [e[3] for e in recouvrants]
            mod = next((m for m in mods if m in ("HEDGED", "HYPOTHETICAL", "GENERIC")), mods[0])
        entites.append(Entite(d, f, texte[d:f], c.get("entityID"), pol, mod, _contexte(pol, mod)))
    entites.sort(key=lambda e: e.debut)

    return Document(
        id=doc_id, couche=couche, texte=texte, phrases=phrases, entites=entites,
        source=meta.get("docSource", "") if meta is not None else "",
        date=meta.get("docTime", "") if meta is not None else "",
    )


def charger_annotations(racine_e3c: str, couches=("layer1", "layer2")) -> list[Document]:
    docs = []
    for couche in couches:
        for chemin in sorted(glob.glob(os.path.join(racine_e3c, "data_annotation", "French", couche, "*.xml"))):
            docs.append(lire_xmi(chemin, couche))
    return docs


def charger_cas_cliniques(racine_e3c: str) -> list[dict]:
    """Tous les cas cliniques français (layers 1 à 3), sans les notices du Ministère."""
    docs, vus = [], set()
    for couche in ("layer1", "layer2", "layer3"):
        for chemin in sorted(glob.glob(os.path.join(racine_e3c, "data_collection", "French", couche, "*.json"))):
            with open(chemin, encoding="utf-8") as fh:
                d = json.load(fh)
            if d.get("type") not in ("journal", "pubmed"):
                continue
            cle = d["text"].strip()[:300]
            if cle in vus:          # doublons éventuels entre couches
                continue
            vus.add(cle)
            docs.append({"id": d["id"], "couche": couche, "source": d.get("source", ""),
                         "type": d.get("type"), "date": d.get("publication_date", ""),
                         "url": d.get("url", ""), "texte": d["text"]})
    return docs
