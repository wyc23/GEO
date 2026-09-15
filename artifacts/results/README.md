# Versioned Experiment Results

This directory contains the complete JSONL outputs needed to reproduce the
consolidated findings in
[`CURRENT_GEO_EXPERIMENT_REPORT.md`](../../CURRENT_GEO_EXPERIMENT_REPORT.md).
They are compressed with Zstandard because the uncompressed official campaign
exceeds GitHub's per-file size limit.

Run the following command from the repository root to restore the JSONL files:

```bash
./restore_archived_results.sh
```

The script writes each result to the repository root and validates its
uncompressed SHA-256 checksum. It requires the `zstd` command-line tool.

| Archive | Rows | Status | Uncompressed SHA-256 |
|---|---:|---|---|
| `original_prompt_qwen38u_official1000.jsonl.zst` | 1000 | complete, 1000 ok | `6667abb0badfc3178ba88885a1c7f4834f438d5ff828ab3e399d8355f6bdf1d7` |
| `original_prompt_qwen38u_b2b_vendor.jsonl.zst` | 105 | complete, 105 ok | `44c1f3dd916b3c85dc7d9f3cce2c0a5a4e5ab12dbf94880db2b97cce1c48d257` |
| `original_prompt_qwen38u_b2c_vendor.jsonl.zst` | 120 | partial, lines 32/47/48 not run | `ccd7dd9912a50afb4496f1d718acfbad0e302cea3fa0b1afe0b7f42269cb4085` |
| `official_geo_qwen36_first50_diagnostics.jsonl.zst` | 50 | complete, 50 ok | `c19cda1902e5ea3bed70286d80a50f632127aa958e1de11fac9d3852942390a3` |
| `official_geo_refined_qwen36_first50_diagnostics.jsonl.zst` | 50 | complete, 50 ok | `3243eed926fe510f83580afa4a8521c3df58fbb9a50771a0cfe7c6898ca464d2` |
| `official_geo_qwen36_positive_control.jsonl.zst` | 25 | complete, 25 ok | `fee9be88f37f33cb9161768d36ce9b267fb9f3c7d467929ef7774caba66902bf` |

`SHA256SUMS` records checksums for the restored files. The compressed archives
were also verified with `zstd -t` before commit.
