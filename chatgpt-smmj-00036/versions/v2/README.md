# SMMJ 00036 — glyph atlas v2 / CTC

## Data and provenance
- A: 0002_SMMJ_00036__007, B: 0180_SMMJ_00036__185, C: 0139_SMMJ_00036__144.
- 396 main-zone lines, in PAGE XML reading order. Marginal and numbering zones excluded.
- JPEG inputs available at 2048 px width, not the 5616 px width declared by XML. Coordinates rescaled. Baselines flattened; polygon masks remove adjacent regions. Some traces of neighboring lines can remain.
- `lines.json` maps every crop to the source XML region and line ID and includes the diplomatic transcription. `lines/` contains color and binarized crops.

## Retrospective evaluation (letters and spaces only)
- `ctc_ab.pt`: CNN-CTC trained on A and B only (198 training lines, 66 validation lines, final checkpoint selected on validation CER). 30 epochs, seed 47. No dictionary or external text. Test C has 132 lines, using ground-truth line segmentation.
- `ctc_report.json` records per-line test predictions and references, learning curve, edit counts and denominators. CER 650/2370 = 27.426%; WER 364/485 = 75.052%; 3 exact lines.
- This is supervised learning, not pure ICL. C was already known from earlier work; evaluation is retrospective, not a prospective blind experiment. Test C was not used for gradient updates or checkpoint selection in this run.
- `ctc_abc.pt`: separate model fine-tuned for 15 epochs on all 396 lines AFTER the evaluation. Must not be evaluated on A/B/C as held-out data.
- Current model strips everything except the 22 Syriac letters and spaces. Normalization removes punctuation/marks, normalizes whitespace. CER includes spaces. Evaluation sums per-line Levenshtein distances.

## Atlas
- `ctc_atlas_1.png`–`ctc_atlas_5.png`: 198 selected examples (up to 3 per observed letter/joining form, preferably from distinct spreads), 22 letters, 69/74 theoretically possible joining combinations. Red rectangles are approximate CTC time windows; NOT human-verified glyph bounding boxes. `ctc_alignment.json` contains 4438 candidates and selected examples with provenance, text, character index, x interval, peak probability and in-training line CER. Probabilities are uncalibrated. All examples use the ABC model on its training data. Do not treat the number of examples as verified character-level annotations. Diacritics require a separate pass from the original color crop.
- `samples.json`, `samples/`, `features.npy`, `stats.json`: experimental whitespace-based word and joining-group candidate extraction. Low precision, do not use as trusted labels. On cross-spread nearest-neighbor retrieval, word top1 matches 17/100 and group top1 matches 36/145 among crops with a label present on a different spread. The segmentation used the GT token count, so these are diagnostic retrieval scores, not HTR accuracy. Prefer CTC atlas.

## Next-page protocol
1. Hold out a new spread; never inspect its transcription before recording predictions. Segment the image manually or independently, crop each line, sort in RTL column order. Record any segmentation uncertainty. Do not insert guessed verses.
2. Run `python infer.py line1.png line2.png ...` using `ctc_abc.pt`. For preprocessed masks use `--binary`. Default inference expects roughly deskewed line crops with similar scale to the training images, so results on raw unsegmented spreads are not validated.
3. Freeze the raw CTC prediction. Use the original color line and the atlas to propose a separate corrected hypothesis, with marks/punctuation restored visually. Consult the red target windows and line provenance, never use source-text retrieval. Keep raw and corrected results separate.
4. After reference release, score both with identical normalization and segmentation policies; record S/D/I and denominators. For a strict comparison on a new page, run the no-atlas and atlas-only ICL conditions independently too. For genuine ICL effects, use separate sessions with controlled context and identical line crops.
5. Update the atlas/model exclusively with released references. Keep checkpoints and test outputs immutable. Do not claim improvement based on training-set CER.

## Reproduction
Python with numpy, scipy, opencv-python, pillow, torch. `build.py` creates line crops from source images and PAGE XML (expected in the parent folder); `train_ctc.py` reproduces the AB test; `align_ctc.py` fine-tunes ABC and builds the alignment atlas. `infer.py` runs on manually segmented lines without loading references.
