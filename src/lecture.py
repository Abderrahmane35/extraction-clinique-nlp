"""Lecture des fichiers déposés dans l'interface : .txt, .pdf, .docx."""
import io


def lire_fichier(nom: str, contenu: bytes) -> str:
    nom = nom.lower()
    if nom.endswith(".pdf"):
        from pypdf import PdfReader
        lecteur = PdfReader(io.BytesIO(contenu))
        texte = "\n".join(page.extract_text() or "" for page in lecteur.pages)
        if not texte.strip():
            raise ValueError("Ce PDF ne contient pas de texte sélectionnable (probablement un scan). "
                             "Copiez le texte à la main ou utilisez un PDF issu d'un traitement de texte.")
        return _nettoyer(texte)
    if nom.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(contenu))
        return _nettoyer("\n\n".join(p.text for p in doc.paragraphs))
    if nom.endswith(".txt") or nom.endswith(".md"):
        for encodage in ("utf-8", "cp1252", "latin-1"):
            try:
                return _nettoyer(contenu.decode(encodage))
            except UnicodeDecodeError:
                continue
    raise ValueError("Format non pris en charge. Formats acceptés : .txt, .pdf, .docx.")


def _nettoyer(texte: str) -> str:
    # recolle les mots coupés en fin de ligne par les PDF ("diagnos-\ntic")
    texte = texte.replace("-\n", "")
    lignes = [l.strip() for l in texte.splitlines()]
    # une ligne vide sépare les paragraphes ; sinon on recolle les lignes
    paragraphes, courant = [], []
    for l in lignes:
        if l:
            courant.append(l)
        elif courant:
            paragraphes.append(" ".join(courant))
            courant = []
    if courant:
        paragraphes.append(" ".join(courant))
    return "\n\n".join(paragraphes)
