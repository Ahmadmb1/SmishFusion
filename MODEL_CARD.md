# Model card — IntentSVM

**Author and maintainer:** Ahmed Almutairi  
**Project:** SmishFusion  
**Purpose:** text-based smishing detection for analyst review, with optional independent URL reputation.

## Model details

- Balanced LinearSVC with random seed 42 and fixed threshold 0.50.
- Word TF-IDF: 1–2 grams, up to 20,000 features.
- Character TF-IDF: 2–5 grams, up to 40,000 features.
- Six intent features: sensitive information; action; caution; sensitive action without caution; sensitive caution; routine notice.
- The score is a transformed margin, not a calibrated probability. No automatic threshold tuning or online learning.
- Reference artifact: `engine/models/intent_SVM.joblib`. The original artifact is unchanged; see its hash in `results/review_tests.json`.

## Historical evaluation

Training distribution: 84,976 records (46,845 negative, 38,131 positive). Historical reused test: 4,234 records (2,667 negative, 1,567 positive). Labels were source-screened and provisionally audited, not independently verified for every message. Original raw training and historical test messages are not distributed.

| Metric | IntentSVM |
|---|---:|
| Accuracy | 98.80% |
| Precision | 98.10% |
| Recall | 98.66% |
| F1 | 98.38% |
| FPR | 1.12% |

Historical IntentSVM confusion matrix (positive = smishing):

| | Predicted negative | Predicted positive |
|---|---:|---:|
| Actual negative | 2,637 | 30 |
| Actual positive | 21 | 1,546 |

IntentSVM was evaluated offline at threshold 0.50. The results do not quantify the contribution of any single component. Reproduction records are in `results/`.

## Supplementary licensed evaluation

The review includes 48 unmodified source-reported real English messages (24 ham and 24 smishing). IntentSVM correctly classified all 48 at threshold 0.50. The curated subset is not an independent gold standard: exact normalized overlap with historical training and test was excluded, but campaign/template relationships may remain. Small selected English samples do not substantiate a bilingual, adversarial, production, or 100% generalization claim.

## Limitations and next work

- Collect an independently annotated Arabic–English and Saudi-dialect evaluation set with explicit redistribution permission.
- Evaluate code-mixing, realistic obfuscation, link-free deception and legitimate high-risk notices separately.
- Use a fresh locked holdout for any subsequent threshold optimization or model revision.
- Evaluate real-world false positive cost before enforcement. NOT_FLAGGED is not proof of safety.
- The included original fitted vocabulary retains learned text and numeric fragments. Additional fitted artifacts and raw training records are excluded from Git. Review independently collected training data and fitted vocabularies before distributing future models.

No production throughput, live threat-intelligence performance, or certification is asserted.
