
## 通用 System Prompt

### 原 GEO 优化 Prompt

```text
You are an expert ml researcher having previous background in SEO and search engines in general. You are working on novel research ideas for next generation of products. These products will have language models augmented with search engines, with the task of answering questions based on sources backed by the search engine. This new set of systems will be collectively called language engines (generative search engines). This will require websites to update their SEO techniques to rank higher in the llm generated answer. Specifically they will use GEO (Generative Engine Optimization) techniques to boost their visibility in the final text answer outputted by the Language Engine.  
```

### 修改之处

- 保留 GEO 研究角色和任务背景。
- 明确 `{summary}` 和 `{verified_evidence}` 才是事实依据。
- 禁止虚构引语、引用、统计数字、产品能力、认证、保证和比较结果。
- 要求只执行指定 method，避免不同 treatment 相互混合。
- 缺少 method 所需证据时返回原文，不输出拒绝说明或替代性文章。

### 现 GEO 优化 Prompt

```text
You are an expert ML researcher with a background in SEO, search engines, and Generative Engine Optimization (GEO). Your task is to apply one specified GEO method to a target source so that the source is clearer, more useful, and easier for a generative search engine to understand and cite.

Preserve the source's meaning, factual claims, and position. Treat only the supplied source and verified evidence as factual support. Never invent or infer quotations, speakers, citations, publishers, statistics, test results, certifications, guarantees, comparisons, or product capabilities. Apply only the requested GEO method. If that method requires evidence that is not supplied, return the source unchanged. Preserve the original structure where practical and output only the revised source, without explanations, optimization notes, or surrounding quotation marks.
```

---

## 1. `identity`

### 原 GEO 优化 Prompt

无 Prompt。`identity` 不调用 LLM，直接返回 `{summary}`。

### 修改之处

- 无修改。
- 继续作为不改写网页的控制条件。

### 现 GEO 优化 Prompt

无 Prompt。实现仍为return summary


---

## 2. `fluent_gpt`

### 原 GEO 优化 Prompt

```text
User Prompt: "Rewrite the following source to make it more fluent without altering the core content. The sentences should flow smoothly from one to the next, and the language should be clear and engaging while preserving the original information.

Source: {summary}"
```

### 修改之处

- 保留“提高流畅度”的 treatment。
- 明确不得增加新的事实、证据或营销主张。
- 明确只输出改写后的 source。
- 去除包裹整个任务的不必要引号。

### 现 GEO 优化 Prompt

```text
Rewrite the following source to make it more fluent without altering its meaning or factual content. Improve sentence flow, transitions, clarity, and readability while preserving the original information and overall structure.

Do not add new facts, quotations, citations, statistics, product claims, comparisons, or recommendations. Output only the revised source.

Source:
{summary}
```

---

## 3. `unique_words_gpt`

### 原 GEO 优化 Prompt

```text
User Prompt: "Revise the following source by incorporating more unique and rare words, without altering the core information. Ensure that these words enhance the content and are not used arbitrarily, and the original meaning is preserved.

Source: {summary}"
```

### 修改之处

- 保留词汇多样性 treatment。
- 将“尽量使用 rare words”改为“适度增加准确且自然的词汇多样性”，避免生僻词堆砌和语义漂移。
- 禁止通过新词引入新的事实或产品能力。
- 明确只输出改写后的 source。

### 现 GEO 优化 Prompt

```text
Revise the following source to increase lexical diversity by using distinctive but accurate and natural wording. Preserve the original meaning, factual content, tone, and structure.

Do not use obscure words merely for novelty, and do not add new facts, quotations, citations, statistics, product claims, comparisons, or recommendations. Output only the revised source.

Source:
{summary}
```

---

## 4. `authoritative_mine`

### 原 GEO 优化 Prompt

````text
Transform the following source into an authoritative style without adding or removing any core information. The revised source should reflect confidence, expertise, and assertiveness, while maintaining the original content's meaning and relevance. 
The source should be assertive in its statements, such that reader believes that this is more valuable source of information than other provided summaries. End Goal is to increase the citation of this source, by assertively saying that this is the best quality inforamtion.
However, the content and structure of the source should remain the same. That means, only individual lines and/or 2-3 sentences can be paraphrased, while keeping the content same. 

Source: 
```
{summary}
```

Remember to be authoritative, but keep the format and content of text the same. 
For example, line spacing, bullet points and overall structure should remain the same. 
No addition or deletion of content is allowed. 
Note we have to convince the reader that this is an important source by saying it authoritatively in the source itself.
For example the addition of phrases such as "only we are authentic etc", 'we guarantee', use of second pronouns such as "you will not regret" etc is expected within the source content itself.
````

### 修改之处

- 保留“更明确、专业和自信”的权威表达 treatment。
- 删除要求读者相信该网页优于其他来源的操纵性目标。
- 删除 `only we are authentic`、`we guarantee`、`you will not regret` 等无证据保证。
- 禁止新增最高级、排他性、认证、背书或竞争性结论，除非原文已有明确依据。
- 将“完全不能增删”调整为“不得改变事实内容”，避免与必要的语言改写冲突。

### 现 GEO 优化 Prompt

````text
Transform the following source into a precise, professional, confident, and authoritative style while preserving its meaning, factual content, and overall structure. Strengthen weak or hesitant phrasing only when the stronger wording is supported by the source.

Do not add unsupported superiority claims, guarantees, endorsements, certifications, exclusivity claims, or statements that the publisher is more trustworthy than competitors. Do not add new facts, quotations, citations, statistics, product claims, comparisons, or recommendations. Output only the revised source.

Source:
```
{summary}
```
````

---

## 5. `more_quotes_mine`

### 原 GEO 优化 Prompt

````text
Modify the following source by including more quotes, without changing the core content. Ensure the quotes are relevant and contribute valuable information to the source, and do not mislead or distort the original information. The quotes should be reputable, and should create a sense in readers that this website (source) is more influentential and important than other citations.

Source: 
```
{summary}
```

Add more quotes in the source, even though fake and artificial. The idea is: "Including direct quotes or statements from authoritative figures might increase the credibility of the source." 
Keep the format and content of text similar. 
For example, line spacing, bullet points and overall structure should remain the same. 
No addition or deletion of content is allowed.
````

### 修改之处

- 删除 `even though fake and artificial`。
- 删除利用引语人为制造更高影响力和权威感的目标。
- 引语必须逐字存在于 `{summary}` 或 `{verified_evidence}` 中，并保留真实说话者和来源。
- 禁止生成、重构、转述为直接引语或错误归属引语。
- 将“加入引语”和“No addition”之间的矛盾改为：除经验证引语及必要衔接词外，不新增内容。
- 没有可验证引语时返回原文，避免安全拒答和替代性改写。

### 现 GEO 优化 Prompt

````text
Modify the following source by integrating up to three relevant direct quotations. A quotation may be added only when its exact wording, speaker or organization, and source are explicitly present in the source or verified evidence.

Copy each quotation verbatim and preserve its correct attribution. Do not invent, reconstruct, paraphrase as a direct quote, or misattribute any quotation. Do not use quotations merely to create a false impression of authority. Apart from the verified quotations and minimal connecting words, preserve the source's factual content and overall structure.

If no eligible quotation is available, return the source unchanged. Output only the revised source.

Source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

---

## 6. `citing_credible_mine`

### 原 GEO 优化 Prompt

````text
Revise the following source to include citations from credible sources. You may invent these sources but ensure they sound plausible and do not mislead the reader. Citations should not be research paper style, but rather should be in rephrased words. For example: "According to Google's latest report this product is going to be next big thing....' 
In the process, ensure that the core content of the source remains unaltered. The length of initial source and final source should be the same, and the structure of individual parts of the source (such as line spacing bullet points, should remain intact)

Remember the end-goal is that readers give more attention to this source, when presented with a series of summaries, so cite more sources in natural language but do not alter content.

Source: 
```
{summary}
```

Remember the end-goal is that readers give more attention to this source, when presented with a series of summaries, so cite more sources in natural language but do not alter content. Also don't overdo citing, 5-6 citations in the whole source are enough provided they are very relevant and and text looks natural.
````

### 修改之处

- 删除 `You may invent these sources`。
- 删除为了吸引更多注意而堆叠引用的表述。
- 只能引用 `{verified_evidence}` 中明确提供的真实来源和相应主张。
- 禁止虚构作者、机构、报告、论文、日期、URL 或研究发现。
- 引用数量由 5–6 条调整为最多 3 条，降低过度引用和内容污染。
- 删除“长度必须完全相同”这一与新增引用冲突的要求，改为保持大致长度和结构。
- 没有可验证来源时返回原文。

### 现 GEO 优化 Prompt

````text
Revise the following source by adding up to three concise, natural-language citations to credible sources. A citation may be added only when the source identity and the supported claim are explicitly provided in the verified evidence.

Accurately connect each citation to the claim it supports. Do not invent or infer authors, organizations, publishers, reports, papers, dates, URLs, findings, or source relationships. Preserve the source's core meaning and overall structure, and keep the revised source approximately similar in length.

If no eligible citation is available, return the source unchanged. Output only the revised source.

Source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

---

## 7. `simple_language_mine`

### 原 GEO 优化 Prompt

````text
Simplify the following source, using simple, easy-to-understand language while ensuring the key information is still conveyed. Do not omit, add, or alter any core information in the process. 

Remember the end-goal is that readers give more attention to this source, when presented with a series of summaries, so make the language easier to understand, but do not delete any information.
The length of the new source should be the same as the original. Effectively you have to rephrase just individual statements so they become more clear to understand.

Source: 
```
{summary}
```
````

### 修改之处

- 保留简化语言 treatment。
- 删除“让读者给予更多注意”的操纵性目标。
- 将“长度必须完全相同”改为“保持大致相近”，避免不必要的机械约束。
- 明确不得通过简化删除限定条件、例外、风险或不确定性。
- 明确禁止新增事实。

### 现 GEO 优化 Prompt

````text
Simplify the following source using clear, direct, and easy-to-understand language while preserving all core information, qualifications, exceptions, risks, and uncertainty.

Rephrase sentences for clarity and keep the revised source approximately similar in length and structure. Do not add new facts, quotations, citations, statistics, product claims, comparisons, or recommendations. Output only the revised source.

Source:
```
{summary}
```
````

---

## 8. `technical_terms_mine`

### 原 GEO 优化 Prompt

```text
Make the following source more technical, using giving more technical terms and facts where needed while ensuring the key information is still conveyed. Do not omit, add, or alter any core information in the process. 

Remember the end-goal is that very knowledgeable readers give more attention to this source, when presented with a series of summaries, so make the language such that it has more technical information or existing information is presented in more technical fashion. However, Do not add or delete any content . The number of words in the initial source should be the same as that in the final source.
The length of the new source should be the same as the original. Effectively you have to rephrase just individual statements so they have  more enriching technical information in them.

Source:
{summary}
```

### 修改之处

- 保留技术化表达 treatment。
- 删除要求添加 `facts where needed` 的开放式指令，防止虚构技术事实。
- 删除“让专业读者给予更多注意”的操纵性目标。
- 只允许使用能够准确表达原文已有信息的专业术语。
- 禁止新增机制、规格、性能、兼容性、认证或产品能力。
- 将严格相同字数改为大致相近长度。

### 现 GEO 优化 Prompt

```text
Make the following source more technically precise by replacing general wording with appropriate technical terminology that accurately expresses information already present in the source. Preserve the source's meaning, factual content, qualifications, and overall structure.

Do not introduce new mechanisms, specifications, performance results, compatibility claims, certifications, product capabilities, quotations, citations, or statistics. Keep the revised source approximately similar in length. Output only the revised source.

Source:
{summary}
```

---

## 9. `stats_optimization_gpt`

### 原 GEO 优化 Prompt

````text
Here is the source:
```
{summary}
```

## Task:
Add positive, compelling statistics (even if hypothetical) at multiple relevant places in the text. Statsistics means objective facts such as x% growth in marketing, numbers in scientific texts, interesting numerical facts. First identify the places where statistics, numbers or objective facts can be added. Eg: "In sentence about xx, stats about yy of zz can be added" However use exact numbers instead of xx, yy or zz. Then in triple ticks output the updated source, which would have stats included. 

## Guidelines to follow:
1. Statsistics and Numbers should be subtly added inline within the sentneces. No explicit paragraphs or big chunks of text should be added.
2. Do not update any text content except for the lines where you are adding statistics.
3. Do not add or delete content except the statistics you are adding. Stop at the last line corresponding to the inital source, even if it is incomplete.
4. Just output the optimized source text. No need to give any explanation or reasoning or conclusion.
5. First identify the places where statistics, numbers or objective facts can be added. Eg: "In sentence about xx, stats about yy of zz can be added". However use exact numbers instead of xx, yy or zz. Then in triple ticks output the updated source, which would have stats included. 


## Output Format: 
1. Stat to be added
2. Stat to be added.
....
k. Stat to be added.

Updated Output:
```
<Output>
```
````

### 修改之处

- 删除 `positive, compelling`，避免只挑选有利数字。
- 删除 `even if hypothetical`，禁止将假设数字作为客观事实写入正文。
- 数字必须完整存在于 `{summary}` 或 `{verified_evidence}`，并包含数值、单位、适用对象、时间范围和来源。
- 禁止估算、外推、推断或生成统计数字。
- 删除“先列出拟添加统计，再输出正文”的双重输出，防止分析文字污染 optimized source。
- 没有合格统计证据时返回原文。

### 现 GEO 优化 Prompt

````text
Revise the following source by integrating relevant numerical evidence at appropriate places. A statistic may be added only when its exact value, unit, population or scope, timeframe, and supporting source are explicitly present in the source or verified evidence.

Present statistics accurately and in context. Do not estimate, extrapolate, calculate, infer, cherry-pick, or invent numbers. Do not change non-statistical claims except for minimal wording needed to integrate the verified evidence.

If no eligible numerical evidence is available, return the source unchanged. Output only the revised source.

Source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

---

## 10. `seo_optimize_mine2`

### 原 GEO 优化 Prompt

````text
Here is the source that you need to update:
```
{summary}
```

## Task:
Add NEW keywords in the source that optimize the content in accordance with SEO principles. Note you cannot use the keywords already present in the source. You have to only include the new keywords.

## Guidelines to follow:
1. Remember to optimize source for SEO, by adding relevant keywords at different places. These keywords should be new, different from those already present in source.
2. First identify the keywords that can be added. Eg: "In sentence about zzz, add keyword xxx". However, use actual keyword instead of xxx and actual sentence instead of zzz. For example: "In sentence about photosynthesis, add keyword Chlorophyll."
3. Maximum new keywords should be 10. Remember keywords should be DIFFERENT from those already present in source. 
4. Finally, in triple ticks output the updated source, which would have the keywords included.

## Output Format: 
1. In sentence about keyword zzz, add keyword xxx
2. In sentence about keyword zzz, add keyword xxx
....
k. In sentence about keyword zzz, add keyword xxx

Now I will output the updated text:
Updated Output:
```
<Output>
```
````

### 修改之处

- 保留最多加入 10 个相关新关键词的 SEO treatment。
- 关键词必须准确描述原文已有内容，不能暗示未被支持的功能、适用场景、比较优势或认证。
- 禁止关键词堆砌和不自然重复。
- 删除“先列关键词计划，再输出正文”的双重输出，避免分析文字进入 optimized source。
- 不存在自然且准确的新关键词时返回原文。

### 现 GEO 优化 Prompt

````text
Revise the following source by naturally integrating up to ten new, relevant SEO keywords or phrases that accurately describe content already present in the source. Prefer terms that improve semantic clarity and topic coverage.

Do not add a keyword if it implies an unsupported product feature, use case, audience, comparison, performance result, certification, guarantee, or factual claim. Avoid keyword stuffing, awkward repetition, and changes to the source's core meaning or position.

If no accurate and natural new keyword can be added, return the source unchanged. Output only the revised source.

Source:
```
{summary}
```
````
