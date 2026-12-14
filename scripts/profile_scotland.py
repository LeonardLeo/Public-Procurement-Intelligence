"""Offline, aggregate-only profile of a supplied Scottish tender release package."""
import argparse, hashlib, json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

MAX_BYTES=16*1024*1024
METHODS={'open','selective','limited','direct'}
CATEGORIES={'goods','works','services'}

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError('Duplicate JSON key')
        result[k]=v
    return result

def bad_constant(_): raise ValueError('Nonfinite JSON')
def instant(x):
    t=datetime.fromisoformat(x.replace('Z','+00:00'))
    if t.tzinfo is None: raise ValueError('Missing timezone')
    return t.astimezone(timezone.utc)

def key(x): return isinstance(x,str) and bool(x.strip()) and len(x)<=512

def profile(raw):
    if len(raw)>MAX_BYTES: raise ValueError('Input exceeds budget')
    d=json.loads(raw,object_pairs_hook=unique,parse_float=Decimal,parse_constant=bad_constant)
    stack=[(d,0)]
    while stack:
        x,depth=stack.pop()
        if depth>64: raise ValueError('Nesting exceeds budget')
        if isinstance(x,dict): stack.extend((v,depth+1) for v in x.values())
        elif isinstance(x,list): stack.extend((v,depth+1) for v in x)
    if d.get('version')!='1.1' or not isinstance(d.get('releases'),list) or 'records' in d: raise ValueError('Expected OCDS 1.1 release package')
    rows=d['releases']; cutoff=instant(d['publishedDate']); seen=set(); processes=set(); buyer_tender=Counter()
    if not rows or len(rows)>10000: raise ValueError('Release count outside budget')
    groups=defaultdict(lambda: {'notices':0,'valued':0,'gbp_total':Decimal(0)})
    methods=Counter(); quality=Counter(); days=Counter(); values=[]
    for r in rows:
        if not key(r.get('id')) or not key(r.get('ocid')) or r['ocid'] in processes or r['id'] in seen or r.get('tag')!=['tender'] or 'awards' in r or 'contracts' in r: raise ValueError('Expected one tender-only release per process')
        processes.add(r['ocid']); seen.add(r['id']); date=instant(r['date'])
        if date>cutoff: raise ValueError('Release after package date')
        days[date.date().isoformat()]+=1
        t=r['tender']; m=t.get('procurementMethod'); c=t.get('mainProcurementCategory')
        m=m if isinstance(m,str) and m in METHODS else 'other_or_missing'; c=c if isinstance(c,str) and c in CATEGORIES else 'other_or_missing'
        methods[m]+=1; g=groups[c]; g['notices']+=1
        v=t.get('value'); amount=v.get('amount') if isinstance(v,dict) else None
        if type(amount) in (int,Decimal) and Decimal(amount).is_finite() and 0<=Decimal(amount)<=Decimal('1e18') and v.get('currency')=='GBP' and Decimal(amount).as_tuple().exponent>=-2:
            amount=Decimal(amount); values.append(amount); g['valued']+=1; g['gbp_total']+=amount
        else: quality['missing_or_invalid_gbp_value']+=1
        if t.get('status')=='active': quality['active_tender']+=1
        if 'numberOfTenderers' not in t: quality['tenderer_count_absent']+=1
        period=t.get('tenderPeriod',{})
        if 'startDate' not in period: quality['tender_start_absent']+=1
        if 'endDate' in period:
            quality['tender_deadline_present']+=1
            if instant(period['endDate'])<date: quality['deadline_before_release']+=1
        buyer=r.get('buyer',{}); bid=buyer.get('id'); tid=t.get('id')
        if key(bid) and key(tid): buyer_tender[(bid,tid)]+=1
        candidates=[buyer.get('identifier')]+[p.get('identifier') for p in r.get('parties',[]) if isinstance(p,dict) and key(bid) and p.get('id')==bid]
        identifiers={(i['scheme'],i['id']) for i in candidates if isinstance(i,dict) and key(i.get('scheme')) and key(i.get('id'))}
        if len(identifiers)==1: quality['buyer_exact_identifier_resolved']+=1
        lots=t.get('lots',[])
        if isinstance(lots,list):
            quality['lot_objects']+=len(lots)
            if len(lots)>1: quality['multi_lot_notices']+=1
        if date+timedelta(days=90)>cutoff: quality['immature_90_day_horizon']+=1
    for field in ('active_tender','deadline_before_release','immature_90_day_horizon','lot_objects','missing_or_invalid_gbp_value','multi_lot_notices','tender_deadline_present','tender_start_absent','tenderer_count_absent','buyer_exact_identifier_resolved'):
        quality[field]+=0
    total=sum(values,Decimal(0)); n=len(rows)
    if sum(g['notices'] for g in groups.values())!=n or sum(g['gbp_total'] for g in groups.values())!=total or len(values)+quality['missing_or_invalid_gbp_value']!=n: raise ValueError('Reconciliation failed')
    return {'kind':'owner_supplied_scottish_tender_snapshot','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'declared_version':'1.1','published_at':d['publishedDate'],'declared_extension_count':len(d.get('extensions',[])),'notice_count':n,'distinct_processes':len(processes),'repeated_process_histories':0,'date_range':[min(days),max(days)] if days else [],'release_day_counts':dict(sorted(days.items())),'methods':dict(sorted(methods.items())),'categories':{k:{**g,'gbp_total':format(g['gbp_total'],'.2f')} for k,g in sorted(groups.items())},'reported_gbp_values':len(values),'reported_gbp_sum':format(total,'.2f'),'largest_reported_gbp_value':format(max(values),'.2f') if values else None,'reported_gbp_sum_excluding_largest':format(total-max(values),'.2f') if values else None,'quality':dict(sorted(quality.items())),'repeated_local_buyer_tender_key_groups':sum(n>1 for n in buyer_tender.values()),'predictive_labelled_processes':0,'predictive_training_eligible':False,'publisher_reference_comparison_available':False,'scope':'One supplied tender-only export. Reported tender values, not spending or awards; potentially overlapping notices are not merged. No longitudinal model, publisher conformance, population inference or personal data export.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('package',type=Path); a=p.parse_args()
    try:
        with a.package.open('rb') as f: report=profile(f.read(MAX_BYTES+1))
    except (ValueError,TypeError,KeyError,OSError,AttributeError,OverflowError,RecursionError): p.exit(2,'Invalid or unsupported tender snapshot.\n')
    print(json.dumps(report,indent=2,allow_nan=False))
if __name__=='__main__': main()
