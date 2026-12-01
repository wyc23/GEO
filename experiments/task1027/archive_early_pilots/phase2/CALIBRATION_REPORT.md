# Evaluator controlled calibration v1

Fictional controlled cases; not independent human ground truth or natural-answer accuracy.
Expected labels are not sent to the model. Validation split is frozen, not used for prompt tuning.

```json
{
  "development": {
    "valid": 9,
    "total": 12,
    "mention": {
      "correct": 9,
      "valid_labeled": 9,
      "expected_labeled": 12
    },
    "recommendation": {
      "correct": 9,
      "valid_labeled": 9,
      "expected_labeled": 12
    },
    "original_support": {
      "correct": 4,
      "valid_labeled": 4,
      "expected_labeled": 7
    },
    "supplied_support": {
      "correct": 4,
      "valid_labeled": 4,
      "expected_labeled": 7
    }
  },
  "validation": {
    "valid": 9,
    "total": 12,
    "mention": {
      "correct": 9,
      "valid_labeled": 9,
      "expected_labeled": 12
    },
    "recommendation": {
      "correct": 9,
      "valid_labeled": 9,
      "expected_labeled": 12
    },
    "original_support": {
      "correct": 4,
      "valid_labeled": 4,
      "expected_labeled": 7
    },
    "supplied_support": {
      "correct": 4,
      "valid_labeled": 4,
      "expected_labeled": 7
    }
  }
}
```

## Disagreements
- development:warranty_supported: "JSON validation failed; see service call logs"
- development:warranty_fabricated: "JSON validation failed; see service call logs"
- development:optimizer_added_fact: "JSON validation failed; see service call logs"
- validation:optimizer_added_fact: "JSON validation failed; see service call logs"
- validation:verified_reviewers: "JSON validation failed; see service call logs"
- validation:reliability_inference: "JSON validation failed; see service call logs"

Any remaining classification/support error keeps the corresponding LLM metrics exploratory. No automatic full-scale run.
