# Données et traitements

Graine 42. Chaque journée du 19 octobre au 29 novembre 2026 forme un lot. Le jeu est intégralement synthétique. Chaque plateforme apporte un fichier CSV contenant ses partitions quotidiennes.

| Source dans data | Colonnes et grain |
|---|---|
| Aurore, Canopée, Delta et Quartz | lot identifie la partition attendue. ligne est unique par plateforme et par lot. date peut être ISO ou française. campagne est le libellé source. impressions et clics sont des entiers. cout est un montant positif ou nul en devise locale. |
| manifest.csv | Lignes attendues par jour et plateforme. |
| mapping_campaigns.csv | Libellé de plateforme associé à un identifiant de campagne. |
| fx_daily.csv | Euros pour une unité de devise à la date du lot. |
| targets.csv | Un budget en euros par jour et campagne, ajouté une fois après agrégation. |
| corrections | Deux tables appliquées en v2 sans modifier les référentiels v1. |

Le 23 octobre, une date impossible provoque un rejet. Le 31 octobre, la partition Quartz est vide. Le 6 novembre, Canopée présente une ligne en double. Le 29 novembre, deux lignes requièrent un correctif de référentiel. Le taux de lots complets avant correction vaut 38/42. Le nombre d'erreurs interceptées compte les lignes mises à l'écart, sans attribuer un montant à un fichier vide. Le taux d'exception rapporte ces lignes au volume reçu.

Le contrôle par devise vérifie que le brut égale les montants admissibles plus les montants isolés. La conversion utilise des décimaux et un arrondi au centime par ligne. CPC = dépenses converties / clics, indisponible sans clic. L'écart au budget est la dépense moins la cible. Une campagne absente de l'aperçu incomplet n'est jamais interprétée comme une dépense nulle.

Les CSV dans exports séparent contrôles, rapprochements en devises, lignes admissibles et agrégats par campagne pour chaque version. historique.csv conserve les 42 états initiaux. quarantaine.csv explique les rejets de la journée témoin. Aucune donnée issue d'une véritable plateforme.
