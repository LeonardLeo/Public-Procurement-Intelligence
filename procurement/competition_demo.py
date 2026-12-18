"""Entirely fictional, deterministic competition demonstration. No source access."""
from .competition import study_competition
from .network import analyse_network
from .sector import study

CUTOFF="2024-01-31T23:59:59Z"

def release(process,release_id,day,amount=None,currency="GBP",tender=None,include_tender=True,supplier="S1"):
    r={"ocid":"fiction-"+process,"id":release_id,"date":f"2024-01-{day:02}T12:00:00Z",
       "buyer":{"identifier":{"scheme":"DEMO","id":"B1"}}}
    if include_tender:r["tender"]=tender
    if amount is not None:
        suppliers=[{"identifier":{"scheme":"DEMO","id":supplier}}] if supplier else [{"id":"unmatched"}]
        r["awards"]=[{"id":"award","status":"active","value":{"amount":amount,"currency":currency},"suppliers":suppliers}]
    return r

def tender(method,count,code,days):
    t={"procurementMethod":method,"items":[{"classification":{"scheme":"CPV","id":code}}],
       "tenderPeriod":{"startDate":"2024-01-01T00:00:00Z","endDate":f"2024-01-{1+days:02}T00:00:00Z"}}
    if count is not None:t["numberOfTenderers"]=count
    return t

def fixture():
    open_one=tender("open",1,"45000000",10)
    open_many=tender("open",4,"45000000",20)
    direct_missing=tender("direct",None,"72000000",2)
    limited_zero=tender("limited",0,"72000000",0)
    selective_invalid=tender("selective",True,"72000000",5)
    return [{"releases":[
        release("a","a1",2,100,tender=open_one),
        release("b","b1",3,200,tender=open_many,supplier="S2"),
        release("c","c1",4,300,tender=direct_missing,supplier=None),
        release("d","d1",5,50,"EUR",limited_zero),
        release("e","e1",6,0,tender=selective_invalid),
        release("f","f1",7,75,include_tender=False),
        release("g","g1",8,25,tender=None),
        release("h","h1",9,tender=open_one),
        release("h","h2",9,tender=open_many),
        release("a","a2",11,tender=open_many),
    ]}]

def report():
    packages=fixture()
    return {"kind":"synthetic_demonstration","label":"Fictional example — not historical procurement findings",
            "as_of":CUTOFF,"competition":study_competition(packages,CUTOFF),
            "sector":study(packages,CUTOFF),"identity":analyse_network(packages,CUTOFF)["identity_diagnostics"]}
