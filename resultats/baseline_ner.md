# Baseline lexique pour la NER (test layer1)

On étiquette toute suite de mots identique (casse ignorée) à une entité vue à l'entraînement.
Strict : bornes exactes. Souple : l'entité prédite chevauche une entité de référence.

| Lexique construit sur | Termes | Précision | Rappel | F1 strict | F1 souple |
|---|---:|---:|---:|---:|---:|
| layer1 train | 422 | 0.585 | 0.272 | 0.371 | 0.525 |
| layer1 train + layer2 | 1024 | 0.596 | 0.393 | 0.474 | 0.640 |

Entités du test déjà vues telles quelles dans layer1 train : 190 / 695 (27 %). Le reste ne peut pas être trouvé par un lexique : c'est là qu'un modèle doit faire la différence.

Entités les plus fréquentes du test : masse (13), lésions (10), tumeur (10), tuméfaction (10), douleur (7), dyspnée (6), fièvre (6), pneumomédiastin (6), céphalées (6), fébrile (6), lésion (5), pneumothorax (4)
