# Evaluator controlled calibration v1

Fictional controlled cases; not independent human ground truth or natural-answer accuracy.
Expected labels are not sent to the model.
All cases are seen regression checks, NOT holdout validation.

```json
{
  "development": {
    "valid": 12,
    "total": 12,
    "mention": {
      "correct": 12,
      "valid_labeled": 12,
      "expected_labeled": 12
    },
    "recommendation": {
      "correct": 12,
      "valid_labeled": 12,
      "expected_labeled": 12
    },
    "original_support": {
      "correct": 7,
      "valid_labeled": 7,
      "expected_labeled": 7
    },
    "supplied_support": {
      "correct": 7,
      "valid_labeled": 7,
      "expected_labeled": 7
    }
  },
  "validation": {
    "valid": 12,
    "total": 12,
    "mention": {
      "correct": 12,
      "valid_labeled": 12,
      "expected_labeled": 12
    },
    "recommendation": {
      "correct": 12,
      "valid_labeled": 12,
      "expected_labeled": 12
    },
    "original_support": {
      "correct": 7,
      "valid_labeled": 7,
      "expected_labeled": 7
    },
    "supplied_support": {
      "correct": 7,
      "valid_labeled": 7,
      "expected_labeled": 7
    }
  }
}
```

## Disagreements

Any remaining classification/support error keeps the corresponding LLM metrics exploratory. No automatic full-scale run.
