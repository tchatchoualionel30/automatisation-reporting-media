# Contrôles de la démonstration

Vérification locale du jeu de démonstration sous Python 3.13. La commande `python run.py` reproduit le calcul et les contrôles. La commande python pad/test_flux.py complète la vérification avec six contrôles de structure et du pilote local. Le concepteur Power Automate n’est pas utilisé par ces tests.

```text
$ python run.py
test_dates_absence_et_doublons (test_lot.Lot.test_dates_absence_et_doublons) ... ok
test_montants (test_lot.Lot.test_montants) ... ok
test_reprise (test_lot.Lot.test_reprise) ... ok
test_taux_inconnu_et_zero_clic (test_lot.Lot.test_taux_inconnu_et_zero_clic) ... ok
test_temoin (test_lot.Lot.test_temoin) ... ok
test_verrou_et_rejeu (test_lot.Lot.test_verrou_et_rejeu) ... ok
Ran 6 tests in 1.872s
OK
$ python pad/test_flux.py
test_alteration_ou_empreinte_obsolete (__main__.Integration.test_alteration_ou_empreinte_obsolete) ... ok
test_lot_incomplet_et_refus (__main__.Integration.test_lot_incomplet_et_refus) ... ok
test_rejeu_explicitement_approuve (__main__.Integration.test_rejeu_explicitement_approuve) ... ok
test_source_modifiee_apres_lecture (__main__.Integration.test_source_modifiee_apres_lecture) ... ok
test_sources_et_manifeste (__main__.Integration.test_sources_et_manifeste) ... ok
test_structure_du_bloc_et_garde_de_decision (__main__.Integration.test_structure_du_bloc_et_garde_de_decision) ... ok
Ran 6 tests in 33.682s
OK
```

[Retour à la présentation](../README.md)
