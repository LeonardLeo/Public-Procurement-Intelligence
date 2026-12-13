"""Summarise independent scanner output without suppressing findings."""
import json
from pathlib import Path
def main():
    p=Path("runs");static=json.loads((p/"bandit.json").read_text());deps=json.loads((p/"dependency-audit.json").read_text())
    findings=static["results"];vulnerabilities=[{"name":d["name"],"version":d["version"],"vulns":d.get("vulns",[])} for d in deps["dependencies"] if d.get("vulns")]
    high=[r for r in findings if r["issue_severity"]=="HIGH" and r["issue_confidence"] in ("HIGH","MEDIUM")]
    report={"static_findings":len(findings),"high_severity_medium_or_high_confidence":len(high),"vulnerable_dependencies":len(vulnerabilities),"scanner_errors":static.get("errors",[]),
            "scope":"Automated local code and Python dependency checks only; all findings retained in separate artifacts. Not independent penetration testing."}
    (p/"security-summary.json").write_text(json.dumps(report,indent=2))
    print("Security scanner summary:",json.dumps(report))
    if high or vulnerabilities or report["scanner_errors"]:raise SystemExit("Security findings require review")
if __name__=="__main__":main()
