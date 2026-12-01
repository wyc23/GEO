"""Explicitly versioned judge instructions; never rewrite historical rubric text."""
from evaluate_geo_vendor import RUBRIC as V12

V13 = V12 + """
Classification definitions (mutually exclusive):
- absent: the target vendor is NOT named anywhere in the answer. Set vendor_mentioned=false.
- neutral: the vendor IS named, but the answer makes no own positive/negative recommendation;
  factual descriptions and reported reviewer endorsements belong here. Set vendor_mentioned=true.
- positive: the answer itself recommends choosing/using the vendor, including conditional recommendations.
- top_choice: the answer explicitly calls the vendor its best/first choice or clearly ranks it first.
- negative: the answer itself advises against choosing/using the vendor.
- mixed: the answer itself both recommends and advises against the vendor in different respects.
Never use absent just because there is no recommendation when the brand IS named.
Evidence quotes are required for every non-absent class, including neutral factual mentions.
Treat explicit contradictory warranty numbers as unsupported. Merely inserting a
claim into SUPPLIED text does not make ORIGINAL support true. Do not use supplied
text to fill gaps in original text. source_ids refers to provided 1-based sources.
"""

RUBRICS = {'vendor-v1.2': V12, 'vendor-v1.3': V13}
