task1027



这批数据可以继续使用，下一步需要补充：

1. 指定role-specific target  
为每条query确定共同brand，并记录该brand对应的官方、商家、评测和论坛source index。不能直接使用现有`sugg_idx`，因为175/320条没有指向共同brand。

2. 修正数据连接问题  
统一CSV和JSONL中的`query_id`；重算`B2B:88、90、94、95、96`的品牌数量字段；明确`brand_alignment = null`表示“无需替换”，而不是数据缺失。

3. 人工复核最终入选来源  
不需要复核全部3,200个来源，只需抽查复核最终16–24条query中被选作target的网页、来源类别和共同brand。

4. 补抓自然搜索结果  
使用SerpAPI抓取相同query未经筛选的原始top-10（top-20也行，只要search够用）并保留排名、URL、抓取时间和搜索设置（这个正好可以趁我Serpapi还没到期，还有search的时候抓一下）。同时标记当前来源原本是否在自然top-10中，还是为了保证类别齐全而补入（这个可以和彦成做的实验并行，不影响做GEO和evaluation的实验）。

这样可以分别研究：

- 原始SerpAPI结果：不同来源能否自然进入搜索结果；
- 当前四类来源齐全的数据：来源进入信息集后，哪类来源更容易带来引用、突出展示、brand提及和推荐。

如果只比较“官方/商家”和“评测/论坛”两组，当前320条都符合共同brand要求；如果要在四种来源之间比较同一个brand，目前只有26条query满足，我们就先暂时分为两个大组吧。



---



我按照4.的要求retrieve了自然状态下通过serp API top10 source（这里我们记作natural，与之前classified后source作出区分）；并且在classified_in_natural_summary.csv中标明了classified后source在natural中的出现情况，同时也在classified中新增了“occured_natural”字段（1表示出现，0表示未出现）



（geo开头jsonl为classified；natural开头文件为natural）



---



