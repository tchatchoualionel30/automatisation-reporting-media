# Contrôle de quatre exports média

**Prototype ETL, pas RPA.** Cette démonstration personnelle couvre six semaines, dix campagnes et quatre plateformes fictives. Elle bloque une validation tant que le lot n'est pas rapproché. Les coûts, taux, anomalies et durées sont simulés. Le programme ne fait aucun envoi.

<!-- guide-start -->
[Guide de démonstration de deux pages](docs/guide.pdf) · [Vue détaillée en HD](docs/detail.png) · [Résultats des 6 tests](docs/verification.md)

[![Contrôle du reporting média](docs/synthese.png)](docs/synthese.png)
<!-- guide-end -->

## Démonstration en 90 secondes

Décompresser le dépôt puis ouvrir `index.html`. La **Console du lot** présente 18 lignes admissibles sur 20. Le nouveau libellé Aurore et le cours CHF manquant bloquent la validation. Le **Rapport média** affiche un aperçu sans autoriser son téléchargement.

Cliquer sur **Corriger et rejouer** puis examiner les 20 lignes et leur rapprochement par devise. Les dépenses simulées atteignent **1 643,55 €**. Cliquer sur **Simuler l’approbation** pour obtenir le CSV de la sélection. Le navigateur travaille sur deux états calculés par Python et garde la décision en mémoire jusqu'à la réinitialisation.

## Exécuter le traitement réel en local

Utiliser Python 3.10+ avec sa bibliothèque standard. Depuis le dépôt, `python run.py` reconstruit les données de démonstration, l'historique, les deux prévisualisations et la page, puis exécute [les tests](docs/tests.txt). Les tests utilisent des répertoires isolés. La validation reste manuelle. Pour les tests seuls, lancer `python -m unittest discover -s tests -v`.

Le [guide d'exploitation](docs/exploitation.md) explique comment contrôler, approuver et reprendre une exécution. Le [dictionnaire](docs/dictionnaire.md) décrit les entrées, les calculs et les anomalies. Aucune intégration Power Automate Desktop n'est revendiquée.
