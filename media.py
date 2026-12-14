"""Validation d'un lot média et approbation explicite liée à son empreinte."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
import csv
import json
import os
import tempfile

from support import read

PLATFORMS=('Aurore','Canopée','Delta','Quartz')
MONEY=Decimal('0.01')


def euros(x):
    return x.quantize(MONEY,rounding=ROUND_HALF_UP)


def unique(rows, keys):
    result={}
    for r in rows:
        key=tuple(r[k] for k in keys)
        if key in result:
            raise ValueError(f'Clé de référence répétée : {key}')
        result[key]=r
    return result


def normalized(raw):
    for fmt in ('%d/%m/%Y','%Y-%m-%d'):
        try:
            return datetime.strptime(raw,fmt).date().isoformat()
        except ValueError:
            pass
    return None


def preview(folder, day, correction=False):
    """Le manifeste porte le jour attendu, distinct de la date métier contrôlée."""
    folder=Path(folder)
    version='v2' if correction else 'v1'
    mapping=unique(read(folder/'mapping_campaigns.csv'),['source','campagne'])
    fx=unique(read(folder/'fx_daily.csv'),['date','devise'])
    if correction:
        mapping.update(unique(read(folder/'corrections/mapping.csv'),['source','campagne']))
        fx.update(unique(read(folder/'corrections/fx.csv'),['date','devise']))
    targets=unique(read(folder/'targets.csv'),['date','id'])
    manifest=unique(read(folder/'manifest.csv'),['lot','source'])
    controls,accepted,rejected=[],[],[]
    seen=set()
    raw,valid,held=Counter(),Counter(),Counter()
    for src in PLATFORMS:
        path=folder/(src+'.csv')
        expected=int(manifest[day,src]['attendues'])
        rows=[r for r in read(path) if r['lot']==day] if path.is_file() else []
        check=dict(source=src,attendues=expected,recues=len(rows),conformes=0,
                   etat='Absent' if not path.is_file() else 'Vide' if not rows else 'À corriger')
        for r in rows:
            reason=None
            currency=r['devise'].strip().upper()
            key=src,r['ligne']
            code=mapping.get((src,r['campagne']),{}).get('id')
            rate=fx.get((day,currency),{}).get('taux')
            try:
                price=Decimal(r['cout'].replace(',','.'))
                if price<0 or not price.is_finite() or euros(price)!=price:
                    raise ValueError
            except (InvalidOperation,ValueError):
                raise ValueError('Montant non rapprochable, lot interrompu')
            raw[currency]+=price
            try:
                impressions,clicks=int(r['impressions']),int(r['clics'])
                if not 0<=clicks<=impressions:
                    reason='Volumes incohérents'
            except ValueError:
                reason='Volume invalide'
            if key in seen:
                reason='Identifiant répété'
            elif normalized(r['date'])!=day:
                reason='Date invalide'
            elif not code:
                reason='Campagne non mappée'
            elif not rate or Decimal(rate)<=0:
                reason='Taux de change absent'
            elif (day,code) not in targets:
                reason='Budget absent'
            seen.add(key)
            if reason:
                rejected.append(dict(source=src,**r,motif=reason))
                held[currency]+=price
                continue
            check['conformes']+=1
            valid[currency]+=price
            accepted.append(dict(source=src,ligne=r['ligne'],campagne=r['campagne'],id=code,
                                 date=day,impressions=impressions,clics=clicks,devise=currency,
                                 cout=float(price),taux=float(rate),eur=float(euros(price*Decimal(rate)))))
        if expected>0 and expected==len(rows)==check['conformes']:
            check['etat']='Complet'
        controls.append(check)
    reconciliation=[]
    for currency,total in sorted(raw.items()):
        if valid[currency]+held[currency]!=total:
            raise AssertionError('Écart de devise')
        reconciliation.append(dict(devise=currency,brut=float(total),accepte=float(valid[currency]),
                                   quarantaine=float(held[currency])))
    by_id=defaultdict(list)
    for row in accepted:
        by_id[row['id']].append(row)
    summary=[]
    for code,group in sorted(by_id.items()):
        spend=sum(Decimal(str(x['eur'])) for x in group)
        clicks=sum(x['clics'] for x in group)
        plan=Decimal(targets[day,code]['budget_eur'])
        summary.append(dict(id=code,impressions=sum(x['impressions'] for x in group),
                            clics=clicks,eur=float(spend),budget=float(plan),ecart=float(spend-plan),
                            cpc=float(euros(spend/clicks)) if clicks else None))
    result=dict(lot=day,version=version,ok=all(c['etat']=='Complet' for c in controls),
                controles=controls,admis=accepted,rejets=rejected,rapprochement=reconciliation,
                campagnes=summary)
    result['empreinte']=sha256(encode(result)).hexdigest()
    return result


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()


def atomic(path, content, fail=False):
    """Écriture temporaire dans le même répertoire, puis remplacement atomique."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        pending=Path(tmp.name)
        tmp.write(content[:len(content)//2] if fail else content)
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        if fail:
            raise OSError('Interruption de test avant remplacement')
        os.replace(pending,path)
    finally:
        pending.unlink(missing_ok=True)


def finish(result, destination, approval=None, fail=False):
    """Aucun réseau. Une approbation doit identifier la prévisualisation exacte."""
    dest=Path(destination)
    digest=result['empreinte']
    valid=sha256(encode({k:v for k,v in result.items() if k!='empreinte'})).hexdigest()==digest
    if not valid:
        raise ValueError('Prévisualisation modifiée')
    target=dest/'valides'/(result['lot']+'.json')
    state='Bloqué' if not result['ok'] else 'À approuver'
    atomic(dest/'apercu.json',encode(result))
    try:
        if approval is not None:
            if not result['ok'] or approval!=digest:
                state='Approbation refusée'
                raise ValueError(state)
            state='Interrompu'
            if target.is_file() and target.read_bytes()==encode(result):
                state='Déjà validé'
            else:
                atomic(target,encode(result),fail)
                state='Validé localement'
        return state
    finally:
        with (dest/'journal.jsonl').open('a',encoding='utf-8') as audit:
            audit.write(json.dumps(dict(heure=datetime.now(timezone.utc).isoformat(),
                                   lot=result['lot'],version=result['version'],empreinte=digest,
                                   etat=state,acceptes=len(result['admis']),rejets=len(result['rejets'])),
                                   ensure_ascii=False)+'\n')
