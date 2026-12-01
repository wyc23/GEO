# Vendor GEO Experiment Dataset

- Input dataset: `geo_bench_like_b2c.jsonl`
- Input SHA-256: `952c8e2a5dc138896c14d478862c7d993d86c76bb4394f39fad1dbd6469a4dcb`
- Vendor labels: `cleaned_text_only_results_b2c.jsonl`
- Vendor-label SHA-256: `7352bd64b706a43dd87bfccb25664424e555be933f37d19a045a34dd0488363d`
- Input queries: `160`
- Vendor-label rows: `1600`
- Eligible output queries: `123`
- Skipped queries: `37`
- Vendor target seed: `42`

## Source Text Selection

The first nonempty stripped value is selected from the primary field, fallback field, `summary`, and `source`. The selected text is written to `cleaned_text`; no character truncation is applied.

| Selected field | Sources |
|---|---:|
| `cleaned_text` | 1599 |
| `raw_text` | 1 |

## Selected Vendor Target Rank

| Rank | Queries |
|---:|---:|
| 1 | 10 |
| 2 | 9 |
| 3 | 16 |
| 4 | 13 |
| 5 | 11 |
| 6 | 5 |
| 7 | 15 |
| 8 | 13 |
| 9 | 17 |
| 10 | 14 |

## Skips

| Reason | Queries |
|---|---:|
| `no_vendor_linked_source` | 37 |

Skipped original lines:

7 (no_vendor_linked_source), 8 (no_vendor_linked_source), 11 (no_vendor_linked_source), 15 (no_vendor_linked_source), 16 (no_vendor_linked_source), 27 (no_vendor_linked_source), 31 (no_vendor_linked_source), 32 (no_vendor_linked_source), 47 (no_vendor_linked_source), 48 (no_vendor_linked_source), 56 (no_vendor_linked_source), 60 (no_vendor_linked_source), 70 (no_vendor_linked_source), 71 (no_vendor_linked_source), 73 (no_vendor_linked_source), 79 (no_vendor_linked_source), 92 (no_vendor_linked_source), 108 (no_vendor_linked_source), 112 (no_vendor_linked_source), 114 (no_vendor_linked_source), 127 (no_vendor_linked_source), 130 (no_vendor_linked_source), 132 (no_vendor_linked_source), 134 (no_vendor_linked_source), 135 (no_vendor_linked_source), 136 (no_vendor_linked_source), 143 (no_vendor_linked_source), 147 (no_vendor_linked_source), 149 (no_vendor_linked_source), 150 (no_vendor_linked_source), 151 (no_vendor_linked_source), 152 (no_vendor_linked_source), 153 (no_vendor_linked_source), 154 (no_vendor_linked_source), 155 (no_vendor_linked_source), 157 (no_vendor_linked_source), 158 (no_vendor_linked_source)
