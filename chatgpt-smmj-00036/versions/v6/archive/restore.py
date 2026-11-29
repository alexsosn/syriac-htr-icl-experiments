"""Restore v6 from byte-verified v5 archive and committed v6 delta parts."""
import argparse, hashlib, json, zipfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()
def restore(parent, output, delta):
    parent, output, delta = map(Path, (parent, output, delta))
    if output.exists():
        raise FileExistsError(output)
    m = json.loads((HERE / "parts.json").read_text())
    if not delta.exists():
        tmp = delta.with_name(delta.name + ".partial")
        try:
            with tmp.open("xb") as f:
                for p in m["parts"]:
                    b = (HERE / p["name"]).read_bytes()
                    if len(b) != p["bytes"] or sha(b) != p["sha256"]:
                        raise ValueError("Invalid archive part: " + p["name"])
                    f.write(b)
            if tmp.stat().st_size != m["bytes"] or sha(tmp.read_bytes()) != m["sha256"]:
                raise ValueError("Delta checksum mismatch")
            tmp.rename(delta)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    if delta.stat().st_size != m["bytes"] or sha(delta.read_bytes()) != m["sha256"]:
        raise ValueError("Delta checksum mismatch")
    tmp = output.with_name(output.name + ".partial")
    if tmp.exists():
        raise FileExistsError(tmp)
    try:
        with zipfile.ZipFile(delta) as d, zipfile.ZipFile(parent) as v5:
            if d.testzip() is not None or v5.testzip() is not None:
                raise ValueError("ZIP CRC mismatch")
            manifest = json.loads(d.read("restore_manifest.json"))
            if sha(parent.read_bytes()) != manifest["parent_sha256"]:
                raise ValueError("Parent v5 SHA-256 mismatch")
            tmp.mkdir(parents=True)
            for record in manifest["files"]:
                rel = Path(record["path"])
                if rel.is_absolute() or ".." in rel.parts:
                    raise ValueError("Invalid path")
                data = d.read(record["path"]) if record["source"] == "delta" else v5.read("syriac_atlas_v5/" + record["path"])
                if len(data) != record["bytes"] or sha(data) != record["sha256"]:
                    raise ValueError("File checksum mismatch: " + record["path"])
                f = tmp / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
            (tmp / "restore_manifest.json").write_bytes(d.read("restore_manifest.json"))
            tmp.rename(output)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    print(f"Restored {len(manifest['files'])} verified files to {output}")
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent", default="syriac_atlas_v5.zip")
    p.add_argument("--out", default="syriac_atlas_v6")
    p.add_argument("--delta", default="syriac_v6_delta.zip")
    a = p.parse_args()
    restore(a.parent, a.out, a.delta)
