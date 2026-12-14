"""Passerelle entre les actions PAD et le CLI de démonstration, sans réseau."""
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
EXEC = ROOT / 'execution'
DAY = '2026-11-29'
EXPECTED = {'Aurore', 'Canopée', 'Delta', 'Quartz'}
APPROVAL = EXEC / 'accord-pad.txt'
PREVIEW = EXEC / 'apercu.json'
REVIEW = EXEC / 'revue-pad.json'


def verify_inputs(corrected):
    required = ['manifest.csv', 'mapping_campaigns.csv', 'targets.csv', 'fx_daily.csv']
    required.extend(f'{name}.csv' for name in sorted(EXPECTED))
    if corrected:
        required += ['corrections/mapping.csv', 'corrections/fx.csv']
    for name in required:
        path = DATA / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f'Fichier absent ou vide : {name}')
    with (DATA / 'manifest.csv').open(encoding='utf-8-sig', newline='') as stream:
        lines = [row for row in csv.DictReader(stream) if row['lot'] == DAY]
    if (len(lines) != 4 or {r['source'] for r in lines} != EXPECTED
            or any(int(r['attendues']) != 5 for r in lines)):
        raise ValueError('Le témoin exige les quatre plateformes et cinq lignes attendues par plateforme.')


def digest(item):
    content = {k: v for k, v in item.items() if k != 'empreinte'}
    raw = json.dumps(content, ensure_ascii=False, sort_keys=True, indent=2) + '\n'
    return sha256(raw.encode('utf-8')).hexdigest()


def read_report(path, corrected):
    item = json.loads(path.read_text(encoding='utf-8'))
    if item['empreinte'] != digest(item):
        raise ValueError('Rapport modifié depuis son calcul.')
    if item['lot'] != DAY or item['version'] != ('v2' if corrected else 'v1'):
        raise ValueError('Lot ou version inattendus.')
    if item['ok'] is True:
        checks = item['controles']
        if (len(checks) != 4 or {r['source'] for r in checks} != EXPECTED
                or len(item['admis']) != 20 or item['rejets']
                or not all(c['recues'] == c['attendues'] == c['conformes'] == 5 for c in checks)):
            raise ValueError('Le lot déclaré complet est incohérent.')
    return item


def cli(corrected, approval=None):
    """Le texte saisi dans PAD ne devient jamais une commande shell."""
    verify_inputs(corrected)
    command = [sys.executable, '-X', 'utf8', 'run.py', '--lot', DAY]
    if corrected:
        command.append('--corriger')
    if approval:
        command.extend(['--approuver', approval])
    result = subprocess.run(command, cwd=ROOT, timeout=60, capture_output=True,
                            text=True, encoding='utf-8', shell=False)
    if result.returncode:
        last = result.stderr.strip().splitlines()
        raise ValueError(last[-1] if last else 'Le traitement a échoué.')
    item = read_report(PREVIEW, corrected)
    if not result.stdout.strip().endswith(item['empreinte']):
        raise ValueError('Le résultat du CLI diffère du fichier de prévisualisation.')
    return item


def show(item):
    rows = item['campagnes']
    total = sum(Decimal(str(r['eur'])) for r in rows)
    budget = sum(Decimal(str(r['budget'])) for r in rows)
    clicks = sum(int(r['clics']) for r in rows)
    lines = [
        f"{DAY}  /  {item['version']}  /  Simulation locale",
        f"{len(item['admis'])} lignes retenues sur 20, {len(item['rejets'])} rejetées.",
        f"Dépenses {total:.2f} EUR sur {budget:.2f} EUR prévus, {clicks} clics.",
        'Rapprochement par devise, admis sur brut',
    ]
    lines.extend(f"{r['devise']}   {r['accepte']:.2f} / {r['brut']:.2f}"
                 for r in item['rapprochement'])
    lines.extend(f"{r['source']}   {r['motif']}" for r in item['rejets'][:5])
    lines.extend(f"{r['source']}   {r['conformes']} sur {r['attendues']} lignes"
                 for r in item['controles'] if r['etat'] != 'Complet')
    lines.extend(['', 'Empreinte SHA-256 du rapport', item['empreinte']])
    return dict(resume='\n'.join(lines), empreinte=item['empreinte'], ok=item['ok'])


def propose(corrected):
    APPROVAL.unlink(missing_ok=True)
    REVIEW.unlink(missing_ok=True)
    item = cli(corrected)
    review = show(item)
    REVIEW.write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding='utf-8')
    return 'PRET' if item['ok'] else 'BLOQUE'


def approve():
    if not APPROVAL.is_file():
        raise ValueError('Accord manuel absent.')
    token = APPROVAL.read_text(encoding='utf-8-sig').strip()
    APPROVAL.unlink()
    if not re.fullmatch('[a-f0-9]{64}', token):
        raise ValueError('Empreinte de décision invalide.')
    preview = json.loads(PREVIEW.read_text(encoding='utf-8'))
    corrected = preview['version'] == 'v2'
    item = read_report(PREVIEW, corrected)
    if not item['ok'] or token != item['empreinte']:
        raise ValueError('Lot incomplet ou décision périmée.')
    if show(item) != json.loads(REVIEW.read_text(encoding='utf-8')):
        raise ValueError('Le résumé a changé après la prévisualisation.')
    # Le CLI reconstruit le lot et vérifie le jeton avant le remplacement atomique.
    current = cli(corrected, token)
    saved = read_report(EXEC / 'valides' / (DAY + '.json'), corrected)
    if saved != current or current['empreinte'] != token:
        raise ValueError('Le fichier enregistré ne correspond pas à la décision.')
    return 'VALIDE'


def main():
    parser = argparse.ArgumentParser(description='Pilotage du témoin local du 29 novembre')
    parser.add_argument('action', choices=['initial', 'corriger', 'approuver', 'refuser'])
    args = parser.parse_args()
    EXEC.mkdir(exist_ok=True)
    try:
        if args.action == 'approuver':
            status = approve()
        elif args.action == 'refuser':
            APPROVAL.unlink(missing_ok=True)
            REVIEW.unlink(missing_ok=True)
            status = 'REFUSE'
        else:
            status = propose(args.action == 'corriger')
        code = 0
    except (OSError, ValueError, KeyError, TypeError, csv.Error, subprocess.TimeoutExpired) as exc:
        status = f'ARRET : {exc}'
        code = 1
    entry = dict(heure=datetime.now(timezone.utc).isoformat(), lot=DAY,
                 action=args.action, resultat=status)
    with (EXEC / 'journal-pad.jsonl').open('a', encoding='utf-8') as file:
        file.write(json.dumps(entry, ensure_ascii=False) + '\n')
    print(status.encode('ascii', 'replace').decode('ascii'))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
