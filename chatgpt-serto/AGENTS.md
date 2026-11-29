# Agent instructions: Serto HTR ICL
Current method: v0.7. Read this file, README.md, experiments.csv and sources/manifest.json before beginning. The reference set consists of seven already evaluated pages, 128 main-text lines. The script is Serto, not Estrangela.

## Blind protocol
1. Keep target PAGE XML and any electronic edition of its passage outside the recognition context. Do not identify/reconstruct a biblical passage before visual transcription.
2. Count main-text lines; estimate line geometry from the image alone, normalized to 0..1. Run prepare_target.py, inspect strips and adjust for clipping and neighboring lines. Retain RGB for marks. Read from right to left through overlapping tiles.
3. For each token record line, increasing right-origin pixel interval, proposed reading, uncertainty and evidence reference IDs. Inspect glyphs in the atlas by Unicode letter and joining form using retrieve.py. Prefer actual handwritten contexts over printed forms. Printed Serto and Estrangela render the same Unicode; neither is gold handwriting.
4. Check endings independently of the stem using contrastive families. Check short function words, decorated initials, line edges, and token ordering separately. Reconcile overlaps; avoid adding synonyms or normalizing unusual spellings.
5. In an independent color-image pass identify dots above/below, seyame, U+0740, U+070F, punctuation. Never infer codepoints just from red ink or syntax. Preserve abbreviated surface forms and XML conventions. Keep uncertainties outside the scored text.
6. Freeze one UTF-8 line per main line BEFORE target gold is supplied. Save predictions under runs/<run-id>/hypothesis.txt and record atlas version, reference IDs, model, date, preprocessing and exact prompt; never replace frozen hypotheses.
7. Only then evaluate against target XML with evaluate.py. Save metrics JSON, include counts and report page-global Levenshtein CER and WER for full, no_marks, letters; report per-line results separately. Exclude numbering/marginalia. Record source identifiers and hashes.
8. Add revealed reference to the next atlas version, not the current run. Keep source readings uncorrected; mark unclear XML annotations as uncertain. Never train on a page still in a held-out test set.

## Observed failure modes
- 129 L01 and L08: word order changes. Spatial sequence must prevail.
- 129 L06/L08: lexical replacement ܡܥܝܢܐ → ܡܒܘܥܐ.
- 129 L09: abbreviated ܏ܬܠܡ̈ܝܕܘ must not be expanded.
- 129 L10: XML flags ܥܠܘ as unclear; do not treat as high-certainty evidence.
- 68v L01: omitted ܐܠܗܐ and final ܏ܘ. Inspect both line edges.
- 68v: compare endings in ܢܦܫܐ / ܢܦܫܗ / ܢܦܫܟ / ܢܦܫܝܟ and ܩܕܡܝ / ܩܕܡܝܐ; do not harmonize by grammar.
- Distinguish unusual gold readings from conjectural corrections.
- Coordinates in source XML are line-level only. Unicode joining forms are derived, not expert-labeled handwritten variants.

## Experimental design
Historical scores are on different pages, not an ablation. For causal comparisons, run independent zero-shot and ICL conditions on the same held-out pages; freeze both before revealing gold. Keep previous references, test pages, and manuscript identity/hand separated; report pooled and per-page counts. Never claim improvements from unequal page difficulty alone.

## Persistence
Commit code, prompts, frozen predictions, metrics and manifests here after each round. The repo is public; do not commit source facsimiles, source XML, or generated image crops until redistribution permission is established. Use locally supplied files verified by the manifest. Do not bundle fonts.

## Primary scoring priority (user requirement)
Full diplomatic CER and WER including diacritics and punctuation are the primary metrics, not the normalized letters-only scores. Report full scores first; stripped scores are diagnostic only. Each run scores a single new target page, never a concatenation of previous pages.

## v0.5 independent spatial mark pass (mandatory)
After freezing a base-letter draft, run mark_pass.py on the blind rectified Lxx.png strips. Inspect original RGB and red/dark masks side by side. Candidate IDs are local to each line; x_r is pixel position from the right. The estimated ink-body peak is not an expert baseline. Manually record approximate token and letter spans in anchors.json, optionally rerun with --anchors. Compare candidates with reference line contexts and exact Unicode marks. Never interpret all red ink or detached dark shapes as encoded marks: intrinsic letter dots, ornaments, bleed-through and ink from neighboring lines are confounders. Check cropped boundaries and marks absent from the detector by inspecting RGB. For each accepted mark record line, token, letter ordinal, codepoint, placement and evidence in reviews.json; unresolved proposals are not automatic insertions. Use review_marks.py to apply the confirmed marks without modifying base letters. If a base reading needs correction, log and refreeze the draft before revalidating anchors and reviews. Save both drafts and review ledger with the run. Full CER and WER remain primary. mark_diagnostics.py is post-reveal only; its base-exact subset is not the primary evaluation.
127: upper dots 2/10 correct position, lower dots 8/15, seyame 12/18, on aligned identical base tokens. Repeated lexical variants ܡܥܪ̈ܦܢܐ, ܥܘܪܦܢܗܘܢ; do not insert ܒܐܘܪܫܠܡ absent from image; preserve ܏ܬܠ̈ܡܝܕܘ. Standalone punctuation and U+070F must be visually checked.

## Durable atlas checkpoints (user requirement)
After every evaluated page or algorithm/atlas change, save code, exact protocol, prompts, metrics, frozen drafts, review ledgers, geometry and source/atlas manifests in GitHub; also persist the complete versioned atlas archive, including generated visual references and indices, rather than relying on chat context or temporary paths. Read artifacts/manifest.json and artifacts/README.md to restore the current atlas from the user's Library. Verify its SHA-256 before use. Keep historical versions immutable. Pending source redistribution clearance, keep full source-bearing ZIP archives in the user's Library and commit their version, size, checksum and storage path here. Never claim that those binaries are in GitHub or that an upload succeeded without verification. Do not mix this workspace with other manuscript series.

## v0.6 punctuation and explicit main-region selection
80v v0.5 full CER 48/903, WER 32/158. Its main text region is untyped tr_1; explicit --region tr_1 is required for evaluation and diagnosis, and region_ids in source manifest for atlas building. Never silently include unlabeled marginalia. Missing all seven U+0706 and one U+0707 on identical base tokens: prioritize contrasts among U+002E, U+003A, U+0706 and U+0707 in the independent punctuation pass. Inspect both line edges, U+070F abbreviations (L01, L18), and short words (L13). Use actual gold line contexts; never expand abbreviations. v0.5 run had partial protocol execution, so its improvements cannot be attributed specifically to mark detector. Freeze base draft independently and record verified candidate anchors before final hypothesis. The v0.6 archive has been backed up to the Library, with checksum in artifacts/manifest.json.

## v0.7 colophon and genre shift
Page 160 v0.6 scored full CER 418/782 (53.45%), WER 116/133 (87.22%); only 21 base-exact aligned tokens. This exposes severe lexical hallucination outside Gospel text. Do not infer visual HTR improvement from different Gospel pages or identify passages to reconstruct text. Report genre separately. For non-Gospel text prioritize short visually supported tiles, preserve uncertain sequences rather than inventing conventional formulas, and keep geometry/mark evidence. Names, places and formulae from the revealed colophon have been added to the v0.7 archive (128 lines); they are reference only and 160 is no longer blind. No new blind v0.7 score. Design future paired independent tests on novel Gospel and non-Gospel pages. Do not assume identical scribal hands.
