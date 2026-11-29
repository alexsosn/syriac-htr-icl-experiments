# Complete v5 checkpoint archive

All 13 parts are ordinary Git binary blobs, not pointers. Reassemble with `python versions/v5/archive/restore.py` from the SMMJ workspace root (or supply `--out`). The script checks each part, the complete SHA-256 and ZIP CRC. The archive is the original local v5 ZIP, including both v5 models, the v4 initializer, code, 795 reference line crops, alignments, visual atlas, metrics and manifests. Read [ATTRIBUTION.md](ATTRIBUTION.md) for source and license. No new test references are included.
