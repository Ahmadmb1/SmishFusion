# Evaluation data and source permissions

`smishfusion_public_test.csv` contains 48 records selected for supplementary offline evaluation: 24 legitimate (source label ham) and 24 source-labeled smishing. Generic spam was excluded. Every message text is unmodified from the source CSV. No synthetic, generated, or translated texts are included.

## Licensed source

Sandhya Mishra and Devpriya Soni. (2022). *SMS PHISHING DATASET FOR MACHINE LEARNING AND PATTERN RECOGNITION*. Mendeley Data, version 1. DOI [10.17632/f45bkkt8pr.1](https://doi.org/10.17632/f45bkkt8pr.1).

- Original dataset: https://data.mendeley.com/datasets/f45bkkt8pr/1
- Source license: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
- Copyright notice: © Sandhya Mishra and Dr. Devpriya Soni, 2022. The original authors also credit Tiago A. Almeida and Dr. Gunikhan Sonowal.
- License catalog corroboration: https://datasetcatalog.nlm.nih.gov/dataset?q=0001449541
- Modifications: selected records, added binary labels and provenance metadata; no message text edits. The creators do not endorse this derivative selection.

The authors describe the source as collected text messages and report OCR conversion of Internet-sourced images. Row-level field provenance is limited to source labels and record indices; no independent confirmation of each message is asserted.

## Selection and evaluation limits

The subset was curated for source-label clarity and ordinary benign content. Generic spam and ambiguous cases were excluded. Exact normalized text matching was checked against the existing private training and historical test files. Related templates may still occur in the training corpus. The subset is English-only, small and selected, therefore not an independent campaign-level or representative production benchmark. It does not demonstrate generalization to Arabic or mixed-language SMS.

`source_record` is the one-based data-record number in the source CSV, excluding its header. `public_test_manifest.json` records the original CSV and subset SHA-256 hashes. Source classification maps ham to 0 and smishing to 1.

**Warning:** the source texts include untrusted links, contact numbers, and related details as originally collected. Do not visit or contact them. CC BY 4.0 covers the dataset's reuse terms but may not clear third-party privacy rights; review externally distributable records before committing.

Only the selected evaluation subset is included. The historical training and evaluation corpus remains private, and `AUDIT_README.md` documents that prior audit. Never use the public subset for model fitting or threshold selection.
