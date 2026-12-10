# Exploration du corpus E3C (français)

**1007 cas cliniques uniques** (doublons retirés), 287 mots en médiane (min 17, max 1911).

## Fréquence des variables candidates

| Variable | Documents | % |
|---|---:|---:|
| âge | 965 | 95.8 |
| sexe | 908 | 90.2 |
| antécédents | 577 | 57.3 |
| fièvre / température | 199 | 19.8 |
| état général / OMS | 266 | 26.4 |
| tabac | 68 | 6.8 |
| tension artérielle | 82 | 8.1 |
| HTA | 67 | 6.7 |
| diabète | 70 | 7.0 |
| poids | 58 | 5.8 |
| IMC | 30 | 3.0 |
| alcool | 27 | 2.7 |
| score de Glasgow | 28 | 2.8 |

## Entités cliniques annotées (l1)

81 documents, 1327 entités, 573 codes UMLS différents.

Entités les plus fréquentes : masse (26), tumeur (18), lésions (15), lésion (13), tuméfaction (13), douleur (12), fébrile (10), fièvre (10), dyspnée (8), hyperleucocytose (7), saignement (7), récidive (7), œdème (7), céphalées (7), lésions cutanées (6)

## Entités cliniques annotées (l2)

168 documents, 2033 entités, 660 codes UMLS différents.

Entités les plus fréquentes : masse (123), tumeur (46), lésions (42), lésion (40), tuméfaction (34), kystique (31), récidive (29), douleurs (28), fièvre (27), inflammatoire (26), douleur (25), tumorale (24), syndrome inflammatoire (21), nodule (21), hyperleucocytose (20)

## Contexte des entités (layer1)

| Contexte | Entités | % |
|---|---:|---:|
| affirme | 849 | 83.9 |
| nie | 112 | 11.1 |
| hypothetique | 32 | 3.2 |
| generique | 19 | 1.9 |

Exemples d'entités niées :

- **thrombophlébites superficielles** : « L'examen clinique au moment de ces hospitalisations ne trouvait pas de signes de thrombophlébites superficielles au niveau des jambes et les pouls tibiaux postérieurs et pédieux étaient présents. »
- **insuffisance veineuse** : « Le doppler veineux des membres inférieurs n'a pas montré de signes d'insuffisance veineuse ni de thrombose profonde concomitante. »
- **thrombose profonde** : « Le doppler veineux des membres inférieurs n'a pas montré de signes d'insuffisance veineuse ni de thrombose profonde concomitante. »
- **artériopathie** : « Le doppler artériel n'a pas montré non plus de signes d'artériopathie sous-jacente. »
- **colonisation bactérienne** : « Le diagnostic de ces infections était porté sur un ensemble de signes clinico-biologiques: fièvre septicémique, présence de pus à l'examen local, une hyperleucocytose à polynucléaires neutrophiles et  »

Exemples d'entités hypothétiques :

- **SHR** : « Le SHR fut évoqué et le diagnostic fut confirmé par l'électromyogramme qui a mis en évidence une activité musculaire continue faite de décharges de potentiels d'unité motrice au repos prédominant au n »
- **néoplasie** : « Dans le cadre du bilan étiologique, une éventuelle néoplasie a été recherchée mais il n'avait pas de signes cliniques évocateurs et les marqueurs tumoraux étaient négatifs. »
- **maladie auto-immune** : « Une maladie auto-immune associée était suspectée notamment le diabète de type 1 mais la glycémie à jeun était normale. »
- **diabète de type 1** : « Une maladie auto-immune associée était suspectée notamment le diabète de type 1 mais la glycémie à jeun était normale. »
- **rupture utérine** : « L'examen clinique suspectait une rupture utérine. »
