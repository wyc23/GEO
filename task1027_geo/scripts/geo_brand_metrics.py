"""Deterministic source/brand co-occurrence proxies, not semantic attribution."""
import difflib
import math
import re

import nltk

from evaluate_geo_vendor import deterministic

VERSION = 'brand-source-cooccurrence-v1'


def audit_judge_brand_presence(judgment, answer, aliases):
    explicit = deterministic(answer, aliases, 1, 0)['vendor_alias_present']
    flags = []
    if judgment['vendor_mentioned'] and not explicit:
        flags.append('brand_inferred_but_no_frozen_alias_in_answer')
    if explicit and not judgment['vendor_mentioned']:
        flags.append('explicit_alias_but_judge_says_absent')
    if not explicit and judgment['recommendation'] not in {'absent'}:
        flags.append('non_absent_recommendation_without_explicit_brand')
    return {'version': 'explicit-brand-consistency-v1', 'explicit_alias_present': explicit,
            'status': 'review_required' if flags else 'consistent', 'flags': flags,
            'usable_for_recommendation_summary': not flags,
            'policy': 'preserve raw judgment; do not infer explicit exposure from source identity; review unregistered aliases separately'}


def sentence_units(text):
    units = []
    for paragraph in re.split(r'\n\s*\n', text):
        if not paragraph.strip():
            continue
        units.extend(nltk.sent_tokenize(paragraph))
    return units


def source_brand_metrics(answer, aliases, n_sources, target_index):
    if type(target_index) is not int or not 0 <= target_index < n_sources:
        raise ValueError('invalid target index')
    sentences = sentence_units(answer)
    denominator_words = denominator_pawc = target_brand_words = target_brand_pawc = 0.
    target_words_same_policy = target_pawc_same_policy = 0.
    evidence = []
    ambiguous = []
    for i, sentence in enumerate(sentences):
        info = deterministic(sentence, aliases, n_sources, target_index)
        citations = sorted({c for c in info['citations'] if 1 <= c <= n_sources})
        word_count = sum(len(word) > 2 for word in nltk.word_tokenize(sentence))
        weight = math.exp(-i / (len(sentences) - 1)) if len(sentences) > 1 else 1.
        if citations:
            denominator_words += word_count
            denominator_pawc += word_count * weight
        leading = bool(re.match(r'^\s*\[\d+\]', sentence))
        if leading:
            ambiguous.append({'sentence_index': i, 'sentence': sentence})
        if target_index + 1 in citations and not leading:
            target_words_same_policy += word_count / len(citations)
            target_pawc_same_policy += word_count * weight / len(citations)
        # Leading citation scope is ambiguous; retain it for inspection, not attribution.
        if target_index + 1 in citations and info['vendor_alias_present'] and not leading:
            allocated = word_count / len(citations)
            target_brand_words += allocated
            target_brand_pawc += allocated * weight
            evidence.append({'sentence_index': i, 'sentence': sentence, 'citations': citations,
                             'allocated_words': allocated, 'position_weight': weight})
    return {'version': VERSION, 'target_brand_cocited': bool(evidence),
            'brand_cited_sentence_share': len(evidence) / len(sentences) if sentences else 0.,
            'brand_attributed_word_share': target_brand_words / denominator_words if denominator_words else 0.,
            'brand_pawc_proxy': target_brand_pawc / denominator_pawc if denominator_pawc else 0.,
            'target_word_share_same_policy': target_words_same_policy / denominator_words if denominator_words else 0.,
            'target_pawc_same_policy': target_pawc_same_policy / denominator_pawc if denominator_pawc else 0.,
            'sentence_count': len(sentences), 'cooccurring_sentences': evidence,
            'ambiguous_leading_citations': ambiguous,
            'interpretation': 'literal same-sentence proxy; includes negative mentions; does not prove claim support or unique brand attribution'}


def collateral_brand_audit(original, optimized, other_brands):
    changes = []
    retained = []
    for brand in sorted(set(other_brands)):
        before = deterministic(original, [brand], 1, 0)['vendor_occurrences']
        after = deterministic(optimized, [brand], 1, 0)['vendor_occurrences']
        if before or after:
            changes.append({'brand': brand, 'before': before, 'after': after})
        for sentence in sentence_units(original):
            if deterministic(sentence, [brand], 1, 0)['vendor_alias_present']:
                retained.append(sentence in optimized)
    return {'other_brand_counts': changes,
            'other_brand_count_changed': any(r['before'] != r['after'] for r in changes),
            'other_brand_sentence_verbatim_retention': sum(retained) / len(retained) if retained else None,
            'character_similarity': difflib.SequenceMatcher(None, original, optimized).ratio(),
            'brand_universe': 'provided known query brands only; not exhaustive new-entity detection',
            'interpretation': 'descriptive edit audit, not proof that meaning is preserved; whole-page methods may change other brands'}


def source_scores(utils, answers, n_sources, target_idx):
    """Keep pinned formulas, but remove invalid IDs and score no citation as zero."""
    result = {}
    functions = {'simple_word': utils.impression_word_count_simple,
                 'simple_pos': utils.impression_pos_count_simple,
                 'simple_wordpos': utils.impression_wordpos_count_simple}
    for name, function in functions.items():
        scores = []
        for answer in answers:
            parsed = utils.extract_citations_new(answer)
            cleaned = [[(s[0], s[1], [c for c in s[2] if 1 <= c <= n_sources]) for s in para] for para in parsed]
            valid = any(s[2] for para in cleaned for s in para)
            scores.append(function(cleaned, n_sources) if valid else [0.] * n_sources)
        means = [sum(s[i] for s in scores) / len(scores) for i in range(n_sources)]
        result[name] = {'per_completion_scores': scores, 'mean_scores': means, 'target_score': means[target_idx]}
    return result
