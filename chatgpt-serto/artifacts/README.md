# Atlas persistence and recovery

GitHub is the canonical versioned location for code, protocols, run metadata, frozen hypotheses, metrics and manifests. The complete historical atlas archives v0.1–v0.5 have been copied to the user's persistent ChatGPT file Library under /Syriac HTR/chatgpt-serto. These ZIP files are not GitHub blobs and cannot be downloaded by cloning this public repository. Redistribution rights for source manuscript images, PAGE XML and derived crops are not yet confirmed. Keep the binary archives in the Library until a suitable GitHub storage and redistribution arrangement is established.

## Resume in a fresh session
1. Read ../AGENTS.md, ../README.md, ../experiments.csv and manifest.json. Work only in chatgpt-serto, not other experiment directories.
2. Locate the archive corresponding to current_atlas in the Library, materialize it locally, verify SHA-256 and unpack. Use the actual atlas images/index; do not claim atlas-assisted recognition if they cannot be restored.
3. Preserve the exact archived implementation and reference set for historical replication. The current repository code may be newer than a historical archive; do not silently substitute versions.
4. Freeze the next hypothesis and record references and exact code/atlas versions before opening target gold. Use full diplomatic CER/WER as the primary scores for that target alone.
5. After evaluation, commit new run results and algorithms, increment atlas version, create a self-contained ZIP including index, reference context images, mark layers, scripts and instructions (no font binaries), store it durably, and append checksum and storage location to manifest.json. Keep older archives immutable. Report any persistence failure explicitly.
