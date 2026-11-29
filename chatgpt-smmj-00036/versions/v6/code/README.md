# SMMJ 00036 — HTR v6

Seven revealed spreads A–G, 927 main-zone lines. The primary metric is full diplomatic CER/WER after NFC, whitespace collapse and U+0724 → U+0723. No-marks and letters-only metrics are sanity checks. Previous blind test G: page CER 7.37%, WER 31.34%; line CER 7.80%, WER 31.34%. Do not replace the frozen hypotheses or reuse G as a new blind test.

## Production models
- `full_v6.pt`: v5 warm start, full CTC + 0.35 auxiliary base CTC; 40 symbols plus blank, including new U+0736 and U+0748. 12 epochs, lr=0.00015; selected epoch 11 by full **training** CER then WER. Fit 915/16406 CER 5.577%, 827/3205 WER 25.803%; 388/927 exact lines. These are not independent test metrics. `full_v6_report.json` includes all epochs; `first_v6_report.json` documents initial higher-lr run.
- `base_v6.pt`: exported auxiliary head from the selected full checkpoint.
- `spatial_marks_v6.pt`: new visual CNN suffix classifier. The input is two 48×48 patches sampled from native-resolution binary line images, one centered at a base CTC forced-alignment peak, one at the following boundary. Targets are observed sequences of combining marks/punctuation after anchors (including empty); weak supervision, not exact glyph boxes. 15,022 anchors including 1,019 positive; 54/927 lines skipped due to alignment or unsupported whitespace layouts; low-confidence anchors excluded. Model trained for 10 epochs. The score is not a calibrated probability. It cannot change letters or underlying word boundaries, cannot restore separate punctuation-only tokens in unsupported layouts, and does not use color as input. For rare classes a single training example is insufficient.

## Retrospective ablation (do not describe as blind)
`spatial_marks_abcde.pt`: classifier trained only on A–E; base_v5 aligner trained A–F. F used for threshold selection, G withheld from all model fitting and threshold selection. Uses frozen hybrid hypotheses and independent segmentation for both. F full line CER/WER 8.59/29.70 -> 7.43/29.46; G 7.80/31.34 -> 8.17/33.20. Letters-only CER unchanged. Automatic application fails held-G validation; never use it as default. The production classifier trained on A–G is for advisory review, not validated on a fresh spread.

## Next blind test H
1. Independently segment with `segment.py`, manual column bounds RTL; preserve original color crops and binary masks. No new reference or external texts. Use exact v6 model weights with `infer.py` (both full and base, save greedy + beam candidates).
2. Use `ctc_atlas_*.png`, `mark_alignment_*.png`, `contrastive_marks_*.png`, and `red_ink_candidates.png`. The contrastive sheets show original RTL orientation; base-anchor and boundary patches, red center guides, not physical glyph boxes.
3. Freeze a first visual hybrid. Run `python spatial_marks.py apply --model spatial_marks_v6.pt --aligner base_v6.pt --hypotheses hybrid.json --line-dir lines --output spatial_advisory.json --threshold .50 --margin .50`. This writes separate proposals with anchor position, scores and unchanged source text. The threshold is from failed retrospective calibration, NOT a validated acceptance rule. Review suggestions against the color crops. Retain the original hybrid independently; only accept visually supported changes; save new hybrid separately. Use verify.py CTC scores as advisory. No automatic mark changes or grammatical expansions. Freeze all hypotheses, code, model hashes and coordinates before receiving XML. Then score the new spread alone (including full CER/WER, line metrics when aligned); compare first and revised hybrid on the same spread.
4. Only after evaluation add H to training/atlas. Preserve historical checkpoints and reports.

## Atlas
462 selected base-letter examples, 11,931 candidate windows, 22 letters, 69 joining forms. 1,144 full CTC mark windows, 68 selected, 17 distinct mark/punctuation classes. Contrastive atlas: 65 examples across 17 classes. 38 red-ink line candidates, not an automatic rubric recognizer. All spatial labels are approximate. No fonts bundled.

See `sources.json` for provenance, `ATTRIBUTION.md` for source terms, `spatial_marks_ablation.json` for the failed calibration and `spatial_marks_G_predictions.json` for the exact retrospective proposals. Original PAGE XML is kept unchanged outside this package. The v6 delta plus verified v5 archive reproduces all v6 files.
