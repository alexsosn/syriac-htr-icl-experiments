# ChatGPT — SMMJ 00036 HTR experiments

Dedicated workspace for iterative Syriac HTR on manuscript SMMJ 00036. Current method: v4.1 (CNN–CTC with auxiliary base-letter head, beam search, glyph/mark atlas, visual LLM correction, advisory CTC mark rescoring).

Read [AGENTS.md](AGENTS.md) before the next experiment.

## Current state
- Five revealed spreads, 663 main-zone lines (A–E). Production checkpoint v4 was trained on all five.
- Latest blind test E: full hybrid CER 7.36%, WER 28.13% (page-level); stripped CER 2.23%, WER 6.38% is a sanity check.
- v4 fit metrics are in-sample, not blind. No sixth-spread blind test yet.
- v4.1 mark rescoring failed to improve held-column results and is advisory only.
- Canonicalize U+0724 to U+0723 in all metrics, atlas and training. Preserve original XML.

## Layout
- `versions/`: historical documentation and reports.
- `experiments/`: frozen predictions and evaluations, when available.
- `src/`: reusable scripts.
- `artifacts/`: manifests for model and atlas packages. Binary packages are not present until actually uploaded.

Public repository: do not redistribute manuscript images, source XML, or derived image crops without established rights. Never bundle fonts. Keep unrevealed ground truth out of the recognition context. Store only approved data in public Git.

The initial migration is partial: the original local archives contain the full models, code, crops and atlas; their hashes are recorded separately. Do not assume a manifest means the binary has been uploaded.
