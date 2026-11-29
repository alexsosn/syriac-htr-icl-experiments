# SMMJ 00036 — HTR v5

Primary metrics: full diplomatic CER/WER with NFC, whitespace collapse and U+0724 → U+0723. Stripped metrics are diagnostic only. Source XML unchanged, `sic` corrections not applied. MainZone only.

## Data and training
Six revealed spreads A–F, 795 lines (132/132/132/134/133/132). `build.py` rebuilds reference crops from image/XML pairs in parent directory. `sources.json` records actual source hashes. `train_v5.py` warm-starts from bundled `full_v4.pt`, adds U+073F while copying existing output weights, restores auxiliary head, trains 12 epochs with AdamW lr 0.00045, seed 47 and full CTC + 0.35 base CTC loss. `full_v5.pt` is the production full head; `base_v5.pt` is the exported auxiliary head, not an independently trained model. Full vocabulary 38 symbols plus blank. All six spreads used for training; final greedy fit: CER 5.586%, WER 26.728%, 324/795 exact lines. Epoch zero is a mixed seen/unseen fit baseline on the expanded corpus. No seventh-spread blind test performed.

## Atlas and diagnosis
`ctc_alignment.json` / `ctc_atlas_*.png`: 10,235 approximate CTC candidates, 398 selected, 22 letters, 69 joining forms. `mark_alignment.json` / `mark_alignment_*.png`: 946 approximate full-height mark windows, 56 selected. `marks.json` / `marks_*.png`: reference line examples for all 15 signs. `red_ink_candidates.png`: 35 color candidates selected by HSV heuristic. Windows are not verified glyph boxes; probabilities uncalibrated. `mark_fit_v5.json`: matched signs in equal runs of Levenshtein alignment on training lines; not independent mark classifier metrics. U+0323 only 2/81 matched, U+070F 0/7, U+073F 0/1; rare classes remain unresolved. No independent mark-only classifier or new color neural architecture implemented.

## Reproduction
Dependencies: Python, torch, numpy, scipy, opencv-python, Pillow, rapidfuzz. `python train_v5.py` requires bundled v4 initializer and `lines.json` + crops; `python atlas.py`, `python marks.py`, `python localize_marks.py` regenerate atlas. System fonts needed for atlas rendering, not bundled. `python infer.py --binary --model full_v5.pt --beam-width 16 --top-k 5 lines/F1.15_ink.png` is a smoke test. Segment unseen image with `segment.py`, manually set column boundaries. `verify.py` and `mark_refine.py` are advisory only; don't auto-accept edits. For new blind tests freeze all hypotheses and hashes before reference release. Test seventh spread only; do not aggregate past training pages into its test CER/WER.

Previous blind result F: full hybrid page CER 8.08%, WER 29.70%. Different spreads are not controlled comparisons. Public repository: do not redistribute source images/XML/derived crops without established rights.
