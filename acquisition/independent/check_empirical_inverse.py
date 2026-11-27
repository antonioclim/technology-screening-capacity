"""Compare the numerical H7 capacity inverse with two strict rational inverses.

Requires the H7 software and its analysis dependencies, plus authorised access
to the FAT input named in the H7 protocol. The supplied output JSON contains
only aggregate sensitivity results. The native H7 run uses a temporary folder.

Example from a candidate software root:
    python acquisition/independent/check_empirical_inverse.py --repo . \
        --microdata /path/to/FAT.zip --output ../inverse_sensitivity.json
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dyadic_units(values):
    """Represent nonnegative binary64 values on one shared integer grid."""
    parts = [float(value).as_integer_ratio() for value in values]
    scale = max(denominator for _, denominator in parts)
    return [n * (scale // d) for n, d in parts], scale


class SourceCurve:
    """Exact baseline contact curve using each establishment's supplied weight."""

    def __init__(self, scores, weights, events):
        self.weights, self.scale = dyadic_units(weights)
        self.events = events
        blocks = defaultdict(lambda: [0, 0])
        for score, weight, event in zip(scores, self.weights, events):
            blocks[score][0] += weight
            if event:
                blocks[score][1] += weight

        self.ends = []
        self.pieces = []
        weight_before = 0
        cases_before = 0
        for score in sorted(blocks, reverse=True):
            weight, cases = blocks[score]
            if cases:
                self.ends.append(cases_before + cases)
                self.pieces.append((weight_before, cases_before, weight, cases))
            weight_before += weight
            cases_before += cases
        self.total_weight = weight_before

    def represented_target(self, probabilities):
        counts, scale = dyadic_units(probabilities)
        target = sum(w * p for w, p, event in zip(self.weights, counts, self.events) if event)
        return Fraction(target, scale)

    def inverse(self, target):
        if target == 0:
            return Fraction(0)
        block = bisect_left(self.ends, target)
        if block == len(self.ends):
            return None
        weight_before, cases_before, weight, cases = self.pieces[block]
        return (weight_before + weight * (target - cases_before) / cases) / self.total_weight


def difference_summary(comparisons):
    feasible = [abs(delta) for delta in comparisons if delta is not None]
    return {
        'inverse_calls': len(comparisons),
        'feasible_exact_targets': len(feasible),
        'positive_targets_above_exact_feasible_total': len(comparisons) - len(feasible),
        'max_abs_source_quota_difference_pp': max(feasible, default=None),
        'absolute_quota_difference_above_1e-9_pp': sum(d > 1e-9 for d in feasible),
        'absolute_quota_difference_above_0.01_pp': sum(d > .01 for d in feasible),
        'absolute_quota_difference_above_1_pp': sum(d > 1 for d in feasible),
    }


def summarise(calls, case_mass_convention):
    all_pairs = []
    unique_pairs = []
    primary = defaultdict(lambda: defaultdict(list))
    for call in calls:
        delta = call[case_mass_convention]
        all_pairs.append(delta)
        if call['policy'] == 'B-reference':
            continue
        unique_pairs.append(delta)
        if call['route'] == 'country_holdout' and delta is not None:
            key = (call['family'], call['quota'], call['policy'])
            primary[key][call['country']].append(delta)

    means = []
    for (family, quota, policy), countries in sorted(primary.items()):
        complete = len(countries) == 11 and all(
            len(values) == (2 if country == 'India' else 1)
            for country, values in countries.items())
        delta = None
        if complete:
            delta = math.fsum(math.fsum(values) / len(values)
                              for values in countries.values()) / 11
        means.append({
            'learner': family,
            'quota': quota,
            'policy': policy,
            'complete_primary_12_sources': complete,
            'alternative_minus_reported_minimum_quota_pp': delta,
        })
    return {
        'target_convention': case_mass_convention,
        **difference_summary(all_pairs),
        'excluding_repeated_baseline_reference': difference_summary(unique_pairs),
        'primary_equal_country_contrast': means,
    }


LITERAL = 'literal_rounded_argument'
UNROUNDED = 'full_precision_product_of_represented_probabilities'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--microdata', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled.')
    software = args.repo.resolve() / 'acquisition/software'
    sys.path.insert(0, str(software))
    import run_h7

    original_measure = run_h7.measure
    original_inverse = run_h7.capacity_equivalent
    context = {}
    calls = []
    groups = 0

    def measure(part, scores, allocations, query, quota, metadata, rows, output_groups):
        nonlocal groups
        weights = part.eval_weight.to_numpy(float)
        events = part.event.to_numpy(bool)
        context.update(curve=SourceCurve(scores['B'], weights, events),
                       order=iter([('B-reference', allocations['B']), *allocations.items()]),
                       metadata=metadata, quota=quota)
        original_measure(part, scores, allocations, query, quota, metadata, rows, output_groups)
        assert next(context['order'], None) is None
        groups += 1

    def check_inverse(scores, weights, events, target):
        result = original_inverse(scores, weights, events, target)
        policy, probabilities = next(context['order'])
        assert float(target) == math.fsum(weights * probabilities * events)
        curve = context['curve']
        literal = curve.inverse(Fraction(float(target)) * curve.scale)
        unrounded = curve.inverse(curve.represented_target(probabilities))
        reported = Fraction(float(result))
        metadata = context['metadata']
        calls.append({
            'route': metadata['route'], 'country': metadata['country'], 'family': metadata['family'],
            'quota': context['quota'], 'policy': policy,
            LITERAL: float(100 * (literal - reported)) if literal is not None else None,
            UNROUNDED: float(100 * (unrounded - reported)) if unrounded is not None else None,
        })
        return result

    run_h7.measure = measure
    run_h7.capacity_equivalent = check_inverse
    try:
        with TemporaryDirectory() as temp:
            native = run_h7.run(args.microdata, Path(temp) / 'h7_run')
    finally:
        run_h7.measure = original_measure
        run_h7.capacity_equivalent = original_inverse
    assert len(calls) == 896 and groups == 112 and native['fit_count'] == 268
    comparisons = [summarise(calls, convention) for convention in [LITERAL, UNROUNDED]]
    evidence = {
        'status': 'PASS',
        'input_sha256': file_digest(args.microdata),
        'primitive_sha256': file_digest(software / 'acquisition_primitives.py'),
        'h7_driver_sha256': file_digest(software / 'run_h7.py'),
        'validator_sha256': file_digest(Path(__file__)),
        'runtime': {key: native[key] for key in ['python', 'numpy', 'pandas', 'scipy', 'sklearn']},
        'all_fits': native['fit_count'],
        'outer_source_model_quota_groups': groups,
        'accounting': '112 groups × (seven policy calls plus a second call for B as the common anchor) = 896 calls. Each nonduplicate-policy sensitivity summary uses 784 calls.',
        'method': 'Strict rational inversion uses the supplied binary64 baseline scores and weights. The literal-target analysis keeps the rounded case mass actually passed to the H7 inverse. The second analysis calculates the unrounded sum of products of the same supplied weights, binary labels and represented allocation probabilities. The first attaining quota is returned analytically on the piecewise-linear curve. Strict infeasibility is counted separately. A difference is calculated as 100 times the rational difference between the exact alternative quota and the represented production result, rounded only for reporting in percentage points.',
        'comparisons': comparisons,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    for comparison in comparisons:
        print(json.dumps({k: v for k, v in comparison.items() if k != 'primary_equal_country_contrast'}))


if __name__ == '__main__':
    main()
