# ChatGPT — SMMJ 00036 HTR experiments

Dedicated workspace for iterative Syriac HTR on manuscript SMMJ 00036. Current model: v5. Current correction method: v4.1 advisory CTC mark rescoring with visual LLM revision.

Read [AGENTS.md](AGENTS.md) before the next experiment.

## Current state
- Six revealed spreads, 795 main-zone lines (A–F); production v5 trained on all six.
- Latest blind test F: full hybrid CER 8.08%, WER 29.70% (page-level). Stripped metrics are diagnostics only.
- v5 training fit: full CER 5.59%, WER 26.73%; not blind. No seventh-spread blind test yet.
- Canonicalize U+0724 to U+0723 in all modes; preserve original XML.
- Do not use any unrevealed ground truth or external biblical editions before freezing predictions.

## Recovery
- [Exact v5 source, reports and binary weights](versions/v5/code/).
- [Complete archive](versions/v5/archive/), 13 verified binary parts; includes visual atlas, line crops, alignment metadata, 795 training references, v4 initializer and v5 weights.
- Restore from this workspace root: `python versions/v5/archive/restore.py`, then unpack the verified ZIP. No retraining required.
- [Manifest](versions/v5/manifest.json), [source attribution and license](versions/v5/archive/ATTRIBUTION.md), [sixth blind evaluation](experiments/0219/evaluation-summary.json).
- [Historical checkpoint archive](artifacts/historical/): 9 verified binary parts, 13 previous checkpoint files, exact versioned code, atlas indices, and frozen experiment evidence. Restore via `python artifacts/historical/restore.py`. Historical raster sheets and duplicate crops are omitted; latest v5 visual atlas is complete.

## Layout
- `versions/`: immutable per-version models, code, documentation and recoverable archives.
- `experiments/`: frozen predictions and evaluations.
- `src/`: earlier reusable scripts; prefer the exact versioned code for reproducibility.
- `artifacts/`: historical package manifests.

Public repository: only distribute source images, PAGE XML and derived crops when the applicable rights are established; use source attribution and license terms. Never bundle fonts. No unrevealed test reference files.
