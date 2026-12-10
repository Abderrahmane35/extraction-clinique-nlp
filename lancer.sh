#!/usr/bin/env bash
# Lance l'interface : installe l'environnement au premier lancement, puis ouvre le navigateur.
set -e
cd "$(dirname "$0")"

PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ]; then
  echo "Python 3.10 ou plus récent est nécessaire : https://www.python.org/downloads/"
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Création de l'environnement Python..."
  "$PY" -m venv .venv
fi
source .venv/bin/activate

echo "Installation des dépendances (plusieurs minutes la première fois)..."
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
python -m pip install --quiet edsnlp >/dev/null 2>&1 || true

python scripts/telecharger_modeles.py

echo
echo "L'interface s'ouvre dans le navigateur. Ctrl+C pour l'arrêter."
python -m streamlit run app.py
