# Références par règles : nos règles et EDS-NLP (AP-HP)

## Contexte

| methode | f1_macro | f1_affirme | f1_nie | f1_hypothetique | exactitude |
|---|---|---|---|---|---|
| regles (1 012 mentions) | 0.755 | 0.96 | 0.881 | 0.423 | 0.932 |
| regles (test fixe, 312) | 0.684 | 0.954 | 0.897 | 0.2 | 0.923 |
| regles_eds_nlp (1 012 mentions) | 0.746 | 0.962 | 0.855 | 0.421 | 0.934 |
| regles_eds_nlp (test fixe, 312) | 0.781 | 0.964 | 0.833 | 0.545 | 0.939 |

Les règles n'apprennent rien : le score sur les 1 012 mentions est directement comparable à la validation croisée du notebook 04.

## Bout en bout (45 documents de test, comme le notebook 06)

| methode | reperage_f1_strict | reperage_f1_souple | contexte_f1_macro | bout_en_bout_f1_strict | bout_en_bout_f1_souple | nie_f1_bout_en_bout |
|---|---|---|---|---|---|---|
| Lexique + règles | 0.469 | 0.651 | 0.787 | 0.451 | 0.619 | 0.453 |
| Lexique + règles EDS-NLP | 0.469 | 0.651 | 0.879 | 0.457 | 0.633 | 0.486 |
| Vraies mentions + règles | 1.0 | 1.0 | 0.766 | 0.945 | 0.945 | 0.864 |
| Vraies mentions + règles EDS-NLP | 1.0 | 1.0 | 0.787 | 0.955 | 0.955 | 0.882 |
