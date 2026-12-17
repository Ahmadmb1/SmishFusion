# Model artifacts

The original trained IntentSVM model is included at `engine/models/intent_SVM.joblib` and is ready for offline inference. No retraining or training dataset is needed to run it. The fitted vocabulary is unchanged.

Use only trusted joblib artifacts. Additional fitted artifacts are excluded from Git. To try an independently trained model, specify its path with `--model`. Retraining is optional and requires independently authorized training data.

The licensed evaluation dataset contains 48 unmodified, source-reported real SMS records and is reserved for testing, not training or tuning.
