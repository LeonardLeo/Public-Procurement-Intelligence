"""Future observed supplier attribution, not supplier risk or misconduct.

One row per process, using only the first explicit tender before any award.
The endpoint is conditional on a subsequently observed first active award.
"""
import argparse,json,math
from collections import Counter,defaultdict
from datetime import timedelta
from .core import release_inventory,instant,party_key,money,identifier
from .competition_export import read_local_packages

FEATURES=("open_method","method_reported","buyer_resolved","gbp_value_reported","log_gbp_value","items_reported")
HORIZON=timedelta(days=90)
MIN_PARTITION=30
MIN_PER_CLASS=10
POST_TENDER=frozenset(("award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination"))
TENDER_CHANGES=frozenset(("tenderUpdate","tenderAmendment","tenderCancellation"))
AWARD_TAGS=frozenset(("award","awardUpdate","awardCancellation"))
TAGS=frozenset(("planning","planningUpdate","tender","tenderUpdate","tenderAmendment","tenderCancellation","award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination"))

def extract(packages,as_of):
    cutoff=instant(as_of);accepted,inventory=release_inventory(packages,as_of)
    if inventory.get('invalid_release',0):raise ValueError('Malformed release inventory cannot establish chronology')
    grouped=defaultdict(list)
    for date,r,_ in accepted:grouped[r["ocid"]].append((date,r))
    rows=[];excluded=Counter()
    if inventory.get('quarantined_processes',0):excluded['conflicting_release_process']=inventory['quarantined_processes']
    for key,history in sorted(grouped.items()):
        if any(not isinstance(r.get('tag'),list) or not r['tag'] or not all(isinstance(x,str) and x in TAGS for x in r['tag']) or len(set(r['tag']))!=len(r['tag']) for _,r in history):
            excluded['unknown_or_compiled_release_type']+=1;continue
        tenders=[(t,r) for t,r in history if 'tender' in r['tag'] and isinstance(r.get('tender'),dict)]
        if not tenders:excluded["no_tender"]+=1;continue
        start,r=tenders[0]
        if sum(t==start for t,_ in history)!=1 or any(t<=start and ("awards" in a or POST_TENDER.intersection(a["tag"]) or "contracts" in a) for t,a in history):
            excluded["ambiguous_or_award_already_observed"]+=1;continue
        if any(t<=start and TENDER_CHANGES.intersection(a["tag"]) for t,a in history):
            excluded["prior_or_simultaneous_tender_revision"]+=1;continue
        if start+HORIZON>cutoff:excluded["immature_horizon"]+=1;continue
        follow=[(t,a) for t,a in history if start<t<=start+HORIZON and "awards" in a]
        if any(not AWARD_TAGS.intersection(a["tag"]) for _,a in follow):
            excluded["award_object_without_award_stage"]+=1;continue
        if any(not isinstance(a["awards"],list) or any(not isinstance(x,dict) for x in a["awards"]) for _,a in follow):
            excluded["invalid_followup"]+=1;continue
        if any(any(not identifier(x.get('id')) for x in a['awards']) or len({x['id'] for x in a['awards']})!=len(a['awards']) for _,a in follow):
            excluded['invalid_award_keys']+=1;continue
        candidates=[(t,a,x) for t,a in follow for x in a["awards"] if x.get("status")=="active"]
        if not candidates:excluded["no_observed_active_award"]+=1;continue
        when,award_release,award=candidates[0]
        if sum(t==when for t,_,_ in candidates)!=1 or sum(t==when for t,_ in history)!=1:
            excluded["ambiguous_first_award"]+=1;continue
        suppliers=award.get("suppliers")
        label=int(isinstance(suppliers,list) and len(suppliers)==1 and party_key(suppliers[0],award_release) is not None)
        tender=r["tender"];value=tender.get("value");amount=money(value.get("amount")) if isinstance(value,dict) and value.get("currency")=="GBP" else None
        method=tender.get("procurementMethod")
        x=[int(method=="open"),int(method in ("open","limited","selective","direct")),int(party_key(r.get("buyer"),r) is not None),
           int(amount is not None),math.log1p(float(amount)) if amount is not None else 0.0,int(isinstance(tender.get("items"),list) and bool(tender["items"]))]
        rows.append({"process":key,"start":start,"label_date":when,"x":x,"y":label})
    return rows,dict(excluded)

def partition(rows,split):
    boundary=instant(split);train=[];test=[];purged=0
    if len({r["process"] for r in rows})!=len(rows):raise ValueError("Process overlap")
    for i,r in enumerate(rows):
        if r["start"]<boundary:
            if r["start"]+HORIZON<boundary and r["label_date"]<boundary:train.append(i)
            else:purged+=1
        else:test.append(i)
    for indices in (train,test):
        labels=Counter(rows[i]["y"] for i in indices)
        if len(indices)<MIN_PARTITION or set(labels)!={0,1} or min(labels.values())<MIN_PER_CLASS:raise ValueError("Insufficient labelled temporal partition")
    return train,test,purged

def evaluate(rows,split,kind):
    import pandas as pd
    from sklearn.dummy import DummyClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import accuracy_score,f1_score,roc_auc_score,brier_score_loss,confusion_matrix,average_precision_score
    from buildml import Session
    from importlib.metadata import version
    train,test,purged=partition(rows,split)
    keep=train+test;frame=pd.DataFrame([rows[i]["x"]+[rows[i]["y"]] for i in keep],columns=[*FEATURES,"target"])
    results={}
    x_train=frame.iloc[:len(train)][list(FEATURES)];y_train=frame.iloc[:len(train)]['target']
    x_test=frame.iloc[len(train):][list(FEATURES)];y_test=frame.iloc[len(train):]['target']
    for name,model in (("prior_baseline",DummyClassifier(strategy="prior")),("logistic",LogisticRegression(max_iter=500,random_state=42))):
        session=Session.ingest(frame.copy()).set_roles({**{c:"feature" for c in FEATURES},"target":"target"})
        session.inject_split(train_indices=list(range(len(train))),test_indices=list(range(len(train),len(keep))))
        session.scale(method="standard")
        session.fit(model,task="classification")
        metrics=session.evaluate(partition="test").metrics
        results[name]={k:float(metrics[k]) for k in ("accuracy","f1_macro") if k in metrics}
        if "accuracy" not in results[name] or "f1_macro" not in results[name] or any(not math.isfinite(v) for v in results[name].values()):raise ValueError("Unavailable evaluation metrics")
        from sklearn.base import clone
        reference=make_pipeline(StandardScaler(),clone(model)).fit(x_train,y_train)
        predicted=reference.predict(x_test);prob=reference.predict_proba(x_test)[:,1]
        oracle={"accuracy":accuracy_score(y_test,predicted),"f1_macro":f1_score(y_test,predicted,average="macro")}
        if any(abs(results[name][k]-v)>1e-10 for k,v in oracle.items()):raise ValueError("BuildML/reference metric mismatch")
        results[name].update(roc_auc=float(roc_auc_score(y_test,prob)),average_precision=float(average_precision_score(y_test,prob)),
                             brier=float(brier_score_loss(y_test,prob)),confusion_matrix=confusion_matrix(y_test,predicted,labels=[0,1]).tolist())
    return {"kind":kind,"buildml_version":version("buildml"),"features":list(FEATURES),"split":split,"train":len(train),"test":len(test),"purged":purged,
            "train_positive":sum(rows[i]["y"] for i in train),"test_positive":sum(rows[i]["y"] for i in test),"metrics":results,"metric_crosscheck":"BuildML accuracy and macro F1 agree with independent sklearn pipeline; probability metrics from sklearn reference",
            "scope":"Conditional observed first active award within 90 days; no observed award excluded, not negative. Single-supplier exact identifier outcome, not wrongdoing. No identifiers, individual predictions or model artifact exported. No external validity claim."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--as-of",required=True);p.add_argument("--split",required=True);p.add_argument("packages",nargs="+")
    a=p.parse_args()
    try:
        packages,manifest=read_local_packages(a.packages);rows,excluded=extract(packages,a.as_of)
        result=evaluate(rows,a.split,"local_unverified_predictive_research");result["excluded"]=excluded;result["inputs"]=manifest
    except (ValueError,OSError,KeyError,TypeError,OverflowError):
        p.exit(2,"Predictive research rejected: insufficient or invalid local histories.\n")
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__":main()
