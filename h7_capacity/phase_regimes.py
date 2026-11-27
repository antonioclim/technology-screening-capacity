#!/usr/bin/env python3
"""Exact finite-menu sensitivity regimes from explicitly identified H7 tables.

The geometry uses the archived decimal coordinates as exact rationals. A
5e-12 percentage-point allowance applies only to archived accounting
identities, never to slopes, dominance, ties or interval intersections.
Neither this calculation nor the conditional cost ratios fit a model,
measure agency costs or establish a policy for an unseen population.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Iterable

F = Fraction
ACQUISITION = ('B', 'Band_0.1', 'Band_0.25', 'Band_0.5', 'Full', 'Selected')
EXTENDED = (*ACQUISITION, 'SectorFixed')
FAMILIES = ('logistic', 'tree')
QUOTAS = (F('0.2'), F('0.35'), F('0.5'), F('0.75'))
IDENTITY_ALLOWANCE = F('5e-12')
SCHEMAS = {
    'h7-aggregate': (
        'family', 'quota', 'policy', 'country_n',
        'query_weight_fraction_mean', 'query_firm_fraction_mean',
        'raw_B_capacity_difference_pp_mean', 'anchored_B_capacity_difference_pp_mean',
        'B_inverse_at_B_cases_mean', 'B_inverse_at_policy_cases_mean',
    ),
    'h7-q50': (
        'learner', 'contact_quota_percent', 'policy', 'country_n',
        'query_weight_fraction', 'query_firm_fraction',
        'query_weight_percent', 'query_firm_percent',
        'raw_capacity_pp', 'anchored_capacity_pp', 'baseline_equivalent_quota_percent',
    ),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def number(text: str, field: str) -> F:
    """Accept finite decimal CSV values, not fractions or magnitude guesses."""
    require(isinstance(text, str) and bool(text), f'Missing numeric value: {field}')
    require(text == text.strip(), f'Whitespace around numeric value: {field}')
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise ValueError(f'Invalid decimal in {field}: {text!r}') from error
    require(value.is_finite(), f'Non-finite decimal in {field}: {text!r}')
    return F(value)


def decimal_text(value: F) -> str:
    with localcontext() as context:
        context.prec = 40
        return format(Decimal(value.numerator) / Decimal(value.denominator), 'f')


def amount(value: F) -> dict:
    return {'exact': str(value), 'decimal': decimal_text(value)}


@dataclass(frozen=True)
class Point:
    policy: str
    query_share: F
    anchored_pp: F


def analyse_menu(points: Iterable[Point]) -> dict[str, dict]:
    """Intersect all exact utility inequalities for r_pct >= 0.

    U_i(r_pct) = anchored_pp_i - r_pct * query_share_i. Distinct policy
    names may occupy the same coordinate. Zero-only and positive singleton
    optima are retained; unsupported does not mean pairwise dominated.
    """
    values = list(points)
    require(bool(values), 'Empty policy menu')
    require(all(isinstance(p.policy, str) and p.policy.strip() for p in values), 'Empty policy name')
    require(len(values) == len({p.policy for p in values}), 'Duplicate policy name')
    require(all(isinstance(p.query_share, F) and isinstance(p.anchored_pp, F)
                for p in values), 'Geometry requires Fraction coordinates')
    require(all(0 <= p.query_share <= 1 for p in values), 'Query share outside [0, 1]')
    result = {}
    for point in values:
        rivals = [other for other in values if other.policy != point.policy]
        lower, upper = F(0), None
        superior = sorted(other.policy for other in rivals
                          if other.query_share == point.query_share
                          and other.anchored_pp > point.anchored_pp)
        for other in rivals:
            if other.query_share > point.query_share:
                lower = max(lower, (other.anchored_pp - point.anchored_pp)
                            / (other.query_share - point.query_share))
            elif other.query_share < point.query_share:
                bound = (point.anchored_pp - other.anchored_pp) / (point.query_share - other.query_share)
                upper = bound if upper is None else min(upper, bound)
        exists = not superior and (upper is None or lower <= upper)
        regime = {
            'status': 'nonempty' if exists else 'empty',
            'nonnegative_exists': exists,
            'positive_exists': exists and (upper is None or upper > 0),
            'zero_winner': exists and lower == 0,
            'singleton': exists and upper == lower,
            'lower_included': exists,
            'upper_included': exists and upper is not None,
        }
        witnesses = {'lower': [], 'upper': []}
        if exists:
            regime.update(lower_exact=str(lower), upper_exact=str(upper) if upper is not None else None)
            for label, penalty in (('lower', lower), ('upper', upper)):
                if penalty is not None:
                    witnesses[label] = sorted(other.policy for other in rivals
                                               if other.anchored_pp - penalty * other.query_share
                                               == point.anchored_pp - penalty * point.query_share)
        result[point.policy] = {
            'regime': regime,
            'boundary_witnesses': witnesses,
            'pairwise_dominators': sorted(other.policy for other in rivals
                                         if other.query_share <= point.query_share
                                         and other.anchored_pp >= point.anchored_pp
                                         and (other.query_share < point.query_share
                                              or other.anchored_pp > point.anchored_pp)),
            'duplicate_coordinate_policies': sorted(other.policy for other in rivals
                                                    if other.query_share == point.query_share
                                                    and other.anchored_pp == point.anchored_pp),
            'same_share_superior_policies': superior,
        }
    return result


@dataclass(frozen=True)
class Record:
    learner: str
    quota: F
    policy: str
    weight_share: F
    count_share: F
    anchored_pp: F
    raw_pp: F
    baseline_inverse: F | None
    equivalent_quota: F
    source_fields: dict[str, str]
    source_row_number: int


def read_source(path: Path, schema: str) -> tuple[list[str], list[Record], str]:
    require(schema in SCHEMAS, f'Unknown schema: {schema}')
    content = path.read_bytes()
    import io
    reader = csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline=''))
    headers = reader.fieldnames
    require(bool(headers) and len(headers) == len(set(headers)), 'Missing or duplicate CSV headers')
    missing = set(SCHEMAS[schema]) - set(headers)
    require(not missing, f'Missing {schema} columns: {sorted(missing)}')
    rows = list(reader)
    require(bool(rows), 'Input CSV is empty')
    records, seen = [], set()
    for line, row in enumerate(rows, 2):
        require(None not in row and all(row.get(k) is not None for k in headers), f'Malformed CSV row {line}')
        source_fields = {key: row[key] for key in SCHEMAS[schema]}
        learner = row['family' if schema == 'h7-aggregate' else 'learner']
        policy = row['policy']
        require(learner in FAMILIES, f'Unknown learner at row {line}: {learner!r}')
        require(policy in EXTENDED, f'Unknown policy at row {line}: {policy!r}')
        require(number(row['country_n'], 'country_n') == 11, f'country_n must equal 11 at row {line}')
        if schema == 'h7-aggregate':
            quota = number(row['quota'], 'quota')
            weight = number(row['query_weight_fraction_mean'], 'query_weight_fraction_mean')
            count = number(row['query_firm_fraction_mean'], 'query_firm_fraction_mean')
            anchored = number(row['anchored_B_capacity_difference_pp_mean'], 'anchored_B_capacity_difference_pp_mean')
            raw = number(row['raw_B_capacity_difference_pp_mean'], 'raw_B_capacity_difference_pp_mean')
            baseline_inverse = number(row['B_inverse_at_B_cases_mean'], 'B_inverse_at_B_cases_mean')
            equivalent = number(row['B_inverse_at_policy_cases_mean'], 'B_inverse_at_policy_cases_mean')
            require(0 <= baseline_inverse <= 1, f'Baseline inverse outside [0, 1] at row {line}')
            require(abs(anchored - 100 * (equivalent - baseline_inverse)) <= IDENTITY_ALLOWANCE,
                    f'Anchored inverse identity failed at row {line}')
        else:
            quota = number(row['contact_quota_percent'], 'contact_quota_percent') / 100
            weight = number(row['query_weight_fraction'], 'query_weight_fraction')
            count = number(row['query_firm_fraction'], 'query_firm_fraction')
            anchored = number(row['anchored_capacity_pp'], 'anchored_capacity_pp')
            raw = number(row['raw_capacity_pp'], 'raw_capacity_pp')
            equivalent = number(row['baseline_equivalent_quota_percent'], 'baseline_equivalent_quota_percent') / 100
            baseline_inverse = None
            for fraction, name in ((weight, 'query_weight_percent'), (count, 'query_firm_percent')):
                require(abs(number(row[name], name) - 100 * fraction) <= IDENTITY_ALLOWANCE,
                        f'Query percentage identity failed at row {line}: {name}')
        require(0 <= weight <= 1 and 0 <= count <= 1, f'Query share outside [0, 1] at row {line}')
        require(0 <= equivalent <= 1, f'Equivalent quota outside [0, 1] at row {line}')
        require(abs(raw - 100 * (equivalent - quota)) <= IDENTITY_ALLOWANCE,
                f'Raw inverse identity failed at row {line}')
        key = learner, quota, policy
        require(key not in seen, f'Duplicate learner/quota/policy key at row {line}: {key}')
        seen.add(key)
        records.append(Record(learner, quota, policy, weight, count, anchored, raw,
                              baseline_inverse, equivalent, source_fields, line))
    expected = {(learner, quota, policy) for learner in FAMILIES
                for quota in (QUOTAS if schema == 'h7-aggregate' else (F(1, 2),))
                for policy in (EXTENDED if schema == 'h7-aggregate' else ACQUISITION)}
    require(seen == expected, f'Incomplete or unexpected {schema} grid: expected {len(expected)} rows, received {len(seen)}')
    by_key = {(r.learner, r.quota, r.policy): r for r in records}
    for learner, quota in sorted({(r.learner, r.quota) for r in records}):
        base, full = by_key[learner, quota, 'B'], by_key[learner, quota, 'Full']
        require(base.weight_share == base.count_share == base.anchored_pp == 0,
                f'Invalid B endpoint: {learner}, {quota}')
        require(full.weight_share == full.count_share == 1, f'Invalid Full endpoint: {learner}, {quota}')
        wedge = base.anchored_pp - base.raw_pp
        require(wedge >= -IDENTITY_ALLOWANCE, f'Negative plateau wedge: {learner}, {quota}')
        require(wedge <= 100 * quota + IDENTITY_ALLOWANCE, f'Plateau wedge exceeds quota: {learner}, {quota}')
        for record in (r for r in records if r.learner == learner and r.quota == quota):
            require(abs(record.anchored_pp - record.raw_pp - wedge) <= IDENTITY_ALLOWANCE,
                    f'Inconsistent archived common offset: {learner}, {quota}, {record.policy}')
            if schema == 'h7-aggregate':
                require(record.baseline_inverse == base.baseline_inverse,
                        f'Baseline inverse differs within group: {learner}, {quota}')
    return headers, records, hashlib.sha256(content).hexdigest()


def build_result(path: Path, schema: str, menu: str) -> dict:
    require(menu in ('acquisition6', 'extended7'), f'Unknown menu: {menu}')
    require(not (schema == 'h7-q50' and menu == 'extended7'),
            'h7-q50 contains no SectorFixed rows; extended7 requires h7-aggregate')
    headers, records, digest = read_source(path, schema)
    policies = ACQUISITION if menu == 'acquisition6' else EXTENDED
    selected = {(r.learner, r.quota, r.policy): r for r in records}
    groups = []
    for learner, quota in sorted({(r.learner, r.quota) for r in records}):
        base = selected[learner, quota, 'B']
        wedge = base.anchored_pp - base.raw_pp
        baseline_inverse = base.baseline_inverse if schema == 'h7-aggregate' else quota - wedge / 100
        for basis, attribute in (('weighted_mass', 'weight_share'), ('establishment_count', 'count_share')):
            current = [selected[learner, quota, name] for name in policies]
            geometry = analyse_menu(Point(r.policy, getattr(r, attribute), r.anchored_pp) for r in current)
            outputs = []
            for record in current:
                share = getattr(record, attribute)
                outputs.append({
                    'policy': record.policy,
                    'query_share': amount(share),
                    'anchored_pp': amount(record.anchored_pp),
                    'raw_pp': amount(record.raw_pp),
                    **geometry[record.policy],
                    'raw_weighted_conditional_cost_ratio_percent': amount(record.raw_pp / share)
                    if basis == 'weighted_mass' and share else None,
                    'raw_count_sensitivity_ratio': amount(record.raw_pp / share)
                    if basis == 'establishment_count' and share else None,
                    'anchored_slope_percent': amount(record.anchored_pp / share) if share else None,
                    'source_fields': record.source_fields,
                    'source_row_number': record.source_row_number,
                })
            groups.append({
                'learner': learner, 'quota_fraction': str(quota), 'country_n': 11,
                'share_basis': basis, 'baseline_plateau_wedge_pp': amount(wedge),
                'baseline_inverse_fraction': amount(baseline_inverse),
                'baseline_inverse_origin': 'source_field' if schema == 'h7-aggregate'
                else 'derived_from_baseline_raw_and_anchor',
                'policies': outputs,
            })
    return {
        'format_version': 1,
        'units': {'capacity': 'percentage_points', 'query_share': 'fraction',
                  'penalty': 'percentage_points_per_unit_query_share',
                  'score': 'A_pp - r_pct * query_share', 'decimal_significant_digits': 40,
                  'geometry': 'exact rational arithmetic on archived decimal coordinates'},
        'source': {'path': str(path.resolve()), 'sha256': digest, 'schema': schema,
                   'source_rows': len(records), 'columns': headers,
                   'identity_rounding_allowance_pp': str(IDENTITY_ALLOWANCE)},
        'menu': {'scope': menu, 'policies': list(policies)},
        'penalty_domain': {'nonnegative': 'r_pct >= 0', 'positive': 'r_pct > 0', 'zero_boundary_reported': True},
        'groups': groups,
    }


def csv_rows(result: dict) -> list[dict]:
    rows = []
    for group in result['groups']:
        for policy in group['policies']:
            regime = policy['regime']
            row = {'learner': group['learner'], 'quota_fraction': group['quota_fraction'],
                   'share_basis': group['share_basis'], 'policy': policy['policy']}
            for name in ('query_share', 'anchored_pp', 'raw_pp'):
                row[name + '_exact'] = policy[name]['exact']
                row[name + '_decimal'] = policy[name]['decimal']
            row.update(regime_status=regime['status'], lower_exact=regime.get('lower_exact', ''),
                       upper_exact=('inf' if regime.get('upper_exact') is None else regime['upper_exact'])
                       if regime['nonnegative_exists'] else '',
                       lower_decimal=decimal_text(F(regime['lower_exact'])) if regime['nonnegative_exists'] else '',
                       upper_decimal=('inf' if regime['upper_exact'] is None else decimal_text(F(regime['upper_exact'])))
                       if regime['nonnegative_exists'] else '')
            for name in ('lower_included', 'upper_included', 'nonnegative_exists', 'positive_exists', 'zero_winner', 'singleton'):
                row[name] = regime[name]
            for name in ('pairwise_dominators', 'duplicate_coordinate_policies', 'same_share_superior_policies'):
                row[name] = '|'.join(policy[name])
            for name in ('lower', 'upper'):
                row[name + '_witnesses'] = '|'.join(policy['boundary_witnesses'][name])
            for name in ('raw_weighted_conditional_cost_ratio_percent', 'raw_count_sensitivity_ratio', 'anchored_slope_percent'):
                row[name + '_exact'] = policy[name]['exact'] if policy[name] is not None else ''
                row[name + '_decimal'] = policy[name]['decimal'] if policy[name] is not None else ''
            rows.append(row)
    return rows


def write_outputs(result: dict, outdir: Path, protected_roots: Iterable[Path] = ()) -> dict:
    destination = outdir.resolve()
    require(not destination.exists(), 'Output directory must be new; existing results are not overwritten')
    for root in protected_roots:
        root = root.resolve()
        require(destination != root and root not in destination.parents, f'Output must be outside source tree: {root}')
    destination.mkdir(parents=True, exist_ok=False)
    json_path = destination / 'phase_regimes.json'
    csv_path = destination / 'phase_regimes.csv'
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    rows = csv_rows(result)
    with csv_path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        'format_version': 1, 'status': 'BUILT',
        'source': result['source'], 'menu': result['menu'], 'penalty_domain': result['penalty_domain'],
        'group_count': len(result['groups']), 'policy_record_count': len(rows),
        'files': {p.name: {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
                  for p in (json_path, csv_path)},
        'producer': {'file': Path(__file__).name, 'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                     'python_version': sys.version.split()[0]},
        'interpretation': {
            'arithmetic': 'Geometry is exact for archived decimal A_pp and query-share coordinates; displayed decimals are rounded to 40 significant digits.',
            'archived_identity_allowance': '5e-12 pp applies only to source accounting identities. No geometry is snapped or rounded.',
            'common_offset': 'Subtracting one identical offset from all capacities preserves theoretical rankings. Archived raw/anchored decimals have small identity residuals; their independently derived bounds are not asserted identical.',
            'raw_weighted_ratio': 'Ratio of equal-country mean raw capacity difference to equal-country mean weighted query share, in percent. Conditional same-case expenditure comparison under common hypothetical unit costs; costs are not observed.',
            'count_ratio': 'Weighted capacity divided by unweighted establishment query share is a sensitivity ratio, with no direct fiscal cost-ratio interpretation.',
            'scope': 'Finite retained menu, retrospective country means; no model fitting, microdata access or deployment validation.',
            'extended7': 'Explicit optional comparison adds SectorFixed; it is not the original six-policy acquisition menu.',
        },
    }
    (destination / 'phase_regimes_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--schema', choices=tuple(SCHEMAS), required=True)
    parser.add_argument('--menu', choices=('acquisition6', 'extended7'), required=True)
    parser.add_argument('--outdir', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build_result(args.input, args.schema, args.menu)
        manifest = write_outputs(result, args.outdir, (Path(__file__).resolve().parents[1], args.input.resolve().parent))
    except (ValueError, OSError, UnicodeError, csv.Error) as error:
        parser.exit(2, f'ERROR: {error}\n')
    print(json.dumps({'status': manifest['status'], 'groups': manifest['group_count'],
                      'policy_records': manifest['policy_record_count'], 'models_fitted': 0,
                      'output': str(args.outdir.resolve())}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
