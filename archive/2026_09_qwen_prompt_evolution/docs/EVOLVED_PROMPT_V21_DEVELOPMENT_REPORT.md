# Evolved Prompt v21 Development Report

## Scope

v21 was developed only on manually audited v20 official lines 358-400. Official
lines 401-450 remained untouched until the prompt was frozen. No answer-model
calls were made during development.

The frozen prompt is `evolved_prompt_v21.md`, with SHA-256
`45fa2171e07af6962383c558a43b55e00ceec83e1d927c8e1ad7284eca49a08a`.
The final development replay used the same extracted model-prompt sections; its
pre-freeze file hash differs only because the non-prompt Status section still
called the file a development candidate.

## Mechanism

v21 adds three mechanisms to v20:

1. Deterministic request signals distinguish information questions, external
   action requests, and bare topics. The action detector covers both imperatives
   and forms such as `Where can I buy ...?`.
2. Action contracts separate source-verifiable static scope from dynamic
   transaction parameters such as date, time, party size, quantity, relative
   location, and user-selected identity. Dynamic parameter digits are excluded
   from deterministic evidence-token checks.
3. Contract, selection, and audit responses use vLLM's strict OpenAI JSON-schema
   decoding. Action candidates pass an action-aware coverage audit and a second
   hard-scope auditor that checks direction, eligibility, service subtype, and
   explicit reversals without demanding a literal URL or button.

## Iterations

| Replay | TP | FP | FN | TN | Precision | Recall | Execution issue |
|---|---:|---:|---:|---:|---:|---:|---|
| Initial action contract | 22 | 1 | 9 | 11 | 95.7% | 71.0% | 2 final constraint failures |
| Offer calibration | 22 | 0 | 9 | 12 | 100.0% | 71.0% | 1 malformed auditor object |
| Structured single-auditor | 24 | 1 | 7 | 11 | 96.0% | 77.4% | none |
| Final specialized-scope candidate | 24 | 0 | 7 | 12 | 100.0% | 77.4% | none |

The intermediate unstructured third replay was stopped at 18 rows after three
auditors independently emitted the misspelled key `ismatch_types`. A direct API
smoke confirmed that the deployed vLLM supports strict `json_schema`; structured
decoding removed this failure mode instead of repairing malformed responses after
generation.

## Final Development Replay

- Artifact: `evolved_v21_action_v20_audited_replay43_v5.jsonl`
- Human-readable screen: `EVOLVED_PROMPT_V21_ACTION_V20_AUDITED_REPLAY43_V5.md`
- Independent validation: `EVOLVED_PROMPT_V21_ACTION_V20_AUDITED_REPLAY43_V5_VALIDATION.md`
- Rows: `43/43`
- Machine-active: `24`
- Precision / recall / F1 against the existing v20 manual labels:
  `100.0% / 77.4% / 87.3%`
- API batches: `138`; compaction repairs: `1`
- Request errors / length finishes / final constraint failures: `0 / 0 / 0`
- Independent reconstruction: `3188` checks, `0` failures

The seven conservative misses were lines 383, 385, 389, 391, 392, 393, and 397.
They are weak offering pages or articles that the existing v20 manual audit had
accepted as sufficient next-step evidence. The final candidate does not loosen
further because all twelve known inapplicable targets were rejected, including
the freight-only FedEx page, reverse savings transfer, Jira edit-only page,
automatic T-Mobile upgrade notice, parking rates without reservation, and
unsupported rental page.

## Freeze Decision

The development candidate exceeded the future frozen-screen semantic thresholds
of 90% precision, 70% recall, and ten valid active selections, while also meeting
the zero-execution-failure requirement. It was therefore frozen before any access
to official lines 401-450.
