import json
from pathlib import Path

from canonicalize_results import trace_signatures, violation_signatures
from export_manifest_policy import export_manifest


def test_manifest_export(tmp_path):
    manifest={"config_id":"p__utility_cost__20__0","project":"p",
              "selected_ids":["a"],"selected_candidates":[
                  {"id":"a","spec":"SpecMonitor","location":"p.C.m(C.java:7)12"}]}
    source=tmp_path/"m.json"; source.write_text(json.dumps(manifest))
    report=export_manifest(source,tmp_path/"policy.tsv")
    assert report["one_to_one_mapping"]
    assert "p.C(C.java:7)" in (tmp_path/"policy.tsv").read_text()


def test_canonical_signatures(tmp_path):
    violation=tmp_path/"violation-counts"
    violation.write_text("2 Specification S has been violated on line p.C@m.java:3. Documentation x\n")
    signatures, counts=violation_signatures(violation)
    assert signatures == ["S|p.C@m.java:3"] and counts[signatures[0]] == 2
    traces=tmp_path/"traces"; traces.mkdir()
    (traces/"locations.txt").write_text("=== LOCATION MAP ===\n4 p.C(C.java:7)\n")
    (traces/"unique-traces.txt").write_text("=== UNIQUE TRACES WITH ID ===\n0 3 [e2~4x2]\n")
    event_map=tmp_path/"events.csv"; event_map.write_text("Spec,event,2\n")
    ids, frequencies=trace_signatures(traces,event_map)
    assert ids == ["[Spec:event@p.C(C.java:7)x2]"]
    assert frequencies[ids[0]] == 3
    (traces/"unique-traces.txt").write_text("=== UNIQUE TRACES ===\n4 [e2~4]\n")
    ids, frequencies=trace_signatures(traces,event_map)
    assert ids == ["[Spec:event@p.C(C.java:7)]"]
    assert frequencies[ids[0]] == 4
