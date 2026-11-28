# SMMJ 00036 — glyph atlas / HTR v3

## Corpus and normalization
Four released references: A=0002...007, B=0180...185, C=0139...144, D=0013...018. 530 main-zone lines (132+132+132+134); 16 occurrences of U+0724 in D. Canonicalize U+0724 to U+0723, then NFC and whitespace collapse, for training, inference and evaluation. `original_text` retains the raw PAGE XML transcription, `text` is normalized. `lines.json` maps crops to exact source line IDs. Source XML files are unchanged. Marginal zones excluded. Polygon masking and baseline flattening use reference geometry; this does not evaluate automatic segmentation.

## Checkpoints
- `initial_abc.pt`: immutable v2 checkpoint used as initialization.
- `ctc_base_abcd.pt`: letter/space model, 529 training lines (punctuation-only D3.34 excluded), 9 epochs of continued training.
- `ctc_full_abcd.pt`: initializes from updated base model and expands output head to all observed characters; trains on all 530 lines for 24 epochs. 34 output symbols including space, 22 letters and 11 marks/punctuation; plus the CTC blank. No U+0724. No external language model or dictionary. Rare marks have very few examples. Training reports are in-sample, not validation or test performance. Last epoch saved, not selected on test data.
- `base_report.json`, `full_report.json` record training curves, edit counts and per-line greedy predictions. CER includes spaces. These reports aggregate per-line distances, whereas frozen_D_metrics is whole-spread alignment. They are not directly comparable.

## Atlas
- 5907 CTC alignment candidates, 262 selected across all 4 spreads, 22 letters, 68/72 legal joining combinations. Right-joining taw corrected in position rules. Missing candidates: final/isolated gamal, isolated teth and shin. No U+0724 category. `ctc_alignment.json` includes line ID, target index, estimated x interval and model score. `ctc_atlas_1.png`–`ctc_atlas_5.png` show candidate windows on full line crops. These are approximate and not manually verified. Scores are uncalibrated. All examples come from training data.
- `marks_1.png`, `marks_2.png`, `marks.json`: 11 observed punctuation/mark types, annotated reference lines from up to four spreads; not localized glyph boxes. Consult color crops for red rubric and marks.

## Inference / next blind experiment
Use line crops segmented independently of reference. Preserve short and punctuation-only lines; previous automatic segmentation missed two lines, and v3 does not ship a new page segmenter. Use `python infer.py --binary line_ink.png` or `python infer.py line.jpg` for roughly deskewed color lines. Default model is full. Use `--model ctc_base_abcd.pt` for base. `text` is greedy output; `candidates` are up to 5 distinct strings with approximate CTC prefix beam scores (not calibrated probabilities; pruned search). Use the color image, atlas and both model outputs to correct only supported readings. Freeze raw base, full and corrected hypotheses before reference is released. Evaluate all in three normalization modes. Never use ABCD for held-out testing of the updated weights. On an unseen spread, preserve segmentation and record its mistakes separately. No independent evaluation of v3 yet.

## Reproduction
Python, numpy, opencv-python, torch, pillow, scipy, rapidfuzz. `python normalize.py` checks normalization; `python train.py` trains from the bundled initial_abc.pt and existing crops; `python atlas.py` regenerates base alignment atlas; `python marks.py` regenerates mark sheets (requires locally installed Noto Sans Syriac and DejaVu Sans fonts). `build.py` regenerates crops from the original four image/XML pairs in parent directory. Source filenames and SHA256 hashes in `sources.json`. `python evaluate.py frozen_D/ctc_raw.json frozen_D/hybrid.json --page D --out frozen_D_metrics.json` reproduces the previous blind test under v3 normalization. Do not mix the prior blind-test results with current fit metrics. All generated artifacts versioned separately from v2.
