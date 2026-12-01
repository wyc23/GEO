# Vendor GEO Experiment Dataset

- Input dataset: `geo_bench_like_b2b.jsonl`
- Input SHA-256: `4101aee4373815094f64839e9315cd0a70bfc18bf1d3ed3e5f73f2db1114105c`
- Vendor labels: `cleaned_text_only_results.jsonl`
- Vendor-label SHA-256: `5fe32a2bcbe8ba1eac625b716d3526fa5cf99841ace519ee035c768bbbd0815c`
- Input queries: `160`
- Vendor-label rows: `1600`
- Eligible output queries: `105`
- Skipped queries: `55`
- Vendor target seed: `42`

## Source Text Selection

The first nonempty stripped value is selected from the primary field, fallback field, `summary`, and `source`. The selected text is written to `cleaned_text`; no character truncation is applied.

| Selected field | Sources |
|---|---:|
| `cleaned_text` | 1594 |
| `raw_text` | 6 |

## Selected Vendor Target Rank

| Rank | Queries |
|---:|---:|
| 1 | 16 |
| 2 | 13 |
| 3 | 15 |
| 4 | 6 |
| 5 | 9 |
| 6 | 11 |
| 7 | 5 |
| 8 | 13 |
| 9 | 9 |
| 10 | 8 |

## Skips

| Reason | Queries |
|---|---:|
| `no_vendor_linked_source` | 55 |

Skipped original lines:

7 (no_vendor_linked_source), 9 (no_vendor_linked_source), 10 (no_vendor_linked_source), 11 (no_vendor_linked_source), 12 (no_vendor_linked_source), 13 (no_vendor_linked_source), 15 (no_vendor_linked_source), 28 (no_vendor_linked_source), 29 (no_vendor_linked_source), 34 (no_vendor_linked_source), 35 (no_vendor_linked_source), 38 (no_vendor_linked_source), 43 (no_vendor_linked_source), 46 (no_vendor_linked_source), 47 (no_vendor_linked_source), 51 (no_vendor_linked_source), 57 (no_vendor_linked_source), 59 (no_vendor_linked_source), 60 (no_vendor_linked_source), 63 (no_vendor_linked_source), 64 (no_vendor_linked_source), 67 (no_vendor_linked_source), 71 (no_vendor_linked_source), 73 (no_vendor_linked_source), 74 (no_vendor_linked_source), 75 (no_vendor_linked_source), 76 (no_vendor_linked_source), 78 (no_vendor_linked_source), 89 (no_vendor_linked_source), 90 (no_vendor_linked_source), 93 (no_vendor_linked_source), 94 (no_vendor_linked_source), 100 (no_vendor_linked_source), 103 (no_vendor_linked_source), 105 (no_vendor_linked_source), 107 (no_vendor_linked_source), 108 (no_vendor_linked_source), 109 (no_vendor_linked_source), 121 (no_vendor_linked_source), 123 (no_vendor_linked_source), 124 (no_vendor_linked_source), 125 (no_vendor_linked_source), 135 (no_vendor_linked_source), 137 (no_vendor_linked_source), 138 (no_vendor_linked_source), 151 (no_vendor_linked_source), 152 (no_vendor_linked_source), 153 (no_vendor_linked_source), 154 (no_vendor_linked_source), 155 (no_vendor_linked_source), 156 (no_vendor_linked_source), 157 (no_vendor_linked_source), 158 (no_vendor_linked_source), 159 (no_vendor_linked_source), 160 (no_vendor_linked_source)
