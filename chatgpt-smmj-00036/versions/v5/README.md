# SMMJ 00036 — HTR v5

Production model: CNN–CTC full diplomatic head plus auxiliary base-letter head. Six revealed spreads A–F, 795 lines. Full alphabet: 38 symbols plus CTC blank; new U+073F, semkath canonicalization U+0724 → U+0723 retained. Warm-started from v4 for 12 epochs, AdamW lr 0.00045, seed 47, loss = full CTC + 0.35 base CTC. Base v5 is the exported auxiliary head, not an independently trained model.

Training fit on all 795 reference-segmented lines: full CER 779/13945 = 5.586%, WER 727/2720 = 26.728%, exact lines 324. No marks CER 468/13527, WER 485/2720; stripped CER 298/12949, WER 332/2669. These are not blind scores. Most recent blind result remains F hybrid full CER 8.08%, WER 29.70%. Evaluate the seventh spread alone, freeze hypotheses before reference release.

Atlas: 10,235 approximate CTC letter windows, 398 selected, 22 letters, 69 joining forms. 946 approximate mark windows, 56 selected, 15 mark/punctuation classes, 35 red ink candidate lines. No exact glyph box verification or separate mark classifier. U+0323 matched 2/81, U+070F 0/7, U+073F 0/1 on training lines; do not assume these signs are reliably recognized. CTC visual scoring remains advisory only.

See manifest.json for hashes of actual local checkpoints, code, and archives. Binaries and facsimile crops are NOT uploaded to the public repository. Source XML and images must not be redistributed without established rights. Previous checkpoints retained. Reuse AGENTS.md protocol.
