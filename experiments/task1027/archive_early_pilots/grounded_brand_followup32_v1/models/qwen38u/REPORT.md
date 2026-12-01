# qwen38u 受控证据重组实验

保存 32 query、384/384 个条件记录。每 query 五次回答先取均值，A/B 同 query 成组 bootstrap 10000 次。

主比较使用当前同模型 baseline 与当前重跑原版三种条件（baseline、Simple Language、Technical Terms）。DeepSeek 另列与旧32条结果的直接配对差及基线差分，时间/后端版本变化仍需保留解释。
所有模型共用答案生成前冻结的 DeepSeek Selector；跨模型差别反映回答及 judge，而不混入不同 Selector。active 基于原文证据选择，不基于答案表现；inactive 仍有五次独立请求进入 ITT。
无证据时 movement/control 等于 query_header 的输入，但独立回答会有随机差异。控制组只是未选中的后半部片段，并非保证无关；25%词数匹配子集额外报告。

| 子集 | role | 对照 | PAWC 差(pp) [95%CI] | 品牌提及差(pp) [95%CI] | 同句联合差(pp) [95%CI] | query数 |
|---|---|---|---|---|---|---:|
| ITT | A | baseline | +2.39 [+1.05, +3.82] | +2.50 [-5.02, +10.00] | +2.50 [-5.62, +11.25] | 32 |
| ITT | A | query_header | +0.96 [-0.07, +2.04] | -4.38 [-10.63, +1.25] | -0.62 [-8.12, +6.25] | 32 |
| ITT | A | non_target_movement_control | +1.12 [-0.09, +2.37] | -1.87 [-10.00, +5.62] | +3.12 [-6.25, +11.88] | 32 |
| ITT | A | simple_language_mine | +3.08 [+1.31, +5.10] | +0.00 [-5.00, +4.38] | +8.75 [+1.25, +17.50] | 32 |
| ITT | A | technical_terms_mine | +2.27 [+0.63, +3.99] | +2.50 [-2.50, +7.50] | +6.88 [+0.00, +14.38] | 32 |
| ITT | B | baseline | +0.71 [-0.10, +1.53] | -1.25 [-6.88, +5.00] | -0.00 [-5.00, +5.62] | 32 |
| ITT | B | query_header | -0.37 [-1.81, +0.98] | -0.63 [-5.63, +4.38] | +0.00 [-5.62, +5.62] | 32 |
| ITT | B | non_target_movement_control | -0.33 [-0.98, +0.33] | -1.88 [-6.88, +3.13] | -3.12 [-6.88, -0.00] | 32 |
| ITT | B | simple_language_mine | +0.05 [-0.75, +0.83] | -3.75 [-8.12, +0.62] | -0.63 [-4.38, +3.75] | 32 |
| ITT | B | technical_terms_mine | +0.42 [-0.57, +1.37] | -5.00 [-10.62, +0.02] | -1.88 [-9.38, +4.38] | 32 |
| active | A | baseline | +1.52 [+0.06, +3.18] | +18.00 [+6.00, +32.00] | +10.00 [-6.00, +30.00] | 10 |
| active | A | query_header | +1.84 [+0.37, +3.78] | +2.00 [-4.00, +8.00] | +2.00 [-6.00, +10.00] | 10 |
| active | A | non_target_movement_control | +1.71 [+0.10, +3.65] | +10.00 [+0.00, +22.05] | +14.00 [+0.00, +30.00] | 10 |
| active | A | simple_language_mine | +1.76 [+0.25, +3.39] | +8.00 [+2.00, +14.00] | +18.00 [+0.00, +38.00] | 10 |
| active | A | technical_terms_mine | +0.53 [-1.58, +2.38] | +10.00 [+2.00, +18.00] | +12.00 [-2.00, +28.00] | 10 |
| active | B | baseline | +1.02 [-0.61, +3.04] | +0.00 [+0.00, +0.00] | -5.71 [-17.14, +0.00] | 7 |
| active | B | query_header | -1.78 [-4.89, +0.79] | +0.00 [+0.00, +0.00] | -5.71 [-17.14, +0.00] | 7 |
| active | B | non_target_movement_control | -0.32 [-1.52, +1.01] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 7 |
| active | B | simple_language_mine | +1.60 [+0.05, +3.17] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 7 |
| active | B | technical_terms_mine | +1.79 [-0.01, +3.78] | +0.00 [+0.00, +0.00] | +5.71 [+0.00, +17.14] | 7 |
| active_length_matched_control | A | baseline | +1.52 [+0.06, +3.18] | +18.00 [+6.00, +32.00] | +10.00 [-6.00, +30.00] | 10 |
| active_length_matched_control | A | query_header | +1.84 [+0.37, +3.78] | +2.00 [-4.00, +8.00] | +2.00 [-6.00, +10.00] | 10 |
| active_length_matched_control | A | non_target_movement_control | +1.71 [+0.10, +3.65] | +10.00 [+0.00, +22.05] | +14.00 [+0.00, +30.00] | 10 |
| active_length_matched_control | A | simple_language_mine | +1.76 [+0.25, +3.39] | +8.00 [+2.00, +14.00] | +18.00 [+0.00, +38.00] | 10 |
| active_length_matched_control | A | technical_terms_mine | +0.53 [-1.58, +2.38] | +10.00 [+2.00, +18.00] | +12.00 [-2.00, +28.00] | 10 |
| active_length_matched_control | B | baseline | +1.15 [-0.70, +3.48] | +0.00 [+0.00, +0.00] | -6.67 [-20.00, +0.00] | 6 |
| active_length_matched_control | B | query_header | -1.87 [-5.40, +1.17] | +0.00 [+0.00, +0.00] | -6.67 [-20.00, +0.00] | 6 |
| active_length_matched_control | B | non_target_movement_control | -0.22 [-1.65, +1.32] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 6 |
| active_length_matched_control | B | simple_language_mine | +1.76 [-0.09, +3.49] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | 6 |
| active_length_matched_control | B | technical_terms_mine | +2.05 [-0.01, +4.19] | +0.00 [+0.00, +0.00] | +6.67 [+0.00, +20.00] | 6 |

全部角色汇总、逐 query 配对差、历史桥接与 judge/竞品统计见 analysis.json。

确定性结构操作保证被移动片段来自原文且不改写措辞。它不证明原网页事实真实，也不证明选择器语义永远正确；开发样本纠错、抽样复核与完整原文应结合阅读。
竞品计数/原句保留不等同于语义归属完全不变；移动可能改变邻接上下文。来源 PAWC、品牌点名、同句共现均不等于推荐或事实支持。
vendor-v1.3 的格式失败和语义复核记录保留，推荐分母使用冻结适用性标签和可用判断，不能把失败当负面。未做独立人工 judge 准确率验证。
结果只有在明确的 movement-vs-header、movement-vs-control 以及原方法对照同时支持时，才讨论证据组织机制；不能由单一指标变化直接归因于品牌锚定。
完整输入、返回、重试、finish_reason、usage 在 queries/*/service_calls.jsonl；每个条件的完整 source/answer 与四层评价在 results.jsonl。
