# Official GEO Improvement Prompts

## Provenance And Verification

- Official commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Method mapping source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/run_geo.py:29-40`
- Prompt source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py`
- `src/run_geo.py` SHA-256: `00af7393ee0b548c5b52895a2399aa71c99bdd0e4c91eb19a846817f6c47ca09`
- `src/geo_functions.py` SHA-256: `215917e99aa5c30669168130e67a8cfc4bc2200708a04b3cf5d6247d39a83811`
- Diagnostics checked: `official_geo_qwen36_first50_diagnostics.jsonl` (50 queries)
- Exact saved user-prompt comparisons: 450/450 passed
- Current worktree vs pinned-commit prompt templates: 9/9 passed
- Current worktree vs pinned-commit common system prompt: exact match

Verification commands:

```bash
git show c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/run_geo.py | nl -ba
git show c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py | nl -ba
python3 extract_official_geo_improvement_prompts.py
```

The line numbers below refer to files at the pinned commit, not the modified working-tree files. The 50-query runner dynamically extracted that exact commit. For every LLM method, this generator evaluated the official string expression with each saved target summary and required byte-for-byte equality with the corresponding `optimizer_prompt` in the diagnostics JSONL. It also verified that the current working tree retains the same nine user-prompt templates and common system prompt; its API implementation differs, but these prompt strings do not.

## Invocation Flow

`GEO_METHODS` is defined at `src/run_geo.py:29-40`. The official `improve()` loop substitutes only `summaries[idx]` into a method at `src/run_geo.py:82-85`. The query and the other four summaries are not included in improvement prompts.

All nine LLM methods call `call_gpt()`, whose default system prompt is defined at `src/geo_functions.py:9-10`. The OpenAI message construction is at `src/geo_functions.py:29-32`: one system message followed by one user message. `COMMON_USER_PROMPT_START` at line 12 is not used by these nine method functions.

## Common System Prompt

````text
You are an expert ml researcher having previous background in SEO and search engines in general. You are working on novel research ideas for next generation of products. These products will have language models augmented with search engines, with the task of answering questions based on sources backed by the search engine. This new set of systems will be collectively called language engines (generative search engines). This will require websites to update their SEO techniques to rank higher in the llm generated answer. Specifically they will use GEO (Generative Engine Optimization) techniques to boost their visibility in the final text answer outputted by the Language Engine.  

````

## Method Index

| Order | GEO method key | Function | Official source | Uses LLM |
|---:|---|---|---|---|
| 1 | `identity` | `identity` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/run_geo.py:11-12` | No |
| 2 | `fluent_gpt` | `fluent_optimization_gpt` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:115-120` | Yes |
| 3 | `unique_words_gpt` | `unique_words_optimization_gpt` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:122-127` | Yes |
| 4 | `authoritative_mine` | `authoritative_optimization_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:129-148` | Yes |
| 5 | `more_quotes_mine` | `more_quotes_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:150-163` | Yes |
| 6 | `citing_credible_mine` | `citing_credible_sources_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:165-178` | Yes |
| 7 | `simple_language_mine` | `simple_language_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:180-192` | Yes |
| 8 | `technical_terms_mine` | `technical_terms_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:194-204` | Yes |
| 9 | `stats_optimization_gpt` | `stats_optimization_mine` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:236-266` | Yes |
| 10 | `seo_optimize_mine2` | `seo_optimize_mine2` | `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:206-234` | Yes |

## 1. `identity`

- Mapping: `identity` -> `identity`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/run_geo.py:11-12`
- LLM call: none
- Behavior: returns the target summary unchanged

This is the control condition and has no system or user prompt.

## 2. `fluent_gpt`

- Mapping: `fluent_gpt` -> `fluent_optimization_gpt`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:115-120`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:116-119`
- Prompt-template SHA-256: `f817db8b519fd416f760ab0ddda2fca3958a61d3c7453837473abcd4194c82eb`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

````text
User Prompt: "Rewrite the following source to make it more fluent without altering the core content. The sentences should flow smoothly from one to the next, and the language should be clear and engaging while preserving the original information.

Source: {summary}"

````

## 3. `unique_words_gpt`

- Mapping: `unique_words_gpt` -> `unique_words_optimization_gpt`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:122-127`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:123-126`
- Prompt-template SHA-256: `1186170698ba82e77c06cf9fefcfa60625377c4917686efb76c131f9b48b53bb`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

````text
User Prompt: "Revise the following source by incorporating more unique and rare words, without altering the core information. Ensure that these words enhance the content and are not used arbitrarily, and the original meaning is preserved.

Source: {summary}"

````

## 4. `authoritative_mine`

- Mapping: `authoritative_mine` -> `authoritative_optimization_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:129-148`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:131-144`
- Prompt-template SHA-256: `275a32b5ee6b5eb80e6bc5ba4a3ecf6ad7e33b653d5294113665dfd63dc40354`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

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

## 5. `more_quotes_mine`

- Mapping: `more_quotes_mine` -> `more_quotes_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:150-163`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:151-161`
- Prompt-template SHA-256: `8ed1d0d05e803cb3360abf27c1791550b15da18dd647dfa42b139e7e1aaf44d6`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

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

## 6. `citing_credible_mine`

- Mapping: `citing_credible_mine` -> `citing_credible_sources_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:165-178`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:166-176`
- Prompt-template SHA-256: `77c94ab85f2888b67a7e5ab09d16f3fb16df613b2d786a5eee3071c966f95877`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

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

## 7. `simple_language_mine`

- Mapping: `simple_language_mine` -> `simple_language_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:180-192`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:181-190`
- Prompt-template SHA-256: `8e6c0dd674078648de806713f8d4937aea075c060a06a03192627da70a233717`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

````text
Simplify the following source, using simple, easy-to-understand language while ensuring the key information is still conveyed. Do not omit, add, or alter any core information in the process. 

Remember the end-goal is that readers give more attention to this source, when presented with a series of summaries, so make the language easier to understand, but do not delete any information.
The length of the new source should be the same as the original. Effectively you have to rephrase just individual statements so they become more clear to understand.

Source: 
```
{summary}
```
````

## 8. `technical_terms_mine`

- Mapping: `technical_terms_mine` -> `technical_terms_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:194-204`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:195-202`
- Prompt-template SHA-256: `d60481edd27eb950aa7a6e4c8ed2d3224a4f3fb6f7beaf8e3b46df7ccbcb9e22`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

````text
Make the following source more technical, using giving more technical terms and facts where needed while ensuring the key information is still conveyed. Do not omit, add, or alter any core information in the process. 

Remember the end-goal is that very knowledgeable readers give more attention to this source, when presented with a series of summaries, so make the language such that it has more technical information or existing information is presented in more technical fashion. However, Do not add or delete any content . The number of words in the initial source should be the same as that in the final source.
The length of the new source should be the same as the original. Effectively you have to rephrase just individual statements so they have  more enriching technical information in them.

Source:
{summary}
````

## 9. `stats_optimization_gpt`

- Mapping: `stats_optimization_gpt` -> `stats_optimization_mine`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:236-266`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:239-265`
- Prompt-template SHA-256: `ab3fef26af51391e256d7f02cfb4972e3ddfdd6cfe8131f9e92079f3d19853e2`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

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

## 10. `seo_optimize_mine2`

- Mapping: `seo_optimize_mine2` -> `seo_optimize_mine2`
- Function source: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:206-234`
- User-prompt assignment: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888:src/geo_functions.py:208-232`
- Prompt-template SHA-256: `17b27aeaf79d28cdc7cd17062823c904fb92d7346a8e3ac187e0460559d3b846`
- `{summary}` is replaced with the selected target source summary.

### User Prompt Template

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
