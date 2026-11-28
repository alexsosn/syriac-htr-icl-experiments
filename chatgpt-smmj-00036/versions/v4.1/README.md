# SMMJ 00036 — HTR v4.1 (advisory decoding add-on)

Primary metrics: full diplomatic CER and WER. NFC, whitespace collapse, U+0724 → U+0723. Stripped metrics are sanity checks. No new blind spread was supplied. The production full_v4.pt checkpoint is unchanged; the v4 atlas remains unchanged and is distributed separately in the v4 archive. No new neural model training.

## Mark review
`mark_refine.py` proposes insertions/deletions of combining marks, punctuation and abbreviation marks in a normalized seed. Two search rounds; candidates are scored by exact CTC sequence likelihood with a penalty per character edit relative to seed. Preserves normalized letter/word skeleton; no external language model or reference. Not an independent mark classifier; CTC uses context and may miss visual marks. The heuristic limits where punctuation is inserted; it cannot find all possible readings. Out-of-vocabulary seeds are left alone. Default penalty 4 is for advisory review, not automatic acceptance.

`python batch_review.py frozen_hybrid.json line_masks/ review.json` produces unchanged `text` plus `suggested`, `requires_review`, and CTC score evidence per line. Review the color image/atlas before accepting any changes. Keep raw and revised outputs separate.

## Retrospective calibration
`python calibrate.py` uses frozen v3 ABCD checkpoint, fifth-spread frozen hybrid, and same independently segmented line masks, all bundled in replay/. Source hashes checked before scoring; reference loaded only after generating candidate choices. Penalty chosen by full line CER then WER on columns 1–2 (67 lines); evaluate on columns 3–4 (66 lines). Because this spread and its reference were previously inspected, this is a retrospective held-column experiment, NOT a new blind test. Penalty 4 selected; held-column CER 6.78% → 6.87%, WER 26.78% → 28.03%; no automatic correction enabled. All 17,897 candidate scores counted across lines; retained candidate choices in retrospective_candidates.json. Calibration may not transfer to v4 weights. `changed_lines.json` is reference-based diagnostic only: do not provide it to a blind recognizer.

## Segmentation
`segment.py` parameterizes the existing fifth-spread algorithm, without XML or expected line counts. Four manual column bounds in coordinates of image scaled to width 1488, RTL. Internally scales to 2048 pixels wide. Example replay:

```
python segment.py 0093_SMMJ_00036__098.JPG new_output --prefix E --column 929 1117 150 794 --column 729 922 130 789 --column 460 645 155 784 --column 248 441 156 781
```

Replay identical 133 positions and 133 binary masks. Matching each peak to nearest reference bounding-box center gives 133/133 in correct order on this spread; not pixel-level segmentation accuracy, not a guarantee of other spread performance. Short isolated lines and marginalia may be missed, bounds still manual, resizing may lose fine details. Preserve color crops for review. The standalone script is not a new improved segmentation algorithm.

Dependencies: Python, PyTorch, NumPy, OpenCV, SciPy, Pillow, rapidfuzz. Next test: unseen spread; record raw v4 and hybrid, then advisory corrections accepted visually; freeze predictions before XML. Evaluate full CER/WER first.
