"""Dependency-free line-wise PAGE XML HTR evaluation."""
import argparse
import json
import re
import unicodedata as ud
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("full", "no_marks", "plain")

def normalize(s, mode):
    s = ud.normalize("NFC", s.replace("[…]", ""))
    if mode != "full":
        s = "".join(c for c in s if not ud.category(c).startswith("M"))
    if mode == "plain":
        s = "".join(c for c in s if not ud.category(c).startswith("P"))
    return " ".join(s.split())

def distance(a, b):
    p = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j]+1, q[j-1]+1, p[j-1]+(x != y)))
        p = q
    return p[-1]

def score(rows, mode):
    n = e = w = we = exact = 0
    for row in rows:
        a, b = (normalize(row[k], mode) for k in ("text", "hyp"))
        d = distance(a, b)
        n += len(a)
        e += d
        w += len(a.split())
        we += distance(a.split(), b.split())
        exact += d == 0
    return dict(lines=len(rows), characters=n, char_errors=e, cer=e/n if n else None,
                words=w, word_errors=we, wer=we/w if w else None, exact_lines=exact)

def order(el):
    return int(re.search(r"readingOrder\s*\{index:(\d+);", el.get("custom", "")).group(1))

def get_rows(xml, prediction):
    root = ET.parse(xml)
    regions = {r.get("id"): r for r in root.findall(".//{*}TextRegion")}
    groups = prediction.read_text(encoding="utf-8").strip().split("\n\n")
    if len(groups) != 2:
        raise ValueError(f"{prediction}: expected two columns")
    rows = []
    for col, rid, group in zip(("R","L"), ("tr_2","tr_1"), groups):
        lines = sorted(regions[rid].findall("{*}TextLine"), key=order)
        pred = group.splitlines()
        if len(lines) != len(pred):
            raise ValueError(f"{prediction} {col}: {len(lines)} reference lines vs {len(pred)} predicted")
        for i, (line, hyp) in enumerate(zip(lines, pred), 1):
            u = line.find("{*}TextEquiv/{*}Unicode")
            if u is None:
                raise ValueError(f"Missing Unicode: {line.get('id')}")
            rows.append(dict(text=u.text or "", id=line.get("id"),
                             unclear="unclear {" in line.get("custom",""),
                             column=col, line=i, hyp=hyp))
    return rows

def evaluate(entry, prediction_dir):
    rows = get_rows(ROOT/entry["xml"], prediction_dir/Path(entry["prediction"]).name)
    subsets = {"all": rows, "right": [r for r in rows if r["column"]=="R"],
               "left": [r for r in rows if r["column"]=="L"],
               "without_unclear": [r for r in rows if not r["unclear"]]}
    return dict(id=int(entry["id"].split("-")[-1]), folio=entry["folio"],
                modes={m:{k:score(v,m) for k,v in subsets.items()} for m in MODES})

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prediction-dir", type=Path, default=ROOT/"predictions")
    parser.add_argument("--check", action="store_true", help="compare against archived recomputation")
    args = parser.parse_args()
    entries = json.loads((ROOT/"manifest.json").read_text(encoding="utf-8"))
    results = [evaluate(entry,args.prediction_dir) for entry in entries]
    if args.check:
        archived = json.loads((ROOT/"results/summary.json").read_text(encoding="utf-8"))
        assert results == archived, "Archived metrics differ"
    print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
