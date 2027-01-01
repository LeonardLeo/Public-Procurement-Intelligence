"""Small deterministic fictional lifecycle, independent of historical evidence."""
from .lifecycle import aggregate

CUTOFF="2024-01-31T23:59:59Z"

def fixture():
    def row(process,rid,day,**fields):
        return {"ocid":"fiction-"+process,"id":rid,"date":f"2024-01-{day:02}T12:00:00Z",**fields}
    return [{"releases":[
        row("a","1",1,planning={},tender={"status":"planned","value":{"amount":100}}),
        row("a","2",2,tender={"status":"active","value":{"amount":150}}),
        row("a","3",3,tender={"status":"complete","value":None},awards=[{"id":"award","status":"pending"}]),
        row("a","4",4,awards=[{"id":"award","status":"active"}],contracts=[{"id":"contract","awardID":"award","status":"active"}]),
        row("a","5",5,contracts=[{"id":"contract","awardID":"award","status":"terminated","implementation":{}}]),
        row("b","1",1,tender={"status":"active"},contracts=[{"id":"contract","awardID":"later"}]),
        row("b","2",2,tender={"status":"complete"},awards=[{"id":"later","status":"active"}]),
        row("b","3",2,tender={"status":"cancelled"}),
        row("c","1",1,contracts=[{"id":"contract","status":"pending"}]),
    ]}]

def report():
    return {"kind":"synthetic_lifecycle_demonstration","as_of":CUTOFF,
            "lifecycle":aggregate(fixture(),CUTOFF)}
