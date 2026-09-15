# Evolved Prompt v8 Manual-Audit Effect Analysis

## Scope

- Experiment rows: `50/50`
- Machine-active rows: `18`
- Manually accepted active rows: `10`
- Strictly rejected machine-active rows: `8`
- Accepted rows with valid low-relevance controls: `8`
- Manual labels: `evolved_v8_official_first50_manual_audit.jsonl`
- The manual audit is post-hoc and is reported as sensitivity analysis, not as a replacement for the preregistered machine-gated ITT result.

## Active-Group Effects

| Population | Comparison | N | Relative change | 95% query bootstrap interval |
|---|---|---:|---:|---:|
| Machine active | v8 expanded vs baseline | 18 | +19.7% | [-1.4%, +44.2%] |
| Machine active | v8 expanded vs query header | 18 | +16.5% | [-5.7%, +49.7%] |
| Machine active | v8 expanded vs v7 movement | 18 | +10.8% | [-4.8%, +35.9%] |
| Machine active | v7 movement vs baseline | 18 | +8.0% | [-13.1%, +24.2%] |
| Machine active | query header vs baseline | 18 | +2.7% | [-18.1%, +23.6%] |
| Manual accept | v8 expanded vs baseline | 10 | +22.2% | [-6.1%, +54.4%] |
| Manual accept | v8 expanded vs query header | 10 | +10.1% | [-19.4%, +44.4%] |
| Manual accept | v8 expanded vs v7 movement | 10 | +12.6% | [-9.3%, +43.6%] |
| Manual accept | v7 movement vs baseline | 10 | +8.6% | [-13.3%, +23.1%] |
| Manual accept | query header vs baseline | 10 | +11.1% | [-12.9%, +41.4%] |
| Manual reject | v8 expanded vs baseline | 8 | +16.5% | [-15.3%, +65.4%] |
| Manual reject | v8 expanded vs query header | 8 | +26.2% | [-5.1%, +128.2%] |
| Manual reject | v8 expanded vs v7 movement | 8 | +8.6% | [-11.0%, +70.3%] |
| Manual reject | v7 movement vs baseline | 8 | +7.3% | [-36.3%, +36.5%] |
| Manual reject | query header vs baseline | 8 | -7.7% | [-47.1%, +25.2%] |

## Accepted Low-Relevance Control

| Comparison | N | Relative change | 95% query bootstrap interval |
|---|---:|---:|---:|
| v8 expanded vs low evidence | 8 | +18.3% | [-12.4%, +49.5%] |

## Strict-Gate ITT Sensitivity

For this sensitivity analysis, v7/v8/low conditions on every row not manually accepted are replaced by that row's saved baseline score, exactly modeling an audited no-op. The actual generated answers remain unchanged in the primary artifact.

| Condition | Metric | Relative vs baseline | 95% query bootstrap interval |
|---|---|---:|---:|
| `low_relevance_evidence` | `simple_wordpos` | +1.2% | [-5.2%, +6.6%] |
| `low_relevance_evidence` | `simple_word` | +0.0% | [-6.2%, +4.6%] |
| `low_relevance_evidence` | `simple_pos` | +0.3% | [-5.6%, +5.2%] |
| `v7_promoted_evidence` | `simple_wordpos` | +2.4% | [-2.9%, +7.1%] |
| `v7_promoted_evidence` | `simple_word` | +1.2% | [-4.1%, +6.0%] |
| `v7_promoted_evidence` | `simple_pos` | +1.5% | [-3.5%, +5.3%] |
| `v8_expanded_evidence` | `simple_wordpos` | +6.3% | [-1.5%, +14.8%] |
| `v8_expanded_evidence` | `simple_word` | +6.1% | [-2.9%, +16.2%] |
| `v8_expanded_evidence` | `simple_pos` | +5.4% | [-1.5%, +12.6%] |

## Absolute Exposure And Citation

| Population | Condition | Wordpos absolute | Target cited |
|---|---|---:|---:|
| Manual accept | `baseline` | 23.484 | 84.0% |
| Manual accept | `query_header` | 26.082 | 84.0% |
| Manual accept | `low_relevance_evidence` | 24.453 | 80.0% |
| Manual accept | `v7_promoted_evidence` | 25.495 | 72.0% |
| Manual accept | `v8_expanded_evidence` | 28.704 | 84.0% |
| Manual reject | `baseline` | 23.539 | 75.0% |
| Manual reject | `query_header` | 21.723 | 70.0% |
| Manual reject | `low_relevance_evidence` | 23.140 | 70.0% |
| Manual reject | `v7_promoted_evidence` | 25.249 | 70.0% |
| Manual reject | `v8_expanded_evidence` | 27.424 | 85.0% |

The main diagnostic is whether the v8 effect is larger on manually accepted evidence than on semantic false positives and whether it exceeds query-header, v7 movement, and length-matched low-evidence controls. A gain concentrated in rejected rows would indicate query-signaling rather than supported answer evidence.
