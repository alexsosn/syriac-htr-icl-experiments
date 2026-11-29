# ChatGPT — SMMJ 00036 HTR experiments

Current production model: **v6**, 927 revealed MainZone lines from seven spreads A–G. Read [AGENTS.md](AGENTS.md) before the next experiment.

- Primary metrics: full diplomatic CER/WER with NFC, whitespace collapse and U+0724 → U+0723. Stripped metrics are sanity checks only.
- Latest blind test G: full hybrid page CER 7.37%, WER 31.34%. Line CER 7.80%, WER 31.34%. [Frozen hypotheses and results](experiments/0105/).
- v6 CTC selected on training fit: full line CER 5.58%, WER 25.80%; not blind. No eighth-spread blind test yet.
- New spatial mark classifier: retrospective calibration on F improved full line CER 8.59% → 7.43%, but held G worsened 7.80% → 8.17%. **Advisory only**. Never automatically replace signs or apply grammar-based correction. Keep initial and visually reviewed hybrids separately frozen.
- 462 selected glyph windows; 17 mark classes, 1,144 candidate mark windows, 65 contrastive examples, 38 red-ink candidates.

## Recovery
- [Exact v6 source, reports and four binary checkpoints](versions/v6/code/).
- [v6 delta archive](versions/v6/archive/) contains all changed files, updated complete atlas and new training lines, and the frozen seventh experiment with evaluation. 19 binary parts verified against local Git object hashes. Reconstruct the full v6 folder using the verified v5 ZIP and v6 delta.
- From the workspace root: `python versions/v5/archive/restore.py` (unless the original verified v5 ZIP is already present), then `python versions/v6/archive/restore.py --parent syriac_atlas_v5.zip --out syriac_atlas_v6`. The latter verifies every restored file SHA-256. No retraining required.
- [v6 manifest](versions/v6/manifest.json), [method and usage](versions/v6/code/README.md), [source attribution and licensing](versions/v6/code/ATTRIBUTION.md).
- Prior version archives remain intact: [v5](versions/v5/archive/), [historical v1–v4.1](artifacts/historical/). Use versioned code rather than old src copies.

Public repository: only distribute source images, PAGE XML and derived crops when applicable rights are established; use source attribution and licensing terms. Never bundle fonts. No unrevealed ground truth or external biblical editions before freezing predictions. Current derivatives use the source CC BY-SA 4.0 terms with attribution; original local facsimiles were not independently byte-matched to upstream.
