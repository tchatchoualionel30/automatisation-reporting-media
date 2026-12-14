"""Contrôle structurel du bloc Robin et essais réels du pilote sur copies isolées."""
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
ACTIONS = (SOURCE / 'pad' / 'Main.robin.txt').read_text(encoding='utf-8-sig').splitlines()


class Integration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'Dépôt avec espaces'
        self.root.mkdir()
        (self.root / 'pad').mkdir()
        for filename in ['run.py', 'media.py', 'support.py', 'pad/pilote.py']:
            shutil.copyfile(SOURCE / filename, self.root / filename)
        shutil.copytree(SOURCE / 'data', self.root / 'data')
        self.out = self.root / 'execution'
        self.saved = self.out / 'valides' / '2026-11-29.json'
        self.token = self.out / 'accord-pad.txt'

    def invoke(self, action, success=True):
        cmd = [sys.executable, '-X', 'utf8', 'pad/pilote.py', action]
        result = subprocess.run(cmd, cwd=self.root, capture_output=True, timeout=90,
                                text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        return result.stdout.strip()

    def control(self):
        report = json.loads((self.out / 'apercu.json').read_text('utf-8'))
        review = json.loads((self.out / 'revue-pad.json').read_text('utf-8'))
        self.assertEqual(report['empreinte'], review['empreinte'])
        self.assertIn(report['empreinte'], review['resume'])
        return report

    def sign(self):
        self.assertEqual(self.invoke('corriger'), 'PRET')
        self.token.write_text(self.control()['empreinte'], encoding='utf-8-sig')

    def test_structure_du_bloc_et_garde_de_decision(self):
        depth = 0
        commands = []
        for raw in ACTIONS:
            line = raw.strip()
            if line in ('END', 'ELSE'):
                depth -= 1
            self.assertGreaterEqual(depth, 0)
            self.assertEqual(raw, '    '*depth + line)
            if line.startswith('IF ') or line == 'ELSE':
                self.assertTrue(line == 'ELSE' or line.endswith(' THEN'))
                depth += 1
            if line.startswith('Scripting.'):
                match = re.fullmatch(
                    r"Scripting.RunDOSCommand.RunDOSCommand DOSCommandOrApplication: \$'''python -X utf8 pad\\\\pilote.py (\w+)''' WorkingDirectory: Racine StandardOutput=> Etat StandardError=> Erreur ExitCode=> CodeRetour",
                    line)
                self.assertIsNotNone(match)
                commands.append(match.group(1))
            self.assertEqual(line.count("'''") % 2, 0)
        self.assertEqual(depth, 0)
        self.assertEqual(commands, ['initial', 'refuser', 'corriger', 'refuser', 'approuver'])
        joined = '\n'.join(ACTIONS)
        anchors = ['Folder.GetFiles', 'IF IsEmpty(ContenuManifeste)', 'pilote.py initial',
                   'pilote.py corriger', 'File: FichierApercu', 'IF Empreinte <> EmpreinteRevue',
                   'IF Complet <> True', "IF Decision <> $'''Yes'''", 'File.WriteText',
                   'pilote.py approuver', 'Validation locale vérifiée']
        positions = [joined.index(anchor) for anchor in anchors]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(joined.count('Display.DefaultButton.Button2'), 2)
        self.assertEqual(joined.count('File.WriteText'), 1)

    def test_lot_incomplet_et_refus(self):
        self.assertEqual(self.invoke('initial'), 'BLOQUE')
        r = self.control()
        self.assertEqual((len(r['admis']), len(r['rejets'])), (18, 2))
        self.token.write_text(r['empreinte'], encoding='utf-8')
        self.invoke('approuver', False)
        self.assertEqual(self.invoke('refuser'), 'REFUSE')
        self.assertFalse(self.saved.exists())
        self.sign()
        self.invoke('refuser')
        self.assertFalse(self.token.exists())
        self.invoke('approuver', False)
        self.assertFalse(self.saved.exists())

    def test_rejeu_explicitement_approuve(self):
        self.invoke('initial')
        self.sign()
        r = self.control()
        self.assertEqual(len(r['admis']), 20)
        self.assertAlmostEqual(sum(x['eur'] for x in r['campagnes']), 1643.55)
        self.assertEqual(self.invoke('approuver'), 'VALIDE')
        self.assertFalse(self.token.exists())
        self.assertEqual(json.loads(self.saved.read_text('utf-8')), r)
        self.invoke('approuver', False)
        self.sign()
        self.assertEqual(self.invoke('approuver'), 'VALIDE')
        self.assertEqual(len(list(self.saved.parent.glob('*.json'))), 1)
        self.assertEqual(json.loads(self.saved.read_text('utf-8')), r)
        journal = (self.out / 'journal-pad.jsonl').read_text('utf-8').splitlines()
        self.assertEqual(json.loads(journal[-1])['resultat'], 'VALIDE')

    def test_sources_et_manifeste(self):
        manifest = self.root / 'data' / 'manifest.csv'
        original = manifest.read_bytes()
        manifest.write_bytes(original.replace(b'2026-11-29,Delta,5', b'2026-11-29,Delta,6'))
        self.invoke('initial', False)
        manifest.write_bytes(original)
        (self.root / 'data' / 'Quartz.csv').unlink()
        self.invoke('initial', False)
        self.assertFalse(self.saved.exists())

    def test_source_modifiee_apres_lecture(self):
        self.sign()
        path = self.root / 'data' / 'Aurore.csv'
        with path.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        rows[-1]['cout'] = '999,99'
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
        self.invoke('approuver', False)
        self.assertFalse(self.saved.exists())

    def test_alteration_ou_empreinte_obsolete(self):
        self.sign()
        self.token.write_text('a' * 64, encoding='utf-8')
        self.invoke('approuver', False)
        self.sign()
        review = self.out / 'revue-pad.json'
        review.write_text('{}', encoding='utf-8')
        self.invoke('approuver', False)
        self.sign()
        item = self.control()
        item['admis'][0]['eur'] = 1
        (self.out / 'apercu.json').write_text(json.dumps(item), encoding='utf-8')
        self.invoke('approuver', False)
        self.assertFalse(self.saved.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
