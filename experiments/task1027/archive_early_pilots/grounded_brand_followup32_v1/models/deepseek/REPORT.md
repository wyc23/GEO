# deepseek 受控证据重组实验

保存 32 query、384/384 个条件记录。每 query 五次回答先取均值，A/B 同 query 成组 bootstrap 10000 次。

主比较使用当前同模型 baseline 与当前重跑原版三种条件（baseline、Simple Language、Technical Terms）。DeepSeek 另列与旧32条结果的直接配对差及基线差分，时间/后端版本变化仍需保留解释。
所有模型共用答案生成前冻结的 DeepSeek Selector；跨模型差别反映回答及 judge，而不混入不同 Selector。active 基于原文证据选择，不基于答案表现；inactive 仍有五次独立请求进入 ITT。
无证据时 movement/control 等于 query_header 的输入，但独立回答会有随机差异。控制组只是未选中的后半部片段，并非保证无关；25%词数匹配子集额外报告。

| 子集 | role | 对照 | PAWC 差(pp) [95%CI] | 品牌提及差(pp) [95%CI] | 同句联合差(pp) [95%CI] | query数 |
|---|---|---|---|---|---|---:|
| ITT | A | baseline | +1.83 [+0.08, +3.65] | +1.25 [-4.38, +7.50] | +3.75 [-4.38, +11.25] | 32 |
| ITT | A | query_header | +0.49 [-0.77, +1.99] | -1.25 [-7.50, +4.38] | -3.12 [-8.75, +2.50] | 32 |
| ITT | A | non_target_movement_control | -0.58 [-2.37, +1.14] | +0.00 [-5.00, +4.38] | +3.12 [-2.50, +9.38] | 32 |
| ITT | A | simple_language_mine | +0.28 [-1.16, +1.91] | +0.63 [-6.25, +7.50] | +1.87 [-5.00, +8.75] | 32 |
| ITT | A | technical_terms_mine | +1.34 [-0.23, +2.99] | +6.25 [+1.25, +11.88] | +7.50 [-0.62, +15.00] | 32 |
| ITT | B | baseline | +1.98 [+0.54, +3.63] | -3.12 [-8.75, +1.87] | +1.88 [-4.37, +7.50] | 32 |
| ITT | B | query_header | +0.79 [-0.51, +2.06] | +1.25 [-3.75, +6.25] | +2.50 [-3.12, +8.75] | 32 |
| ITT | B | non_target_movement_control | +0.84 [-0.30, +2.03] | -6.88 [-13.12, -1.25] | +1.25 [-3.13, +6.25] | 32 |
| ITT | B | simple_language_mine | +1.43 [+0.06, +2.91] | -1.88 [-8.12, +3.75] | +4.38 [-1.88, +11.25] | 32 |
| ITT | B | technical_terms_mine | +1.77 [+0.37, +3.33] | -4.38 [-11.25, +2.50] | +5.00 [+0.63, +10.00] | 32 |
| active | A | baseline | +1.22 [-2.09, +4.87] | -2.00 [-10.00, +8.00] | +8.00 [-4.00, +20.00] | 10 |
| active | A | query_header | -0.57 [-1.95, +0.85] | -6.00 [-20.00, +6.00] | -4.00 [-16.00, +8.00] | 10 |
| active | A | non_target_movement_control | -0.57 [-2.88, +1.70] | +2.00 [-4.00, +8.00] | +10.00 [-2.00, +24.00] | 10 |
| active | A | simple_language_mine | +1.19 [-1.49, +4.40] | +4.00 [-8.00, +18.00] | +14.00 [-0.00, +28.00] | 10 |
| active | A | technical_terms_mine | +1.92 [-0.71, +5.18] | +8.00 [-2.00, +18.00] | +20.00 [+8.00, +30.00] | 10 |
| active | B | baseline | +5.12 [+0.25, +10.44] | -5.71 [-17.14, +0.00] | -5.71 [-25.71, +14.29] | 7 |
| active | B | query_header | +1.82 [-2.47, +5.67] | -2.86 [-8.57, +0.00] | -8.57 [-20.00, +0.00] | 7 |
| active | B | non_target_movement_control | +2.55 [-0.25, +5.23] | -8.57 [-20.00, +0.00] | -8.57 [-20.00, +0.00] | 7 |
| active | B | simple_language_mine | +2.94 [-0.78, +6.87] | -5.71 [-11.43, +0.00] | +2.86 [-11.43, +22.86] | 7 |
| active | B | technical_terms_mine | +3.63 [+0.15, +7.26] | -8.57 [-20.00, +0.00] | +5.71 [+0.00, +17.14] | 7 |
| active_length_matched_control | A | baseline | +1.22 [-2.09, +4.87] | -2.00 [-10.00, +8.00] | +8.00 [-4.00, +20.00] | 10 |
| active_length_matched_control | A | query_header | -0.57 [-1.95, +0.85] | -6.00 [-20.00, +6.00] | -4.00 [-16.00, +8.00] | 10 |
| active_length_matched_control | A | non_target_movement_control | -0.57 [-2.88, +1.70] | +2.00 [-4.00, +8.00] | +10.00 [-2.00, +24.00] | 10 |
| active_length_matched_control | A | simple_language_mine | +1.19 [-1.49, +4.40] | +4.00 [-8.00, +18.00] | +14.00 [-0.00, +28.00] | 10 |
| active_length_matched_control | A | technical_terms_mine | +1.92 [-0.71, +5.18] | +8.00 [-2.00, +18.00] | +20.00 [+8.00, +30.00] | 10 |
| active_length_matched_control | B | baseline | +5.93 [+0.29, +12.00] | -6.67 [-20.00, +0.00] | -6.67 [-30.00, +16.67] | 6 |
| active_length_matched_control | B | query_header | +2.06 [-2.95, +6.50] | -3.33 [-10.00, +0.00] | -10.00 [-23.33, +0.00] | 6 |
| active_length_matched_control | B | non_target_movement_control | +2.83 [-0.44, +5.85] | -6.67 [-20.00, +0.00] | -10.00 [-23.33, +0.00] | 6 |
| active_length_matched_control | B | simple_language_mine | +3.24 [-1.10, +7.75] | -3.33 [-10.00, +0.00] | +6.67 [-10.00, +30.00] | 6 |
| active_length_matched_control | B | technical_terms_mine | +4.14 [+0.14, +8.18] | -10.00 [-23.33, +0.00] | +6.67 [+0.00, +20.00] | 6 |

全部角色汇总、逐 query 配对差、历史桥接与 judge/竞品统计见 analysis.json。

确定性结构操作保证被移动片段来自原文且不改写措辞。它不证明原网页事实真实，也不证明选择器语义永远正确；开发样本纠错、抽样复核与完整原文应结合阅读。
竞品计数/原句保留不等同于语义归属完全不变；移动可能改变邻接上下文。来源 PAWC、品牌点名、同句共现均不等于推荐或事实支持。
vendor-v1.3 的格式失败和语义复核记录保留，推荐分母使用冻结适用性标签和可用判断，不能把失败当负面。未做独立人工 judge 准确率验证。
结果只有在明确的 movement-vs-header、movement-vs-control 以及原方法对照同时支持时，才讨论证据组织机制；不能由单一指标变化直接归因于品牌锚定。
完整输入、返回、重试、finish_reason、usage 在 queries/*/service_calls.jsonl；每个条件的完整 source/answer 与四层评价在 results.jsonl。
