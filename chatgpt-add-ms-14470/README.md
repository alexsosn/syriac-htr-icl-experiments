# ChatGPT Syriac HTR — British Library Add MS 14470

Sequential exploratory in-context learning, GPT-6.2 in ChatGPT, no external editions requested. The three historical runs used 0, 1, and 2 prior image/transcription pairs respectively. Each test page was transcribed before its reference was supplied. Prior chat predictions, feedback and metrics were also in context; this was not a controlled fixed-prompt experiment.

## Reproduce

1. Obtain the exact private page images locally (filenames and SHA-256 in manifest.json). Never publish page images, crops, screenshots, atlases containing manuscript pixels or image-download URLs. User authorized publication of their XML annotations; the copies here omit imgUrl and userId metadata.
2. Start a fresh ChatGPT session with the indicated model. For historical replay, follow the order 031r, 037r, 004r. Present each image with its recorded user prompt; save both columns (right first) as UTF-8 lines separated by one blank line. Only after freezing the prediction provide the corresponding XML and score/feedback. Keep the next target XML out of the model context.
3. Run python3 evaluate.py. This reproduces the evaluation of archived predictions without requiring images. For new predictions keep a new immutable run directory and update the manifest or pass --prediction-dir. No model API, deterministic seed or exact model snapshot was recorded; visual preprocessing parameters were not reliably logged. The replay is procedural, not guaranteed bit-identical.
4. For further trials, follow PROTOCOL.md. Do not mix this manuscript with other series.

## Metrics

Primary: full Unicode-codepoint CER and whitespace-token WER, including punctuation, diacritics and internal spaces. NFC; trim and collapse whitespace per line; remove literal hypothesis abstention marker […] (missing reference content is still penalized). Sum Levenshtein errors and reference lengths over aligned physical lines; exclude numbering and separate margin regions. Secondary: remove all Unicode M marks; then also P punctuation and re-collapse spaces. No letter equivalence mapping or normalization of Syriac spelling is applied. Report the subset without unclear-tagged lines separately, not as the primary score. No claim that an untagged line is undamaged. Reference status IN_PROGRESS is provisional.

Recomputed scores in results/summary.json and per-line files supersede earlier chat percentages (preserved separately). Pages differ in difficulty and reference status; no causal ICL trend can be established. For a proper comparison, test the same unseen targets across independent sessions with different example counts.
