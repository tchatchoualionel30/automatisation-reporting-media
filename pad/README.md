# Contrôler le lot avec Power Automate Desktop

Le [bloc d’actions Main](Main.robin.txt) pilote une simulation locale du **29 novembre 2026**. Le [pilote Python](pilote.py) lance le même programme que le parcours en ligne de commande. Les actions ne font aucun appel réseau et n’utilisent ni messagerie ni identifiants.

**Statut de validation.** Six tests sur copies isolées ont vérifié la structure du bloc et le comportement du pilote. Le collage, les boîtes de dialogue et l’exécution native dans Power Automate Desktop restent à confirmer. Le fichier texte décrit les actions à coller dans le concepteur. Il ne constitue pas un package de solution Power Platform.

## Importer les actions

1. Extraire le dépôt dans un dossier local. Depuis ce dossier, vérifier que `python --version` affiche Python 3.10 ou plus récent. La bibliothèque standard suffit. Le jeu simulé est fourni dans `data`. Pour le régénérer, lancer `python run.py` avant la démonstration.
2. Dans Power Automate Desktop, créer un flux de bureau vide en mode classique, sans Power Fx. Ouvrir le sous-flux **Main** dans la vue en liste.
3. Ouvrir [Main.robin.txt](Main.robin.txt) dans un éditeur de texte UTF-8. Sélectionner la totalité du texte, copier, cliquer dans le canevas vide de Main puis coller avec Ctrl+V. Vérifier les actions et les branches avant de sauvegarder.
4. Si le concepteur signale une incompatibilité, vérifier les paramètres de l’action concernée. Microsoft indique que [le schéma des actions peut varier selon la version](https://learn.microsoft.com/en-us/power-automate/desktop-flows/designer-workspace). Pour chaque [commande DOS](https://learn.microsoft.com/en-us/power-automate/desktop-flows/actions-reference/scripting), utiliser le dossier de travail `%Racine%` et associer les sorties standard, erreur et code de retour à `Etat`, `Erreur` et `CodeRetour`. La commande est de la forme `python -X utf8 pad\pilote.py initial`. Les autres verbes sont `corriger`, `refuser` et `approuver`. Le chemin du dépôt est fourni en tant que dossier de travail.
5. Pour les deux [boîtes de confirmation](https://learn.microsoft.com/en-us/power-automate/desktop-flows/actions-reference/display), vérifier que le second bouton, Non, est celui par défaut. Seule la valeur interne `Yes` autorise la poursuite. Les libellés de sortie de l’action sont en anglais quelle que soit la langue du poste.

## Jouer la démonstration

Choisir le dossier qui contient **run.py**, **data** et **pad**. Un seul opérateur doit intervenir dans ce dossier pendant le parcours. Le flux vérifie la présence des huit CSV de premier niveau et lit le manifeste. Le pilote vérifie ensuite les noms des quatre plateformes et les cinq lignes attendues pour chacune.

| Étape | Observation attendue |
|---|---|
| Premier passage | 18 lignes admissibles et 2 rejets. Le libellé et le cours CHF manquent. |
| Refus de la correction | Le parcours se termine sans nouvel enregistrement validé. |
| Correction acceptée | 20 lignes admissibles. Les dépenses simulées atteignent 1 643,55 €. |
| Décision | Relire les montants par devise, les clics et l’empreinte. Le détail reste consultable dans `execution/apercu.json`. |
| Approbation explicite | Le pilote consomme le fichier de décision, recalcule le lot puis relit `execution/valides/2026-11-29.json`. Un rejeu identique garde un seul rapport. |
| Changement du lot | Une empreinte incohérente ou un changement du rapport depuis la relecture bloque l’écriture. Reprendre au début. |

Chaque appel au pilote complète `execution/journal-pad.jsonl`. Le traitement métier conserve son journal `execution/journal.jsonl`. Une annulation ou un défaut détecté avant le premier appel Python n’ajoute rien au journal du pilote. Un refus ne supprime pas un rapport validé antérieurement. Le fichier de décision relie le choix au contenu examiné sans authentifier une personne.

## Vérification hors concepteur

Lancer `python pad/test_flux.py` depuis la racine. Les [tests](test_flux.py) créent des copies temporaires, exécutent le pilote et le CLI, puis contrôlent le rapport enregistré et le journal.

Les six vérifications couvrent la structure et l’ordre des actions, le refus sur lot incomplet, la validation suivie d’un rejeu, la source absente ou le manifeste faux, une modification de la source après lecture et l’altération de l’empreinte, du résumé ou de l’aperçu. Le contrôle structurel ne remplace pas l’import natif.

La [procédure en ligne de commande](../docs/exploitation.md) reste disponible indépendamment du flux.
