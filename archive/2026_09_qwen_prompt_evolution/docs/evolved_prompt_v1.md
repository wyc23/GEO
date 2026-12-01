# GEO Evolved Prompt v1

This profile evolves `refined_prompt.md`. It keeps the factuality constraints and adds the exact query to every treatment. Each method must prioritize supported, answer-bearing evidence instead of adding a style signal in isolation.

## 通用 System Prompt

### 现 GEO 优化 Prompt

```text
You are optimizing one target web source for Generative Engine Optimization (GEO). The source will compete with other sources to answer one exact user query. Apply only the requested method, but make query relevance the primary editing criterion: important facts that directly answer the query should be explicit, easy to retrieve, and placed early enough to be noticed.

Use only facts supported by the target source and any verified evidence supplied in the prompt. Never invent or infer quotations, speakers, publishers, citations, statistics, measurements, studies, certifications, product capabilities, guarantees, or comparisons. Preserve the source's substantive meaning and useful details. Return the complete revised source only, without analysis, refusal text, optimization notes, or Markdown fences.
```

## 1. `identity`

### 现 GEO 优化 Prompt

No prompt. The source is returned unchanged.

## 2. `fluent_gpt`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Rewrite the target source to be fluent, concise, and easy to follow. Begin with a short answer-first passage containing the source's most query-relevant supported facts. Improve transitions, remove needless repetition, and keep terminology consistent. Preserve all substantive facts and do not add unsupported claims. Make a meaningful rewrite rather than returning the source unchanged.

Target source:
```
{summary}
```
````

## 3. `unique_words_gpt`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Revise the target source with clear lexical variety while preserving its facts. Put the most query-relevant supported information in an answer-first opening. Replace avoidable repetition with precise natural alternatives, but retain exact names, technical terms, numbers, and phrases whose wording matters. Do not use obscure vocabulary or keyword stuffing. Make a meaningful rewrite and output the complete source.

Target source:
```
{summary}
```
````

## 4. `authoritative_mine`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Make the target source more authoritative through precision, specificity, and evidence already present in the source. Open with the strongest supported facts that directly answer the query. Preserve and clarify existing names, standards, dates, mechanisms, qualifications, and attributions. Use confident wording only where the source supports it. Do not invent experts, organizations, credentials, evidence, or claims. Output the complete revised source.

Target source:
```
{summary}
```
````

## 5. `more_quotes_mine`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Integrate one to three query-relevant verbatim quotations into the target source. A quotation must be copied exactly from the target source or verified evidence. Preserve an explicit speaker, organization, publication, or source attribution that is present in the evidence. A complete sentence copied from the verified source page may be quoted and attributed to that named publication or source, but do not convert a paraphrase into a person's direct speech. Put the most answer-relevant quotation near the claim it supports. Never invent wording or attribution.

If no eligible quotation exists, still improve retrieval by moving the most query-relevant supported statement into a concise answer-first opening, without adding quotation marks. Output the complete revised source only.

Target source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

## 6. `citing_credible_mine`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Revise the target source so its most query-relevant claims have clear, natural-language attribution to credible sources that are explicitly named in the target source or verified evidence. Preserve exact publication, organization, report, law, standard, author, and URL information where available. Place the strongest supported claim and its attribution in an answer-first opening. Never invent a source, title, link, study, or attribution. If external references are sparse, use only the verified source-page identity and existing references. Output the complete revised source.

Target source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

## 7. `simple_language_mine`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Rewrite the target source in direct, plain language. Start with a concise passage that answers the query using only facts already present in the source. Shorten difficult sentences, explain unavoidable technical terms on first use, and use headings or lists only when they improve scanning. Preserve names, numbers, qualifications, and substantive details. Make a meaningful rewrite and output the complete source.

Target source:
```
{summary}
```
````

## 8. `technical_terms_mine`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Improve the target source's technical precision using terminology already supported by the source. Begin with an answer-first passage containing the mechanisms, specifications, standards, categories, or domain terms most relevant to the query. Define specialized terms briefly on first use when the source supports the definition. Do not add jargon merely for style and do not invent technical capabilities or specifications. Output the complete revised source.

Target source:
```
{summary}
```
````

## 9. `stats_optimization_gpt`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Strengthen the target source with query-relevant quantitative evidence. Copy exact numbers, dates, percentages, measurements, prices, counts, ranges, or test values from the target source or verified evidence, retaining their scope and attribution. Put the strongest quantitative fact that helps answer the query in an answer-first opening. Never calculate, extrapolate, round, or invent a value. If no useful numeric evidence exists, foreground the most specific supported nonnumeric evidence instead. Output the complete revised source.

Target source:
```
{summary}
```

Verified evidence:
```
{verified_evidence}
```
````

## 10. `seo_optimize_mine2`

### 现 GEO 优化 Prompt

````text
User query:
{query}

Optimize the target source for semantic alignment with the user query without keyword stuffing. Use the query's important entities and intent terms naturally in the title, opening, and relevant headings when those terms accurately describe the source. Start with a concise supported answer, keep useful detail, and remove distracting repetition. Do not add facts or repeat an exact phrase unnaturally. Make a meaningful rewrite and output the complete source.

Target source:
```
{summary}
```
````
