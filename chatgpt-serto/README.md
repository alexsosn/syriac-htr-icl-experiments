# ChatGPT Serto HTR experiments

Current atlas: v0.6, not yet tested on an unseen page. Dedicated workspace for this series of ChatGPT experiments. Read [AGENTS.md](AGENTS.md) before recognition.

## Reproduce the atlas locally
Place the six user-supplied JPG and PAGE XML pairs in sources/ with their original filenames (see [manifest](sources/manifest.json)). The build checks SHA-256. Install Python dependencies with pip install -r requirements.txt. Install Noto Sans Syriac and DejaVu Sans separately; Pillow must have RAQM support. Font paths can be set using SYRIAC_FONT, LATIN_FONT, LATIN_BOLD_FONT. No fonts bundled.

Run python build.py then python supplements.py. These regenerate the line images, RTL pixel rulers, glyph/mark index, dual-script sheets, and contrastive supplements. Run python retrieve.py U+0740 or python retrieve.py ܬ final 3 for contextual evidence. The v0.6 reference set has 111 main-text lines, 962 whitespace tokens, 3,901 letter occurrences, 22 letters; 121 selected contexts in the supplements. Printed labels use language tags syr-Syrj and syr-Syre. Coordinates are line-level; handwritten word and letter boundaries are not gold.

For a new page create a geometry JSON with a lines array of objects containing left, right, center_left, center_right and half_height, each normalized 0..1. Run python prepare_target.py target.jpg geometry.json target_dir. Inspect the strips and tiles. Freeze hypothesis.txt before seeing gold. After reveal run python evaluate.py target.xml hypothesis.txt. Results report counts and percentages with NFC, whitespace normalization, with/without marks and punctuation; include spaces in CER. Exclude marginalia/numbering. See [experiments.csv](experiments.csv) for the recomputed historical totals. Different pages were tested in each condition; no causal improvement has been established.

## Data policy
This repository is public. Original manuscript images, PAGE XML and their generated visual atlas are currently local only pending verification of redistribution terms. Source hashes are stored so exactly the same inputs can be restored. Complete atlas archives v0.1–v0.6 are preserved in the user's persistent ChatGPT Library, with checksums and version information in [artifacts/manifest.json](artifacts/manifest.json). See [recovery instructions](artifacts/README.md). This public repository contains the regeneration tools and archive manifest, not the source-bearing binary archives. Do not confuse generated atlas outputs with manually validated character segmentation.

## v0.5 mark pass
See [versions/v0.5/README.md](versions/v0.5/README.md). Run python mark_pass.py target_dir target_marks (optional --anchors anchors.json). Review the RGB/red/dark panels; proposal IDs are not Unicode labels. Apply manually confirmed codepoints with python review_marks.py base.txt reviews.json hypothesis.txt. Post-reveal diagnostic: python mark_diagnostics.py target.xml hypothesis.txt. This is a semi-manual visual workflow, not an automatic mark classifier. Local reference images and generated masks are not committed while redistribution rights are unresolved.

## v0.6
See [version notes](versions/v0.6/README.md). For untyped PAGE regions use explicit `--region tr_1` (80v); default selection remains MainZone only. The source manifest records the selection for building. Full punctuation-aware metrics on 80v are 5.32% CER and 20.25% WER.
