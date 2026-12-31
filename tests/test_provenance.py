"""Offline evidence-integrity checks against Phase 7's verified snapshot.

Git blob IDs are consistency anchors, not source-authenticity signatures.
"""
import hashlib
import json
import re
import struct
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/"docs"
# Git blob IDs from commit 47ba2cc9cf9630dbf1e1d921d99e39a7ec18f0bf.
FROZEN={
    "initial-source-probe.json":"8c3d3714adcf21e953bf0baaa03731e8443c85a3",
    "record-history.json":"cfc9042bf62674510976770c1b08748d9b7b6959",
    "cohort-network.json":"161d62c1c86b8d53f65069fe0460b84bdf4fb9ff",
    "reference-merge.json":"bd89a9d9b5837a2cca9908a08317aa51ed185ec0",
    "identity-diagnostics-recovered.json":"31b51e37853c57f2e225e1db6ecc2a788c625211",
}
VIEWS=("overview","history","network","source","competition","competition-demo","lifecycle-demo","synthetic-review","scottish")
MODES={
    "scottish":"separate Scottish historical aggregate",
    "competition-demo":"fictional competition demonstration",
    "lifecycle-demo":"fictional lifecycle demonstration",
    "synthetic-review":"synthetic local evidence",
}
def unique_pairs(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError("Duplicate manifest key")
        out[key]=value
    return out

class ProvenanceTests(unittest.TestCase):
    def test_frozen_evidence_bytes(self):
        evidence=ROOT/"evidence"
        self.assertEqual(set(p.name for p in evidence.glob("*.json")),set(FROZEN))
        for name,expected in FROZEN.items():
            raw=(evidence/name).read_bytes()
            actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
            self.assertEqual(actual,expected,name)
    def test_all_capture_bytes_and_dimensions(self):
        folder=ROOT/"screenshots"
        manifest=json.loads((folder/"manifest.json").read_text(),object_pairs_hook=unique_pairs)
        self.assertRegex(manifest["source_commit"],r"^[0-9a-f]{40}$")
        self.assertRegex(str(manifest["workflow_run"]),r"^[0-9]+$")
        # Only the exact previous published manifest may precede the new captures.
        legacy=hashlib.sha256((folder/"manifest.json").read_bytes()).hexdigest()=="dcddd27e750ffec0d17b44defb00b0738681d2d3da732053e4d6f249fad99dc5"
        views=tuple(v for v in VIEWS if not legacy or v!="scottish")
        expected={f"{view}-{width}.png":(view,width) for view in views for width in (390,1440)}
        records=manifest["captures"]
        self.assertEqual(len(records),len(expected))
        self.assertEqual({p.name for p in folder.glob("*.png")},set(expected))
        self.assertEqual({r["file"] for r in records},set(expected))
        for r in records:
            view,width=expected[r["file"]]
            raw=(folder/r["file"]).read_bytes()
            self.assertEqual(raw[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(raw[12:16],b"IHDR")
            w,h=struct.unpack(">II",raw[16:24])
            self.assertEqual(w,width)
            self.assertEqual((w,h),(r["width"],r["height"]))
            self.assertGreater(h,0)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),r["sha256"])
            if view=="competition":
                self.assertIn(r["mode"],("historical aggregate unavailable","frozen field presence; detailed competition unavailable"))
            else:self.assertEqual(r["mode"],MODES.get(view,"frozen historical aggregate viewer"))
