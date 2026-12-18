"""Deterministic synthetic technical evidence; never loads procurement data."""
from pathlib import Path
import json
from procurement.local_review import build_ledger
rows=[]
for i in range(45):
    key=f"fixture-process-{i:03}";currency="GBP" if i%3 else "EUR"
    suppliers=[{"id":"s","identifier":{"scheme":"DEMO","id":"supplier-1"}}] if i%4 else [{"id":"s"},{"id":"t"}]
    buyer={"id":"b","identifier":{"scheme":"DEMO","id":"buyer-1"}} if i%2 else {"id":"b"}
    rows.append({"ocid":key,"id":f"{key}-tender","date":"2024-06-01T12:00:00Z","tag":["tender"]})
    rows.append({"ocid":key,"id":f"{key}-award","date":"2024-06-03T12:00:00Z","tag":["award"],"buyer":buyer,"awards":[{"id":f"fixture-award-{i:03}","status":"active","value":{"amount":1000+i*100,"currency":currency},"suppliers":suppliers}]})
p=Path("runs/synthetic-review.json");p.parent.mkdir(exist_ok=True)
doc=build_ledger([{"releases":rows}],"2024-06-03T23:59:59Z")
doc["evidence_kind"]="fictional_fixture"
p.write_text(json.dumps(doc,indent=2))
