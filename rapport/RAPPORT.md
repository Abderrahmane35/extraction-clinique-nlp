# Extraction d'informations cliniques en français : repérage des maladies et détection de la négation

**Abderrahmane Mamoun**, projet du cours de NLP, M2 parcours santé, décembre 2026.
Code, données préparées et résultats : https://github.com/Abderrahmane35/extraction-clinique-nlp

## 1. Objectif

Dans un entrepôt de données de santé, une grande partie de l'information sur le patient n'existe
qu'en texte libre : comptes rendus, courriers, cas cliniques. Pour constituer une cohorte (« les
patients ayant eu une embolie pulmonaire »), il faut d'abord **repérer** les maladies et symptômes
mentionnés, puis savoir s'ils sont **affirmés, niés ou seulement suspectés**. Une recherche par
mots-clés échoue sur ce second point : « l'angioscanner n'a pas montré d'embolie pulmonaire »
contient le mot cherché alors que le patient n'en a pas.

Ce projet construit et évalue une chaîne de traitement en deux étapes, sur des textes cliniques en
français : (1) la **reconnaissance des entités** cliniques (NER), (2) la **classification de leur
contexte** (affirmé, nié, hypothétique). Pour chaque étape, des méthodes simples servent de
référence face à des modèles de langue biomédicaux fine-tunés, y compris les règles utilisées par
l'entrepôt de données de l'AP-HP. La chaîne est rendue utilisable dans une interface locale.

## 2. Données

Le corpus **E3C** (European Clinical Case Corpus, licence CC BY-NC) rassemble des cas cliniques
publiés, en cinq langues. Partie française utilisée :

- **Layer 1** : 81 documents annotés à la main. 1 327 mentions cliniques (maladies, symptômes,
  signes) avec leur code UMLS ; pour 1 012 d'entre elles, un contexte déduit des annotations
  d'événements : affirmé 84 %, nié 11 %, hypothétique 3 %, générique 2 % (regroupé avec affirmé).
- **Layer 2** : 168 documents annotés semi-automatiquement (2 033 mentions), moins fiables.
- **Layer 3** : des milliers de documents sans annotation, dont 1 007 cas cliniques uniques une fois
  retirés les doublons (même article sous deux identifiants), utilisés pour l'exploration.

Pour la NER, E3C fournit les phrases au format BIO avec un découpage officiel par document :
36 documents d'entraînement (504 phrases, 569 entités) et 45 de test (605 phrases, 695 entités).
Seules **27 % des entités du test** apparaissent telles quelles à l'entraînement : un système qui ne
fait que reconnaître des termes connus est donc limité d'emblée.

## 3. Méthodes

**Repérage des entités.** La référence est un **lexique** : toute suite de mots identique à une
entité vue à l'entraînement est étiquetée. Les modèles sont fine-tunés en classification de tokens
(une étiquette B, I ou O par mot, prédite sur le premier sous-mot) ; deux jeux d'entraînement sont
comparés, layer 1 seul ou layer 1 + layer 2.

**Contexte.** Deux références par règles : nos **règles de type NegEx** (déclencheurs de négation
et d'hypothèse cherchés dans les 7 mots avant et les 4 mots après la mention, portée arrêtée par la
ponctuation ou « mais ») et les règles d'**EDS-NLP**, la bibliothèque de l'entrepôt de données de
l'AP-HP. Les modèles sont fine-tunés en classification de séquence : la mention est encadrée par
des marqueurs dans sa phrase (« ne montrait pas d' `<e>` embolie pulmonaire `</e>` ») et la perte
est pondérée par classe pour ne pas ignorer les classes rares.

**Modèles comparés.** **CamemBERT-bio** (CamemBERT dont le pré-entraînement a été prolongé sur des
textes biomédicaux français) et **DrBERT** (pré-entraîné de zéro sur un corpus médical français).
Le **CamemBERT** général sert de point de comparaison dans les courbes d'apprentissage, pour
mesurer ce qu'apporte le pré-entraînement médical.

**Protocole d'évaluation.** Toutes les séparations se font **par document**, pour qu'une phrase ne
soit jamais à la fois en entraînement et en test. Le contexte est évalué en **validation croisée**
(5 plis stratifiés), car un test fixe ne contient que 6 mentions hypothétiques. La NER est évaluée
sur le test officiel, avec **3 graines** (moyenne et écart-type), en F1 **strict** (bornes exactes)
et **souple** (chevauchement), et avec le **rappel des entités jamais vues**. Les nombres d'époques
sont choisis sur des **courbes d'apprentissage** mesurées sur une validation prise dans
l'entraînement, jamais sur le test. Enfin, une **évaluation de bout en bout** applique la chaîne de
l'interface au texte brut des 45 documents de test : une mention n'est réussie que si elle est
trouvée **et** correctement jugée.

## 4. Résultats

**Tableau 1. Contexte, validation croisée par document (1 012 mentions).**

| Méthode | F1 macro | F1 affirmé | F1 nié | F1 hypothétique |
|---|---:|---:|---:|---:|
| Règles type NegEx (les nôtres) | 0,755 | 0,960 | 0,881 | 0,423 |
| Règles EDS-NLP (AP-HP) | 0,746 | 0,962 | 0,855 | 0,421 |
| **CamemBERT-bio** | **0,889** | **0,985** | **0,951** | **0,730** |
| DrBERT | 0,787 | 0,978 | 0,933 | 0,449 |

Les règles n'apprenant rien, elles sont évaluées sur les 1 012 mentions, ce qui équivaut à la
validation croisée. **CamemBERT-bio dépasse de 13 à 14 points les deux systèmes de règles**, y
compris celui de l'AP-HP, conçu sur de vrais comptes rendus hospitaliers. Nos règles et celles
d'EDS-NLP font jeu égal : la référence n'a donc pas été choisie trop faible. Toutes deux plafonnent
sur les hypothèses (15 et 12 retrouvées sur 32, contre 23 pour CamemBERT-bio) : les tournures
d'hypothèse (« évoquée devant », « à éliminer ») sont trop variées pour une liste de déclencheurs.
La négation simple, elle, est déjà bien traitée par des règles. L'écart-type entre plis est élevé
pour toutes les méthodes (environ 0,09, avec 6 à 7 hypothèses par pli), mais le classement est le
même sur l'ensemble des prédictions. Sur le seul test fixe, EDS-NLP passe devant nos règles (0,781
contre 0,684), mais l'écart tient presque entièrement à ses 6 hypothèses : c'est la raison d'être
de la validation croisée.

**Tableau 2. Repérage, test officiel (695 entités), moyenne ± écart-type sur 3 graines.**

| Méthode | Entraînement | F1 strict | F1 souple | Rappel entités nouvelles |
|---|---|---:|---:|---:|
| Lexique | layer 1 | 0,371 | 0,525 | 0 |
| Lexique | layer 1 + 2 | 0,474 | 0,640 | 0,17 |
| **CamemBERT-bio** | layer 1 | **0,633 ± 0,017** | **0,860** | **0,64** |
| CamemBERT-bio | layer 1 + 2 | 0,633 ± 0,004 | 0,828 | 0,54 |
| DrBERT | layer 1 | 0,597 ± 0,004 | 0,838 | 0,60 |
| DrBERT | layer 1 + 2 | 0,633 ± 0,010 | 0,812 | 0,51 |

Les modèles gagnent 16 à 26 points de F1 strict sur le lexique et retrouvent environ 60 % des
entités jamais vues. L'écart entre F1 strict (0,63) et souple (0,86) montre que la plupart des
erreurs portent sur les **bornes** et non sur la détection. Ajouter layer 2 ne change pas le F1
strict mais rend le modèle plus conservateur : meilleure précision, rappel plus faible, surtout sur
les entités nouvelles (0,54 contre 0,64) ; l'annotation semi-automatique, plus courte et plus
« lexicale », lui apprend à s'en tenir aux termes connus.

**Courbes d'apprentissage (figure 1).** Le F1 de validation de CamemBERT-bio dépasse 0,6 dès la
4ᵉ époque puis oscille entre 0,59 et 0,66 : tout nombre d'époques entre 6 et 12 se vaut. Entraîné
dans les mêmes conditions, CamemBERT général démarre plus lentement (F1 nul pendant trois époques)
et plafonne plus bas (meilleur F1 de validation 0,62 contre 0,66) : c'est un signe de l'apport du
pré-entraînement médical, à confirmer sur le test. DrBERT amène sa perte d'entraînement presque à
zéro tandis que sa perte de validation remonte dès la 2ᵉ époque : il apprend son jeu
d'entraînement par cœur, ce qui suggère un taux d'apprentissage trop élevé pour lui.

![Figure 1. Courbes d'apprentissage de la NER pour CamemBERT-bio et DrBERT (perte et F1 de validation par époque, 15 % de l'entraînement mis de côté).](../resultats/courbes_ner.png)

**Tableau 3. Bout en bout, 45 documents jamais vus (715 mentions annotées), lexique construit sans
ces documents.**

| Système | F1 repérage souple | F1 bout en bout souple | F1 négations de bout en bout |
|---|---:|---:|---:|
| Lexique + nos règles | 0,651 | 0,619 | 0,453 |
| Lexique + règles EDS-NLP | 0,651 | 0,633 | 0,486 |
| Vraies mentions + nos règles | 1 | 0,945 | 0,864 |
| Vraies mentions + règles EDS-NLP | 1 | 0,955 | 0,882 |

Ce tableau isole un résultat important : avec les mentions parfaites, les règles retrouvent bien
les négations (0,86 à 0,88) ; avec le lexique, on tombe sous 0,5. **La plupart des négations perdues
le sont au repérage, pas au jugement** : améliorer la NER compte autant que le modèle de contexte.
La NER fine-tunée trouvant bien plus d'entités que le lexique (F1 souple 0,86 contre 0,64 au
tableau 2), c'est elle qui devrait apporter le gain le plus important de bout en bout.

## 5. Analyse d'erreurs

Pour la meilleure configuration de NER, les erreurs se répartissent entre **bornes** (134 :
« papules » au lieu de « papules hypopigmentées »), **entités manquées** (114 : surtout des
abréviations comme « SHR », « HVC », et des adjectifs isolés comme « inflammatoires ») et **entités en
trop** (124). Parmi ces dernières, beaucoup sont de vraies entités cliniques absentes de
l'annotation (« dyspnée », « apyrétique », « contracture ») : le score strict sous-estime le modèle,
et l'annotation de référence est elle-même irrégulière sur les bornes (« masse » seule ou « masse
hypoéchogène » selon les phrases).

Pour le contexte, les règles échouent surtout sur la **portée** : dans « sans antécédent, admise
pour une dyspnée », le « sans » est appliqué à la dyspnée (figure 2). Un choix d'annotation pèse
aussi : E3C considère « en faveur d'un pneumothorax » comme affirmé, quand une règle le lit comme
une hypothèse.

## 6. Interface

Une application **Streamlit** rend la chaîne utilisable : on colle un texte ou on dépose un fichier
(.txt, .pdf, .docx) et chaque mention est surlignée selon son contexte, avec l'âge et le sexe du
patient et un tableau exportable. On choisit la méthode de chaque étape (lexique ou NER, règles ou
modèle). Un onglet compare les prédictions à l'annotation de référence sur les documents d'E3C, avec
un score par document. **Tout le traitement est local** : aucun texte n'est envoyé sur internet,
contrainte indispensable pour des données de santé.

![Figure 2. L'interface (lexique et règles). Deux erreurs typiques des règles : « dyspnée d'effort » marquée niée à cause du « sans » qui précède, « tachycardie » marquée hypothétique.](figures/interface.png)

## 7. Limites et perspectives

- **Des cas publiés, pas des comptes rendus réels.** Les textes d'E3C sont rédigés, souvent rares et
  pédagogiques. De vrais comptes rendus hospitaliers sont plus courts, plus abrégés et plus bruités :
  les scores ne s'y transposeraient pas tels quels.
- **Peu de données annotées** (81 documents), d'où des scores variables entre graines et entre plis,
  et seulement 32 hypothèses pour apprendre cette classe.
- **Une annotation imparfaite**, qui pénalise des prédictions correctes.
- **Une proximité entre pré-entraînement et test** : le corpus de pré-entraînement de CamemBERT-bio
  inclut la couche non annotée d'E3C. Nous avons vérifié qu'aucun des 81 documents annotés n'y figure,
  mais le modèle a vu des textes du même genre.
- **Une évaluation de bout en bout incomplète** : la chaîne avec les deux modèles fine-tunés, entraînés
  sans les documents de test, n'a pas pu être exécutée faute de quota GPU. Le notebook correspondant
  (`06_bout_en_bout`) est fourni dans le dépôt, de même que la comparaison complète au CamemBERT
  général (notebooks 04 et 05).

Pistes : tester le modèle de contexte sur un autre corpus français annoté en négation (CAS, ESSAI)
pour mesurer sa généralisation ; ajouter des données de NER d'un autre genre (QUAERO) ; comparer à
une NER sans entraînement (CamemBERT-bio-GLiNER) ; étendre le contexte à la temporalité
(antécédent, examen à venir) et au sujet (patient ou famille).
