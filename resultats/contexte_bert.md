# Classification du contexte : règles vs modèles BERT biomédicaux

Paramètres : 5 epochs, lr 3e-05, batch 16, max_len 160, graine 42.

## A. Découpage fixe (même test que la baseline)

| methode | f1_macro | f1_affirme | f1_nie | f1_hypothetique | exactitude |
|---|---|---|---|---|---|
| regles | 0.684 | 0.954 | 0.897 | 0.2 | 0.923 |
| camembert-bio | 0.834 | 0.981 | 0.933 | 0.588 | 0.965 |
| drbert | 0.733 | 0.97 | 0.895 | 0.333 | 0.949 |

## B. Validation croisée par document (5 plis, 1012 entités)

| methode | f1_macro | f1_affirme | f1_nie | f1_hypothetique | exactitude | ecart_type_f1_macro |
|---|---|---|---|---|---|---|
| regles | 0.755 | 0.96 | 0.881 | 0.423 | 0.932 | 0.094 |
| camembert-bio | 0.889 | 0.985 | 0.951 | 0.73 | 0.973 | 0.092 |
| drbert | 0.787 | 0.978 | 0.933 | 0.449 | 0.96 | 0.088 |
