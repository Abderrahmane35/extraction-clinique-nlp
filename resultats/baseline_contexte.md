# Baseline par règles : contexte des entités

Test : 312 entités, 24 documents. **F1 macro = 0.684**

```
              precision    recall  f1-score   support

     affirme      0.980     0.930     0.954       270
         nie      0.833     0.972     0.897        36
hypothetique      0.143     0.333     0.200         6

    accuracy                          0.923       312
   macro avg      0.652     0.745     0.684       312
weighted avg      0.947     0.923     0.933       312

                   pred_affirme  pred_nie  pred_hypothetique
vrai_affirme                251         7                 12
vrai_nie                      1        35                  0
vrai_hypothetique             4         0                  2
```

## Exemples d'erreurs

- vrai **nie**, prédit affirme : *colonisation bactérienne* dans « Le diagnostic de ces infections était porté sur un ensemble de signes clinico-biologiques: fièvre septicémique, présence de pus à l'examen local, une hyperleucocytose à polynucléaires neutrophiles et une C-réactive proté »
- vrai **affirme**, prédit hypothetique : *panhypopituitarisme* dans « L'hypophysiogramme réalisé par la suite était en faveur d'un panhypopituitarisme. »
- vrai **hypothetique**, prédit affirme : *récidive* dans « Au niveau cervical le TEP scanner montre un foyer hyper métabolique de la loge thyroïdienne postérieur gauche (SUV max 3,59) compatible avec une récidive ou une maladie néoplasique résiduelle. »
- vrai **hypothetique**, prédit affirme : *maladie* dans « Au niveau cervical le TEP scanner montre un foyer hyper métabolique de la loge thyroïdienne postérieur gauche (SUV max 3,59) compatible avec une récidive ou une maladie néoplasique résiduelle. »
- vrai **affirme**, prédit hypothetique : *pneumothorax* dans « La radiographie du thorax a montré une hyper clarté sans trame vasculaire de l'hémithorax droit en faveur d'un pneumothorax de grande abondance. »
- vrai **affirme**, prédit hypothetique : *HistiocytoseLangerhansienne* dans « L'aspect scannographique était en faveur d'une HistiocytoseLangerhansienne. »
- vrai **affirme**, prédit nie : *gaz* dans « Nous rapportons le cas d'une patiente de 7 ans qui a consulté pour une douleur abdominale aigue paroxystique siégeant au niveau de l'épigastre associée à des vomissements sans arrêt des matières et des gaz. »
- vrai **affirme**, prédit nie : *douleur* dans « L'examen physique a mis en évidence une volumineuse tuméfaction dorsolombaire gauche ovalaire mesurant 24cm de grand axe et 12cm de petit axe, de consistance molle, indolore, fluctuante, luisante non fistulisée, une doul »
- vrai **affirme**, prédit nie : *hyperprolactinémie* dans « Les tests hormonaux et biochimiques n'ont montré aucune autre pathologie qui pourrait induire l'hyperprolactinémie comme l'hypothyroïdie primaire, macroprolactinémie, insuffisance hépatique ou rénale. »
- vrai **affirme**, prédit hypothetique : *macroprolactinémie* dans « Les tests hormonaux et biochimiques n'ont montré aucune autre pathologie qui pourrait induire l'hyperprolactinémie comme l'hypothyroïdie primaire, macroprolactinémie, insuffisance hépatique ou rénale. »
- vrai **affirme**, prédit hypothetique : *insuffisance hépatique ou rénale* dans « Les tests hormonaux et biochimiques n'ont montré aucune autre pathologie qui pourrait induire l'hyperprolactinémie comme l'hypothyroïdie primaire, macroprolactinémie, insuffisance hépatique ou rénale. »
- vrai **affirme**, prédit hypothetique : *insuffisance hépatique* dans « Les tests hormonaux et biochimiques n'ont montré aucune autre pathologie qui pourrait induire l'hyperprolactinémie comme l'hypothyroïdie primaire, macroprolactinémie, insuffisance hépatique ou rénale. »
- vrai **affirme**, prédit nie : *lombalgies* dans « Un homme de 42 ans sans antécédent particulier avait consulté pour des lombalgies évoluant depuis 1 an, secondairement associées à une douleur radiculaire de type S1 gauche et de paresthésies dans le même territoire. »
- vrai **hypothetique**, prédit affirme : *accouchement prématurée* dans « La patiente a été admise au service des expectantes de la maternité Soussi de Rabat pour menace d'accouchement prématurée, avec des chiffres tensionnels élevés. »
- vrai **affirme**, prédit nie : *sciatalgies* dans « Il s'agit d'un patient de 33 ans, sans antécédents, présentant des sciatalgies rebelles au traitement, évoluant depuis 6 mois. »
- vrai **affirme**, prédit hypothetique : *syndrome CHAOS* dans « Une IRM a été demandée à 21 e semaine aménorrhée, qui était en faveur d'un syndrome CHAOS associé à d'autres malformations (possible syndrome de Fraser) à savoir la présence d'une atrésie laryngée, d'une ascites et d'un  »
- vrai **affirme**, prédit nie : *Coombs indirect* dans « Après avoir écarté les causes les plus fréquentes: isoimmunisation (Coombs indirect négatif), infections (sérologies négatives) sans pouvoir avoir un caryotype dû au rejet de la patiente, les résultats des ultrasons nous »
- vrai **hypothetique**, prédit affirme : *hydroscope fœtal* dans « Après avoir écarté les causes les plus fréquentes: isoimmunisation (Coombs indirect négatif), infections (sérologies négatives) sans pouvoir avoir un caryotype dû au rejet de la patiente, les résultats des ultrasons nous »
- vrai **affirme**, prédit hypothetique : *cellulite* dans « Nous rapportons le cas d'un enfant de 12 ans ayant été victime d'une morsure par un ami au niveau du cuir chevelu de la région fronto-temporale de la tête, évoluant par l'apparition d'une tuméfaction évoquant une celluli »
- vrai **affirme**, prédit hypothetique : *thrombophlébite cérébrale* dans « Nous rapportons le cas d'un enfant de 12 ans ayant été victime d'une morsure par un ami au niveau du cuir chevelu de la région fronto-temporale de la tête, évoluant par l'apparition d'une tuméfaction évoquant une celluli »
- vrai **affirme**, prédit nie : *lésion pariétale* dans « L'IRM cérébrale objectivait en séquence T1 non injectée une lésion pariétale droite sus tentoriel plurilobées iso intense mal limitée, en séquence T2 elle est hétérogène avec un liseré hyper intense et un fond hypo inten »
- vrai **affirme**, prédit hypothetique : *tumeur gliale* dans « L'analyse de la spectroscopie était en faveur d'une tumeur gliale. »
- vrai **affirme**, prédit hypothetique : *tuberculome cérébral* dans « L'analyse anatomopathologique était en faveur d'un tuberculome cérébral. »
- vrai **affirme**, prédit hypothetique : *métastase* dans « L'évolution et le contexte étaient en faveur d'une métastase. »
