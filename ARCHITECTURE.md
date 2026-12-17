# Architecture

SmishFusion uses a modular evidence-first pipeline. Extraction, text inference, identity analysis and reputation provide distinct results. Only the policy in `modules/decision.py` controls the binary classification.

![SmishFusion architecture](assets/architecture.png)

## Data flow and boundaries

| Component | Responsibility | Effect on final label |
|---|---|---|
| Extraction | Identify message text, optional sender, URLs and structured fields | Evidence only |
| Unicode and language | Inspect scripts, format controls, dialect markers and Arabizi tokens | Diagnostic |
| Sender and domain | Match claims against a small configurable entity registry | Diagnostic; informs reputation routing |
| URL structure | Identify potentially relevant structural characteristics | Diagnostic |
| URL reputation | Optional Google Safe Browsing and OpenPhish checks | Confirmed malicious result overrides text classifier |
| IntentSVM | Word/character TF-IDF with six intent features and LinearSVC | Fixed threshold of 0.50 |
| Decision | Combine confirmed malicious URL evidence with classifier output | Final classification and reason |

The online reputation path is optional. A local registry match is not proof of safety. Sender claims do not authenticate a sender. An unknown or disabled reputation provider is not represented as a known-clean result. A confirmed malicious URL can bypass classifier work.

## Decision behavior

```mermaid
flowchart TD
    A[Analysis evidence] --> B{Confirmed malicious URL?}
    B -->|Yes| C[FRAUD: reputation override]
    B -->|No| D{Classifier score available?}
    D -->|No| E[UNAVAILABLE]
    D -->|Yes| F{Score at least 0.50?}
    F -->|Yes| G[FRAUD]
    F -->|No| H[NOT_FLAGGED]
```

The score is a transformed margin, not a calibrated probability. NOT_FLAGGED does not establish legitimacy.

## Engineering considerations

- Separate diagnostic toggles in `config/modules.json` enable independent tests and future research.
- Shared processing is scoped to a single analysis, preventing repeated normalization work without a global mutable cache.
- Registry matching checks explicit known hosts; a matching host does not verify the sender or prove the link is safe.
- Preserve raw spans for URL parsing; normalization preview does not replace the production classifier input.
- The legacy internal module names are preserved for compatibility with the existing joblib artifact.
- Behavioral analysis and service-policy extensions are not implemented research features; Unicode indicators are intentionally limited.

## Privacy and deployment boundary

Offline mode sends nothing to reputation providers. Online mode may transmit full URLs; credentials in URL userinfo are withheld, but URLs may contain other sensitive tokens. Review inputs and permissions before enabling it. Keep private training data and additional fitted artifacts outside the Git repository. The reviewed implementation is a research prototype, not a production enforcement guarantee.
