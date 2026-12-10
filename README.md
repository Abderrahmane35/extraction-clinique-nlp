# Extraction d'informations cliniques en français : maladies, négation et hypothèse

Projet du cours de NLP, M2 (parcours santé). L'outil lit un texte clinique en français,
**repère les pathologies et symptômes** qu'il mentionne, puis dit pour chacun s'il est
**affirmé, nié ou seulement suspecté**.

C'est le piège principal de l'extraction d'information dans les entrepôts de données de santé :
« le scanner ne montre pas d'embolie pulmonaire » ne doit pas faire entrer le patient dans une
cohorte « embolie pulmonaire ».

Le rapport (5 pages) est dans [`rapport/rapport.pdf`](rapport/rapport.pdf).

![Interface : mentions surlignées selon leur contexte](rapport/figures/interface.png)

## Essayer l'interface en un clic

1. Installer [Python](https://www.python.org/downloads/) 3.10 ou plus récent (sous Windows, cocher
   « Add python.exe to PATH » pendant l'installation).
2. Télécharger le dépôt : bouton vert **Code > Download ZIP**, puis décompresser.
3. Double-cliquer sur **`lancer.bat`** (Windows), ou lancer `./lancer.sh` dans un terminal (Mac, Linux).

Au premier lancement, le script installe les dépendances et télécharge les deux modèles
CamemBERT-bio (environ 850 Mo au total) : compter 5 à 10 minutes. Les fois suivantes, l'interface
s'ouvre en quelques secondes dans le navigateur. Tout tourne sur l'ordinateur, sans GPU.

## Ce que fait le projet

La chaîne de traitement a deux étapes, évaluées séparément puis ensemble :

| Étape | Tâche | Méthodes comparées |
|---|---|---|
| 1. Repérage | Reconnaissance d'entités (NER, étiquettes B/I/O) | lexique, CamemBERT-bio, DrBERT |
| 2. Contexte | Classification : affirmé / nié / hypothétique | règles type NegEx, règles EDS-NLP (AP-HP), CamemBERT-bio, DrBERT |

- Modèles fine-tunés : [CamemBERT-bio](https://huggingface.co/almanach/camembert-bio-base) et
  [DrBERT](https://huggingface.co/Dr-BERT/DrBERT-7GB) (biomédicaux français) ;
  [CamemBERT](https://huggingface.co/almanach/camembert-base) général dans les courbes
  d'apprentissage, pour mesurer l'apport du pré-entraînement médical.
- Références sans apprentissage : un lexique tiré des annotations, nos règles de type NegEx,
  et les règles d'[EDS-NLP](https://github.com/aphp/edsnlp), utilisées à l'AP-HP.
- Évaluation : découpage par document, validation croisée, trois graines, courbes
  d'apprentissage, F1 strict et souple, rappel sur les entités jamais vues, évaluation de
  bout en bout sur 45 documents jamais vus (références par règles ; le notebook 06 étend cette
  évaluation aux modèles), analyse d'erreurs.
- Interface Streamlit locale : coller un texte ou déposer un fichier (.txt, .pdf, .docx),
  ou comparer les prédictions à l'annotation de référence sur un document du corpus.

## Résultats principaux

**Contexte** (validation croisée par document, 1 012 mentions annotées) :

| Méthode | F1 macro | F1 nié | F1 hypothétique |
|---|---:|---:|---:|
| Règles type NegEx | 0,755 | 0,881 | 0,423 |
| Règles EDS-NLP (AP-HP) | 0,746 | 0,855 | 0,421 |
| **CamemBERT-bio** | **0,889** | **0,951** | **0,730** |
| DrBERT | 0,787 | 0,933 | 0,449 |

**Repérage** (test officiel d'E3C, 695 entités, moyenne sur 3 graines) :

| Méthode | F1 strict | F1 souple | Rappel des entités jamais vues |
|---|---:|---:|---:|
| Lexique | 0,371 à 0,474 | 0,525 à 0,640 | 0 à 0,17 |
| **CamemBERT-bio** | **0,633** | **0,860** | **0,64** |
| DrBERT | 0,597 à 0,633 | 0,812 à 0,838 | 0,51 à 0,60 |

Le détail, les écarts-types et l'évaluation de bout en bout sont dans le rapport et dans
[`resultats/`](resultats/).

## Organisation du dépôt

```
app.py                      interface Streamlit
lancer.bat, lancer.sh       installation et lancement de l'interface en un clic
src/                        code réutilisé par les scripts, les notebooks et l'interface
  e3c.py                    lecture du corpus E3C (XMI)
  analyse.py                chaîne complète : phrases, repérage, contexte, âge et sexe
  contexte_regex.py         règles de type NegEx
  contexte_eds.py           règles EDS-NLP (AP-HP)
  ner_outils.py             format BIO, lexique, métriques de NER
  comparaison.py            comparaison à l'annotation de référence
  lecture.py                lecture des fichiers .txt / .pdf / .docx
scripts/                    préparation des données et références sans GPU
notebooks/                  entraînements et évaluations (Google Colab, GPU)
  04_finetuning_contexte    contexte : modèles contre règles, validation croisée, courbes
  05_ner                    repérage : modèles contre lexique, courbes, 3 graines
  06_bout_en_bout           chaîne complète sur 45 documents jamais vus
data/processed/             données préparées à partir d'E3C
resultats/                  tableaux, prédictions, courbes, erreurs
rapport/                    rapport PDF et sa source
```

## Reproduire

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux / Mac : source .venv/bin/activate
pip install -r requirements.txt
pip install edsnlp                 # facultatif : règles EDS-NLP

python scripts/02_explorer.py          # statistiques du corpus
python scripts/03_baseline_contexte.py # règles NegEx sur le contexte
python scripts/05_preparer_ner.py --e3c CHEMIN/E3C-Corpus   # données NER + lexique
python scripts/07_references_eds.py    # nos règles et EDS-NLP : contexte et bout en bout (sans GPU)
```

Les données préparées sont déjà dans `data/processed/`. Pour tout régénérer depuis le corpus
brut : `python scripts/01_preparer_donnees.py` (télécharge E3C).

Les notebooks se lancent dans Google Colab avec un GPU T4 : copier le dépôt sur Google Drive
(`MyDrive/projet_nlp_clinique`), ouvrir le notebook, `Exécution > Tout exécuter`.
Ordre : 04 (contexte, 25 à 40 min), 05 (NER, 1 h 15 à 1 h 30), 06 (bout en bout, 25 à 40 min,
en reportant dans sa section 2 les nombres d'époques choisis par le 05). Le 06 fonctionne aussi
sur Kaggle (GPU gratuit) : il détecte l'environnement tout seul.

### Interface

```bash
python scripts/telecharger_modeles.py   # modèles publiés dans la release « modeles-v1 »
streamlit run app.py
```

Les modèles entraînés (environ 450 Mo chacun) sont trop lourds pour le dépôt : ils sont publiés
dans la [release `modeles-v1`](https://github.com/Abderrahmane35/extraction-clinique-nlp/releases)
et téléchargés dans `modeles/` par le script (ou par `lancer.bat` / `lancer.sh`). Les notebooks 04
et 05 les produisent dans `modeles/contexte_<modele>/` et `modeles/ner_<modele>/`. Sans eux,
l'interface fonctionne avec le lexique et les règles. Tout le traitement est local : aucun texte
n'est envoyé sur internet.

## Données et licence

Corpus [E3C](https://github.com/hltfbk/E3C-Corpus) (European Clinical Case Corpus), partie
française, publié sous licence **Creative Commons BY-NC** : les fichiers de `data/processed/`
en sont dérivés et restent soumis à cette licence (usage non commercial, citation d'E3C).
Ce sont des cas cliniques publiés, pas des données de patients.
