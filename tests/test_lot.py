import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from shutil import copytree
from decimal import Decimal
from media import preview, finish, encode
from run import WITNESS, DAYS
from support import read,save


class Lot(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest=Path(self.temp.name)
        self.a=preview('data',WITNESS)
        self.b=preview('data',WITNESS,True)

    def test_temoin(self):
        self.assertEqual((len(self.a['admis']),len(self.a['rejets'])),(18,2))
        self.assertEqual({r['motif'] for r in self.a['rejets']},{'Campagne non mappée','Taux de change absent'})
        self.assertFalse(self.a['ok'])
        self.assertTrue(self.b['ok'])
        self.assertEqual(len(self.b['admis']),20)

    def test_verrou_et_rejeu(self):
        self.assertEqual(finish(self.b,self.dest),'À approuver')
        with self.assertRaises(ValueError):
            finish(self.a,self.dest,self.a['empreinte'])
        with self.assertRaises(ValueError):
            finish(self.b,self.dest,self.a['empreinte'])
        self.assertFalse((self.dest/'valides').exists())
        self.assertEqual(finish(self.b,self.dest,self.b['empreinte']),'Validé localement')
        self.assertEqual(finish(self.b,self.dest,self.b['empreinte']),'Déjà validé')
        reports=list((self.dest/'valides').glob('*.json'))
        self.assertEqual(len(reports),1)
        self.assertEqual(reports[0].read_bytes(),encode(preview('data',WITNESS,True)))
        self.assertEqual(len((self.dest/'journal.jsonl').read_text('utf-8').splitlines()),5)

    def test_reprise(self):
        with self.assertRaises(OSError):
            finish(self.b,self.dest,self.b['empreinte'],fail=True)
        self.assertEqual(list((self.dest/'valides').iterdir()),[])
        finish(self.b,self.dest,self.b['empreinte'])
        self.assertTrue((self.dest/'valides'/(WITNESS+'.json')).is_file())

    def test_montants(self):
        for result in (self.a,self.b):
            for r in result['rapprochement']:
                self.assertEqual(Decimal(str(r['brut'])),Decimal(str(r['accepte']))+Decimal(str(r['quarantaine'])))
            self.assertAlmostEqual(sum(r['eur'] for r in result['admis']),sum(r['eur'] for r in result['campagnes']))
        self.assertEqual(len(self.b['campagnes']),10)
        self.assertEqual(sum(r['budget'] for r in self.b['campagnes']),
                         sum(float(r['budget_eur']) for r in read('data/targets.csv') if r['date']==WITNESS))

    def test_dates_absence_et_doublons(self):
        self.assertEqual(preview('data',DAYS[4])['rejets'][0]['motif'],'Date invalide')
        self.assertEqual(preview('data',DAYS[12])['controles'][3]['etat'],'Vide')
        dup=preview('data',DAYS[18])
        self.assertEqual(len(dup['admis']),20)
        self.assertEqual(dup['rejets'][0]['motif'],'Identifiant répété')
        self.assertFalse(dup['ok'])
        folder=self.dest/'source'
        copytree('data',folder)
        (folder/'Quartz.csv').unlink()
        self.assertFalse(preview(folder,WITNESS,True)['ok'])

    def test_taux_inconnu_et_zero_clic(self):
        folder=self.dest/'source'
        copytree('data',folder)
        for f in folder.glob('*.csv'):
            rows=read(f)
            if 'clics' in rows[0]:
                save(f,[dict(x,clics=0) for x in rows])
        self.assertTrue(all(x['cpc'] is None for x in preview(folder,WITNESS,True)['campagnes']))
        save(folder/'corrections/fx.csv',[dict(date=WITNESS,devise='CHF',taux='0')])
        self.assertFalse(preview(folder,WITNESS,True)['ok'])
