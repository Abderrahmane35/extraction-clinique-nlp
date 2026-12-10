"""Télécharge les modèles entraînés (publiés dans la release GitHub du projet) dans modeles/.

Appelé par lancer.bat / lancer.sh avant d'ouvrir l'interface. Ne fait rien si les modèles
sont déjà là. En cas d'échec (pas d'internet...), l'interface fonctionne quand même avec le
lexique et les règles.

Usage : python scripts/telecharger_modeles.py
"""
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, "modeles")
RELEASE = "https://github.com/Abderrahmane35/extraction-clinique-nlp/releases/download/modeles-v1"
MODELES = ["ner_camembert-bio", "contexte_camembert-bio"]


def progression(blocs, taille_bloc, total):
    if total > 0:
        fait = min(blocs * taille_bloc, total)
        print(f"\r  {fait / 1e6:6.0f} / {total / 1e6:.0f} Mo", end="", flush=True)


def installer(nom: str) -> bool:
    cible = os.path.join(DOSSIER, nom)
    if os.path.exists(os.path.join(cible, "config.json")):
        print(f"{nom} : déjà présent")
        return True
    url = f"{RELEASE}/{nom}.zip"
    print(f"{nom} : téléchargement (environ 420 Mo, une seule fois)")
    with tempfile.TemporaryDirectory() as tmp:
        archive = os.path.join(tmp, f"{nom}.zip")
        try:
            urllib.request.urlretrieve(url, archive, progression)
            print()
        except Exception as exc:  # pas d'internet, release absente...
            print(f"\n  impossible de télécharger {url} ({exc})")
            return False
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(tmp)
        # l'archive contient soit le dossier du modèle, soit directement ses fichiers
        trouve = next((r for r, _, f in os.walk(tmp) if "config.json" in f), None)
        if trouve is None:
            print("  archive inattendue : pas de config.json")
            return False
        os.makedirs(DOSSIER, exist_ok=True)
        shutil.rmtree(cible, ignore_errors=True)
        shutil.copytree(trouve, cible)
    print(f"  installé dans {cible}")
    return True


def eviter_question_streamlit():
    """Au tout premier lancement, Streamlit demande une adresse e-mail dans le terminal."""
    chemin = os.path.join(os.path.expanduser("~"), ".streamlit", "credentials.toml")
    if not os.path.exists(chemin):
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as fh:
            fh.write('[general]\nemail = ""\n')


def main():
    eviter_question_streamlit()
    ok = all([installer(nom) for nom in MODELES])
    if not ok:
        print("\nCertains modèles manquent : l'interface utilisera le lexique et les règles à leur place.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
