<div align="center">

# SmishFusion

**Evidence-driven Arabic–English smishing detection**

Independent cybersecurity research and engineering | Designed and developed by **Ahmed Almutairi**

[![Tests](https://github.com/Ahmadmb1/SmishFusion/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Ahmadmb1/SmishFusion/actions/workflows/tests.yml)

[Architecture](ARCHITECTURE.md) · [Model card](MODEL_CARD.md) · [Security](SECURITY.md) · [Evaluation data](data/README.md) · [Usage permissions](LICENSE)

</div>

SmishFusion is a modular SMS phishing detection framework built to address multilingual deception, inconsistent text formatting, missing links, impersonation, and the risk of incorrectly flagging legitimate messages. It combines a lightweight intent-aware classifier with independent identity, language, URL, and threat-reputation analysis. Each result includes a structured evidence record and an explicit decision reason.

![SmishFusion architecture](assets/architecture.png)

## What makes SmishFusion different?

- **Intent-aware classification:** word and character TF-IDF features and six intent features are combined in a balanced LinearSVC.
- **Multilingual analysis:** Arabic normalization, Arabizi decoding, Saudi dialect markers, mixed-script and Unicode diagnostic indicators.
- **URL intelligence:** URL extraction, structural checks, entity and domain matching, and optional Google Safe Browsing and OpenPhish reputation checks.
- **Explicit decision policy:** confirmed malicious URLs override the text score; otherwise the fixed 0.50 threshold governs the text decision. Diagnostic signals do not silently change the classification.
- **Independent components:** configurable checks, shared per-message processing, and a structured evidence record without assuming a claimed sender identity is authenticated.
- **Reproducible evaluation:** a preserved model hash, offline tests, aggregate metrics, and a licensed source-attributed test subset.

## Engineering contributions

SmishFusion is an **individual project** designed and developed by Ahmed Almutairi. In parallel, he worked with colleagues on the KAUST group capstone, *Robust Arabic-English Smishing Detection*. Selected ideas and technical components from his independent SmishFusion work were incorporated into that separate collaborative project. This repository documents SmishFusion, not ownership of the group capstone.

| Engineering challenge | Design decision |
|---|---|
| Mixed Arabic and English messages | Combine character and word features; retain Arabic, English, digits and URL context. |
| Social engineering without a link | Add intent features that recognize sensitive requests, action, caution and routine notices. |
| Malicious URL with benign-looking text | Allow independently confirmed URL reputation to override the classifier. |
| Legitimate notices wrongly classified as fraud | Use a fixed decision policy and track false positive rate explicitly. |
| Text obfuscation and look-alike characters | Inspect Unicode and Arabizi while keeping experimental normalization diagnostic-only. |
| Uncertain sender and domain relationships | Report identity claims and registry matches as evidence, not proof of authenticity. |

## Evaluation

**Historic offline evaluation · 4,234 reused, label-screened messages**

| Model | Accuracy | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|
| **SmishFusion IntentSVM** | **98.80%** | **98.10%** | **98.66%** | **98.38%** | **1.12%** |

IntentSVM was evaluated using offline text-only inference at threshold 0.50 after training on 84,976 historical records. The historical test set is reused, not a fresh independent test; the label audit is provisional. The results do not establish production throughput or the contribution of any individual component.

**Supplementary source-licensed test · 48 real English SMS records**

The additional test uses 24 source-labeled ham and 24 smishing messages from Mishra and Soni's CC BY 4.0 dataset. Text is preserved as published. Selected cases do not exactly match normalized text in the private training or historical test set. IntentSVM classified all 48 selected records correctly. This is a small, manually screened English-only subset, with possible campaign overlap; it is not evidence of 100% generalization or a bilingual benchmark. No synthetic or translated messages are included.

See [model card](MODEL_CARD.md), [historical evaluation](results/reproduction_manifest.json), [supplementary test results](results/public_test_metrics.json), and [source attribution and test limitations](data/README.md).

## Quick start

Requirements: Python 3.13 (original project environment), pinned dependencies.

```bash
python -m pip install -r requirements.txt
python SmishFusion.py
```

The repository includes the original trained IntentSVM model, ready for local inference without retraining. Training is optional and requires your own authorized training data; additional fitted artifacts and private training data are excluded from Git.

```bash
python train_intent_svm.py --train data/my_train.csv --out runs/experiment
python SmishFusion.py --model runs/experiment/intent_SVM.joblib
```

For a demonstration using two source-licensed records (no real-network requests):

```bash
python examples/demo.py
```


## Tests and evaluation

```bash
python -m unittest discover -s tests -v
python benchmarks/evaluate.py
```

There are 56 functional tests: 44 original model-integrated regression tests and 12 model-independent checks. All 56 passed offline with the included original model. GitHub Actions is configured to verify the presence of the reference model and run the full offline suite. The GitHub Actions CI workflow completed successfully on the main branch. [View the workflow results](https://github.com/Ahmadmb1/SmishFusion/actions/workflows/tests.yml).

The original trained model can be evaluated against a separately authorized historical test file:

```bash
python benchmarks/evaluate.py --data data/my_test.csv --output runs/historical_metrics.json
```

The public subset is test-only; do not fit or tune the model using it.

## Repository structure

| Path | Purpose |
|---|---|
| `SmishFusion.py` | Command-line entry point and analysis orchestration |
| `modules/` | Extraction, diagnostics, identity, URL intelligence, reputation and decisions |
| `engine/` | IntentSVM inference and reproducible pipeline construction |
| `config/` · `knowledge_base/` | Independent controls and pilot entity registry |
| `data/` | Licensed evaluation subset, provenance and historical audit |
| `benchmarks/` · `results/` | Offline IntentSVM evaluation and aggregate evidence |
| `examples/` · `assets/` | Demonstration and architecture diagram |
| `tests/` · `.github/workflows/` | Regression suite and continuous integration configuration |

## Responsible use

This is a working research prototype, not a certified production blocking system. The score is not a calibrated probability. The public test records are untrusted; do not follow links or contact numbers in them. Online reputation mode may transmit selected complete URLs to external services, so use it only with authorization. No raw private training or historical test corpus is included. The included model retains its original fitted vocabulary. Only load trusted model artifacts, and independently review dataset permissions and privacy before redistributing data.

## Usage permissions

Copyright © 2026 Ahmed Almutairi. All rights reserved. The project is available for inspection and unmodified, non-commercial evaluation only under the [limited evaluation permission](LICENSE). This is not an open-source license. Third-party dataset licensing is recorded separately in [data/README.md](data/README.md).
