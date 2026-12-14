"""Démonstration et mode d'exploitation sans envoi réseau."""
import argparse
from datetime import date,timedelta
from pathlib import Path
from random import Random

from support import setup, tests, report, save
from media import preview, finish, PLATFORMS

START=date(2026,10,19)
DAYS=[(START+timedelta(days=i)).isoformat() for i in range(42)]
WITNESS=DAYS[-1]


def generate():
    rng=Random(42)
    folder=Path('data')
    (folder/'corrections').mkdir(exist_ok=True)
    mapping,fx,targets,manifest=[],[],[],[]
    for code in range(10):
        for src in PLATFORMS:
            mapping.append(dict(source=src,campagne=f'{src}-{code:02}',id=f'M{code:02}'))
    for i,day in enumerate(DAYS):
        for currency,rate in [('EUR','1.000'),('USD',str(round(.89+rng.random()*.04,4))),
                              ('GBP',str(round(1.13+rng.random()*.04,4)))]:
            fx.append(dict(date=day,devise=currency,taux=rate))
        for code in range(10):
            targets.append(dict(date=day,id=f'M{code:02}',budget_eur=rng.randint(80,240)))
    for s,src in enumerate(PLATFORMS):
        rows=[]
        for i,day in enumerate(DAYS):
            manifest.append(dict(lot=day,source=src,attendues=5))
            if i==12 and s==3:  # partition sans données
                continue
            for j in range(5):
                code=(s*5+j)%10
                label=src+f'-{code:02}'
                currency=['EUR','USD','GBP','EUR'][s]
                stamp=date.fromisoformat(day).strftime('%d/%m/%Y') if s%2==0 else day
                if i==4 and not s and not j:
                    stamp='31/11/2026'
                if day==WITNESS and not j:
                    if s==0:
                        label='Nouveau libellé'
                    if s==1:
                        currency='CHF'
                cost=f'{rng.randint(3000,15000)/100:.2f}'
                rows.append(dict(lot=day,ligne=f'R{i:02}-{j}',date=stamp,campagne=label,
                                 impressions=rng.randint(1000,9000),clics=rng.randint(0,200),
                                 cout=cost.replace('.',',') if s%2==0 else cost,devise=currency))
            if i==18 and s==1:
                rows.append(dict(rows[-1]))
        save(folder/(src+'.csv'),rows)
    for f,items in [('manifest',manifest),('mapping_campaigns',mapping),('fx_daily',fx),('targets',targets),
                    ('corrections/mapping',[dict(source=PLATFORMS[0],campagne='Nouveau libellé',id='M00')]),
                    ('corrections/fx',[dict(date=WITNESS,devise='CHF',taux='1.06')])]:
        save(folder/(f+'.csv'),items)


def simulation():
    generate()
    history=[]
    for day in DAYS:
        result=preview('data',day)
        history.append(dict(lot=day,admis=len(result['admis']),rejets=len(result['rejets']),
                            complet=int(result['ok']),incident=' / '.join(c['source']+' '+c['etat']
                              for c in result['controles'] if c['etat']!='Complet')))
    save('exports/historique.csv',history)
    corrected=preview('data',WITNESS,True)
    save('exports/quarantaine.csv',result['rejets'])
    for item in (result,corrected):
        for name in ('campagnes','rapprochement','controles','admis'):
            save('exports/'+name+'_'+item['version']+'.csv',item[name])
        print(f"{item['version']} : {finish(item,'execution')} | {item['empreinte']}")
    report(dict(before=result,after=corrected,history=history),
           'Validation du reporting média','Opérations média  /  Lot du 29 novembre 2026',
           ('#302637','#963355','#f9deea'),['Console du lot','Rapport média','Processus','Historique'])
    tests()


if __name__=='__main__':
    setup()
    p=argparse.ArgumentParser(description='Prévisualisation et validation locale')
    p.add_argument('--lot',type=date.fromisoformat,help='Jour ISO des exports déjà générés')
    p.add_argument('--corriger',action='store_true')
    p.add_argument('--approuver',help='Empreinte complète du rapport examiné')
    args=p.parse_args()
    if args.lot:
        result=preview('data',args.lot.isoformat(),args.corriger)
        print(finish(result,'execution',args.approuver),result['empreinte'])
    elif args.approuver or args.corriger:
        p.error('Indiquer --lot pour corriger ou approuver.')
    else:
        simulation()
