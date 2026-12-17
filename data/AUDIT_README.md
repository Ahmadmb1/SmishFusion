# SmishFusion — historical label audit

This document records the historical audit. The raw datasets, per-message records and audit source files mentioned below are not distributed in this portfolio release.

Input: scope-filtered train (86,475) and test (4,307). All rows were screened against available archived sources using exact text matching after NFC, case folding and whitespace normalization. The primary Combined-Labeled-Dataset.csv was not recovered. A source match is corroboration, not independent confirmation. No classifier predictions were used, no network requests made, no data were generated and no model was trained. Validation remains unchanged.

## Decision policy
- Exclude rows matched to explicit spam categories in the archived datasets (Mishra & Soni, Arabic Spam, campaign dataset) when no available positive smishing evidence conflicts. Generic spam alone is not proof of non-fraud; quarantine positive rows with generic spam-only evidence. A generic spam label alongside explicit smishing evidence is not itself a contradiction.
- Quarantine conflicting binary source labels, specialized-source spam vs smishing, and individually reviewed cases with unresolved source/content conflicts or ambiguous secret requests.
- Correct only manually inspected examples whose text shows a standalone warning, verification notification, ordinary non-lure content or routine notification without affirmative external action, and without explicit positive source evidence. These are provisional **content-based** negative labels, not authenticated legitimate messages.
- Preserve inherited labels otherwise. Flag potential label issues and mixed-label groups for further review, rather than deleting by lack of keywords. Review queues include quarantined rows and retained unresolved rows; they overlap with the candidate files and must not be concatenated into training.
- `final_dataset_output(1).csv`: explicit spam is treated as spam, empty/others/wrong number as unknown, named scam categories as positive source evidence only. Generic spam is not conflated with smishing.

## Files
- `{train,test}_label_candidate.csv`: five-column runtime-compatible candidate data with corrected labels. Not an independently validated gold standard.
- `{train,test}_held_out.csv`: additional exclusions and unresolved cases; original labels/text retained.
- `{train,test}_review_queue.csv`: remaining prioritized review cases, includes quarantined cases and retained candidates.
- `{train,test}_decisions.csv`: all manual decisions, exclusions and quarantines with rationale.
- `{train,test}_label_ledger.csv`: complete row-level audit metadata, no message text.
- `summary.json`, `integrity.json`: audit counts, file hashes, and partition checks.
- `check.py`, `finalize.py`: reproducible audit against the previously archived sources and scope-filtered files.

50 rows received explicit individual content decisions (38 train, 12 test). All other rows were screened automatically; do not describe as individually verified. No negative-to-positive relabeling is justified by available evidence; three ambiguous negative credential requests were quarantined, not declared fraud. No actual sender identity or URL reputation was verified. The test has been used in prior experiments and reviewed here; it is not a new independent blind holdout. Independent bilingual annotation and fresh holdout are still required. Keep original data and previous split for reproducibility.
