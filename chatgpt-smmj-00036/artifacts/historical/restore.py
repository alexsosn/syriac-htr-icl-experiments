"""Reassemble an exact, byte-verified historical archive from the committed binary parts."""
from pathlib import Path
import argparse, hashlib, json, zipfile

HERE = Path(__file__).resolve().parent
def digest(data):
    return hashlib.sha256(data).hexdigest()

def restore(output):
    m = json.loads((HERE / "parts.json").read_text())
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    tmp = output.with_name(output.name + ".partial")
    total = hashlib.sha256()
    size = 0
    try:
        with tmp.open("xb") as f:
            for p in m["parts"]:
                b = (HERE / p["name"]).read_bytes()
                if len(b) != p["bytes"] or digest(b) != p["sha256"]:
                    raise ValueError("Invalid archive part: " + p["name"])
                f.write(b)
                total.update(b)
                size += len(b)
        if size != m["bytes"] or total.hexdigest() != m["sha256"]:
            raise ValueError("Full archive checksum mismatch")
        with zipfile.ZipFile(tmp) as z:
            bad = z.testzip()
            if bad is not None:
                raise ValueError("ZIP CRC mismatch: " + bad)
        tmp.rename(output)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    print(f"Verified: {output} ({size} bytes), SHA-256 {total.hexdigest()}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="smmj_historical_state.zip")
    a = p.parse_args()
    restore(a.out)
