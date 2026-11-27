#!/usr/bin/env python3
"""Verify a complete affine-policy arrangement independently of its builder.

Source CSV bytes, schema and menu are explicit inputs. The algorithm enumerates
all nonnegative pairwise intersections, checks exact winner sets at each knot,
each intervening open cell and the unbounded tail, then reconstructs closed
optimality intervals. It imports no project computational module. All geometry
is rational on the decimal coordinates in the supplied source, not a statement
about sampling uncertainty or future policy performance.
"""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE_MENU = ('B', 'Band_0.1', 'Band_0.25', 'Band_0.5', 'Full', 'Selected')
ALL_POLICIES = BASE_MENU + ('SectorFixed',)
FAMILIES = ('logistic', 'tree')
QUOTAS = (Fraction(1, 5), Fraction(7, 20), Fraction(1, 2), Fraction(3, 4))
ROUNDING = Fraction(1, 200000000000)
FIELDS = {
    'h7-aggregate': ('family', 'quota', 'policy', 'country_n',
                     'query_weight_fraction_mean', 'query_firm_fraction_mean',
                     'raw_B_capacity_difference_pp_mean',
                     'anchored_B_capacity_difference_pp_mean',
                     'B_inverse_at_B_cases_mean', 'B_inverse_at_policy_cases_mean'),
    'h7-q50': ('learner', 'contact_quota_percent', 'policy', 'country_n',
               'query_weight_fraction', 'query_firm_fraction',
               'query_weight_percent', 'query_firm_percent', 'raw_capacity_pp',
               'anchored_capacity_pp', 'baseline_equivalent_quota_percent'),
}
UNITS = {'capacity': 'percentage_points', 'query_share': 'fraction',
         'penalty': 'percentage_points_per_unit_query_share',
         'score': 'A_pp - r_pct * query_share', 'decimal_significant_digits': 40,
         'geometry': 'exact rational arithmetic on archived decimal coordinates'}
DOMAIN = {'nonnegative': 'r_pct >= 0', 'positive': 'r_pct > 0',
          'zero_boundary_reported': True}


class VerificationError(ValueError):
    """A source or a claimed derived result violates the explicit contract."""


def demand(condition, message):
    if not condition:
        raise VerificationError(message)


def fieldset(value, expected, label):
    demand(isinstance(value, dict), f'{label}: expected object')
    demand(set(value) == set(expected), f'{label}: unexpected or missing fields')


def decimal_fraction(value, label):
    demand(isinstance(value, str) and value.strip() == value and bool(value),
           f'{label}: expected nonempty decimal string')
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise VerificationError(f'{label}: invalid decimal') from exc
    demand(d.is_finite(), f'{label}: nonfinite decimal')
    return Fraction(d)


def exact_fraction(value, label):
    demand(isinstance(value, str), f'{label}: expected rational string')
    try:
        q = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise VerificationError(f'{label}: invalid rational') from exc
    demand(str(q) == value, f'{label}: noncanonical rational')
    return q


def decimal_display(q):
    with localcontext() as ctx:
        ctx.prec = 40
        return format(Decimal(q.numerator) / Decimal(q.denominator), 'f')


def number_object(value, expected, label):
    fieldset(value, ('exact', 'decimal'), label)
    demand(exact_fraction(value['exact'], label) == expected, f'{label}: exact value differs')
    demand(isinstance(value['decimal'], str) and value['decimal'] == decimal_display(expected),
           f'{label}: decimal transcription differs')


def named_list(value, expected, label):
    demand(isinstance(value, list) and all(isinstance(x, str) for x in value),
           f'{label}: expected name list')
    demand(len(value) == len(set(value)), f'{label}: duplicate names')
    demand(set(value) == set(expected), f'{label}: witness set differs')


def selected_menu(scope):
    demand(scope in ('acquisition6', 'extended7'), 'Unknown menu')
    return BASE_MENU if scope == 'acquisition6' else ALL_POLICIES


def read_source(path, schema, menu):
    """An independent source parser; no builder loader or inferred aliases."""
    path = Path(path)
    demand(schema in FIELDS, 'Unknown input schema')
    names = selected_menu(menu)
    demand(not (schema == 'h7-q50' and menu == 'extended7'),
           'q50 source cannot identify extended7')
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames
        demand(bool(columns) and len(columns) == len(set(columns)),
               'Source header empty or duplicate')
        demand(set(FIELDS[schema]).issubset(columns), 'Source schema columns missing')
        rows = list(reader)
    demand(bool(rows), 'Source has no data rows')
    source_names = ALL_POLICIES if schema == 'h7-aggregate' else BASE_MENU
    quotas = QUOTAS if schema == 'h7-aggregate' else (Fraction(1, 2),)
    expected = {(f, q, p) for f in FAMILIES for q in quotas for p in source_names}
    source = {}
    for line, row in enumerate(rows, 2):
        demand(None not in row and all(value is not None for value in row.values()),
               f'Source row {line}: malformed fields')
        family = row['family' if schema == 'h7-aggregate' else 'learner']
        quota = decimal_fraction(row['quota' if schema == 'h7-aggregate' else 'contact_quota_percent'], 'quota')
        if schema == 'h7-q50':
            quota /= 100
        policy = row['policy']
        key = family, quota, policy
        demand(key in expected, f'Source row {line}: unknown group or policy {key}')
        demand(key not in source, f'Source row {line}: duplicate key {key}')
        demand(decimal_fraction(row['country_n'], 'country_n') == 11, 'country_n must equal 11')
        if schema == 'h7-aggregate':
            w = decimal_fraction(row['query_weight_fraction_mean'], 'weighted share')
            c = decimal_fraction(row['query_firm_fraction_mean'], 'count share')
            a = decimal_fraction(row['anchored_B_capacity_difference_pp_mean'], 'anchored')
            r = decimal_fraction(row['raw_B_capacity_difference_pp_mean'], 'raw')
            b = decimal_fraction(row['B_inverse_at_B_cases_mean'], 'baseline inverse')
            equivalent = decimal_fraction(row['B_inverse_at_policy_cases_mean'], 'equivalent quota')
        else:
            w = decimal_fraction(row['query_weight_fraction'], 'weighted share')
            c = decimal_fraction(row['query_firm_fraction'], 'count share')
            a = decimal_fraction(row['anchored_capacity_pp'], 'anchored')
            r = decimal_fraction(row['raw_capacity_pp'], 'raw')
            b = None
            equivalent = decimal_fraction(row['baseline_equivalent_quota_percent'], 'equivalent quota') / 100
            demand(abs(decimal_fraction(row['query_weight_percent'], 'weighted percent') - 100*w) <= ROUNDING,
                   'Source weighted-share percent differs')
            demand(abs(decimal_fraction(row['query_firm_percent'], 'count percent') - 100*c) <= ROUNDING,
                   'Source count-share percent differs')
        demand(0 <= w <= 1 and 0 <= c <= 1, 'Source query share outside [0,1]')
        demand(0 <= equivalent <= 1, 'Source equivalent quota outside [0,1]')
        demand(abs(r - 100*(equivalent-quota)) <= ROUNDING, 'Source raw inverse identity differs')
        if b is not None:
            demand(0 <= b <= 1, 'Source baseline inverse outside [0,1]')
            demand(abs(a - 100*(equivalent-b)) <= ROUNDING, 'Source anchored inverse identity differs')
        source[key] = {'weight': w, 'count': c, 'a': a, 'r': r, 'b': b,
                       'source_row_number': line,
                       'source_fields': {k: row[k] for k in FIELDS[schema]}}
    demand(set(source) == expected, 'Source grid has missing rows')
    groups = {}
    for family in FAMILIES:
        for quota in quotas:
            block = {p: source[family, quota, p] for p in source_names}
            base, full = block['B'], block['Full']
            demand(base['weight'] == base['count'] == base['a'] == 0, 'Invalid B endpoint')
            demand(full['weight'] == full['count'] == 1, 'Invalid Full query endpoint')
            wedge = base['a'] - base['r']
            demand(wedge >= -ROUNDING, 'Source negative plateau wedge beyond rounding')
            demand(wedge <= 100*quota + ROUNDING, 'Source plateau wedge exceeds contact quota')
            b = base['b'] if schema == 'h7-aggregate' else quota - wedge/100
            demand(-ROUNDING/100 <= b <= 1+ROUNDING/100,
                   'Source inferred baseline inverse outside [0,1] beyond rounding')
            for p, point in block.items():
                demand(abs(point['a'] - point['r'] - wedge) <= ROUNDING,
                       f'Source plateau wedge varies at {family}/{quota}/{p}')
                if schema == 'h7-aggregate':
                    demand(point['b'] == b, 'Source baseline inverse varies inside group')
            for basis, coordinate in (('weighted_mass', 'weight'), ('establishment_count', 'count')):
                groups[family, quota, basis] = {
                    'wedge': wedge, 'baseline_inverse': b,
                    'points': {p: {**block[p], 'share': block[p][coordinate]} for p in names}}
    return {'groups': groups, 'columns': columns, 'rows': len(rows),
            'path': str(path.resolve()), 'sha256': sha256(path.read_bytes()).hexdigest()}


def arrangement(points):
    """Reconstruct intervals via a complete arrangement, not pairwise bound logic.

    On an open cell every pairwise score difference has constant sign. The last
    cell is unbounded and has no remaining intersection, so one point suffices
    there too. Finite knots are evaluated separately to preserve singleton ties.
    """
    demand(bool(points), 'Empty affine menu')
    names = tuple(points)
    knots = {Fraction(0)}
    for i, left in enumerate(names):
        for right in names[i+1:]:
            s1, a1 = points[left]
            s2, a2 = points[right]
            if s1 != s2:
                knot = (a1-a2)/(s1-s2)
                if knot >= 0:
                    knots.add(knot)
    knots = sorted(knots)
    def winners(r):
        scores = {name: a-r*s for name, (s,a) in points.items()}
        maximum = max(scores.values())
        return {name for name in names if scores[name] == maximum}
    cells = []
    for knot in knots:
        cells.append((knot, knot, winners(knot)))
    for lo, hi in zip(knots, knots[1:]):
        cells.append((lo, hi, winners((lo+hi)/2)))
    cells.append((knots[-1], None, winners(knots[-1]+1)))
    regimes = {}
    for name in names:
        attained = [(lo, hi) for lo, hi, lead in cells if name in lead]
        if not attained:
            regimes[name] = None
        else:
            lower = min(lo for lo, _ in attained)
            upper = None if any(hi is None for _, hi in attained) else max(hi for _, hi in attained)
            regimes[name] = lower, upper
    return regimes, winners, len(knots), len(cells)


def verify_group(expected, claimed, label):
    points = expected['points']
    geometry = {name: (p['share'], p['a']) for name, p in points.items()}
    regimes, winners, knot_count, cell_count = arrangement(geometry)
    demand(isinstance(claimed, list) and len(claimed) == len(points), f'{label}: wrong policy row count')
    names = [p.get('policy') if isinstance(p, dict) else None for p in claimed]
    demand(len(set(names)) == len(names) and set(names) == set(points), f'{label}: unknown/duplicate/missing policy')
    for result in claimed:
        name = result['policy']
        point = points[name]
        tag = f'{label}/{name}'
        fieldset(result, ('policy','query_share','anchored_pp','raw_pp','regime',
                         'boundary_witnesses','pairwise_dominators','duplicate_coordinate_policies',
                         'same_share_superior_policies','raw_weighted_conditional_cost_ratio_percent',
                         'raw_count_sensitivity_ratio','anchored_slope_percent',
                         'source_fields','source_row_number'), tag)
        number_object(result['query_share'], point['share'], tag+'/query_share')
        number_object(result['anchored_pp'], point['a'], tag+'/anchored_pp')
        number_object(result['raw_pp'], point['r'], tag+'/raw_pp')
        demand(result['source_fields'] == point['source_fields'], tag+': source fields differ')
        demand(type(result['source_row_number']) is int and result['source_row_number'] == point['source_row_number'],
               tag+': source row number differs')
        interval = regimes[name]
        base_fields = {'status','nonnegative_exists','positive_exists','zero_winner','singleton',
                       'lower_included','upper_included'}
        fieldset(result['regime'], base_fields | ({'lower_exact','upper_exact'} if interval else set()), tag+'/regime')
        regime = result['regime']
        for flag in base_fields-{'status'}:
            demand(type(regime[flag]) is bool, tag+': flag is not boolean')
        if interval is None:
            wanted = {'status':'empty','nonnegative_exists':False,'positive_exists':False,
                      'zero_winner':False,'singleton':False,'lower_included':False,'upper_included':False}
            witnesses = {'lower':set(), 'upper':set()}
        else:
            lo, hi = interval
            wanted = {'status':'nonempty','nonnegative_exists':True,
                      'positive_exists':hi is None or hi > 0, 'zero_winner':lo == 0,
                      'singleton':hi is not None and lo == hi,
                      'lower_included':True,'upper_included':hi is not None}
            demand(exact_fraction(regime['lower_exact'], tag+'/lower') == lo, tag+': lower endpoint differs')
            if hi is None:
                demand(regime['upper_exact'] is None, tag+': upper endpoint must be unbounded')
            else:
                demand(exact_fraction(regime['upper_exact'], tag+'/upper') == hi, tag+': upper endpoint differs')
            witnesses = {'lower':winners(lo)-{name}, 'upper':set() if hi is None else winners(hi)-{name}}
        demand(all(regime[k] == v for k,v in wanted.items()), tag+': regime/domain flags differ')
        fieldset(result['boundary_witnesses'], ('lower','upper'), tag+'/boundary_witnesses')
        for endpoint in ('lower','upper'):
            named_list(result['boundary_witnesses'][endpoint], witnesses[endpoint], tag+'/'+endpoint+' witnesses')
        dominators = {p for p,(s,a) in geometry.items() if p != name and s <= point['share'] and a >= point['a']
                      and (s < point['share'] or a > point['a'])}
        duplicates = {p for p,pair in geometry.items() if p != name and pair == geometry[name]}
        same_share_superior = {p for p,(s,a) in geometry.items() if p != name and s == point['share'] and a > point['a']}
        named_list(result['pairwise_dominators'], dominators, tag+'/dominators')
        named_list(result['duplicate_coordinate_policies'], duplicates, tag+'/duplicates')
        named_list(result['same_share_superior_policies'], same_share_superior, tag+'/same-share superior')
        for field, applicable in (
                ('raw_weighted_conditional_cost_ratio_percent', label.endswith('weighted_mass')),
                ('raw_count_sensitivity_ratio', label.endswith('establishment_count')),
                ('anchored_slope_percent', True)):
            if point['share'] == 0 or not applicable:
                demand(result[field] is None, tag+'/'+field+': undefined quantity must be null')
            else:
                numerator = point['a'] if field == 'anchored_slope_percent' else point['r']
                number_object(result[field], numerator/point['share'], tag+'/'+field)
    return {'intersection_knots':knot_count,'arrangement_atoms':cell_count,
            'policy_rows':len(points)}


def _unique_json(pairs):
    result = {}
    for k,v in pairs:
        demand(k not in result, f'Duplicate JSON key {k}')
        result[k] = v
    return result


CSV_COLUMNS = (
    'learner','quota_fraction','share_basis','policy','query_share_exact','query_share_decimal',
    'anchored_pp_exact','anchored_pp_decimal','raw_pp_exact','raw_pp_decimal',
    'regime_status','lower_exact','upper_exact','lower_decimal','upper_decimal',
    'lower_included','upper_included','nonnegative_exists','positive_exists','zero_winner','singleton',
    'pairwise_dominators','duplicate_coordinate_policies','same_share_superior_policies',
    'lower_witnesses','upper_witnesses','raw_weighted_conditional_cost_ratio_percent_exact',
    'raw_weighted_conditional_cost_ratio_percent_decimal','raw_count_sensitivity_ratio_exact',
    'raw_count_sensitivity_ratio_decimal','anchored_slope_percent_exact','anchored_slope_percent_decimal')


def verify_csv(result, path):
    """Check every portable CSV cell against the independently verified JSON."""
    expected = {}
    for group in result['groups']:
        for p in group['policies']:
            key = group['learner'], group['quota_fraction'], group['share_basis'], p['policy']
            row = dict(zip(CSV_COLUMNS[:4],key))
            for name in ('query_share','anchored_pp','raw_pp'):
                row[name+'_exact'] = p[name]['exact']
                row[name+'_decimal'] = p[name]['decimal']
            interval = p['regime']
            row['regime_status'] = interval['status']
            if interval['nonnegative_exists']:
                row['lower_exact'] = interval['lower_exact']
                row['lower_decimal'] = decimal_display(Fraction(interval['lower_exact']))
                row['upper_exact'] = 'inf' if interval['upper_exact'] is None else interval['upper_exact']
                row['upper_decimal'] = 'inf' if interval['upper_exact'] is None else decimal_display(Fraction(interval['upper_exact']))
            else:
                row.update(lower_exact='',upper_exact='',lower_decimal='',upper_decimal='')
            for name in ('lower_included','upper_included','nonnegative_exists','positive_exists','zero_winner','singleton'):
                row[name] = str(interval[name])
            for name in ('pairwise_dominators','duplicate_coordinate_policies','same_share_superior_policies'):
                row[name] = '|'.join(sorted(p[name]))
            row['lower_witnesses'] = '|'.join(sorted(p['boundary_witnesses']['lower']))
            row['upper_witnesses'] = '|'.join(sorted(p['boundary_witnesses']['upper']))
            for name in ('raw_weighted_conditional_cost_ratio_percent','raw_count_sensitivity_ratio','anchored_slope_percent'):
                row[name+'_exact'] = '' if p[name] is None else p[name]['exact']
                row[name+'_decimal'] = '' if p[name] is None else p[name]['decimal']
            expected[key] = row
    with Path(path).open('r',encoding='utf-8',newline='') as handle:
        reader = csv.DictReader(handle)
        demand(reader.fieldnames == list(CSV_COLUMNS), 'Export CSV header differs')
        rows = list(reader)
    demand(bool(rows), 'Export CSV is empty')
    seen = set()
    for row in rows:
        demand(None not in row and all(value is not None for value in row.values()),
               'Export CSV malformed row')
        key = tuple(row[k] for k in CSV_COLUMNS[:4])
        demand(key in expected and key not in seen, 'Export CSV unknown or duplicate row key')
        seen.add(key)
        demand(row == expected[key], f'Export CSV cell differs at {key}')
    demand(seen == set(expected), 'Export CSV missing rows')
    return {'csv_rows':len(rows),'csv_columns':len(CSV_COLUMNS),
            'csv_sha256':sha256(Path(path).read_bytes()).hexdigest()}


def verify_manifest(result, result_path, csv_path, manifest_path, producer_path):
    """Check byte identities and structural provenance, not historical authenticity."""
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'),
                          object_pairs_hook=_unique_json)
    fieldset(manifest, ('format_version','status','source','menu','penalty_domain','group_count',
                       'policy_record_count','files','producer','interpretation'), 'manifest')
    demand(type(manifest['format_version']) is int and manifest['format_version'] == 1,
           'Manifest format version differs')
    demand(manifest['status'] == 'BUILT', 'Manifest status differs')
    def same_typed_value(left, right):
        if type(left) is not type(right):
            return False
        if isinstance(left,dict):
            return set(left) == set(right) and all(same_typed_value(left[k],right[k]) for k in left)
        if isinstance(left,list):
            return len(left) == len(right) and all(same_typed_value(a,b) for a,b in zip(left,right))
        return left == right
    for field in ('source','menu','penalty_domain'):
        demand(same_typed_value(manifest[field],result[field]), f'Manifest {field} differs')
    expected_count = sum(len(g['policies']) for g in result['groups'])
    for field,expected in (('group_count',len(result['groups'])),('policy_record_count',expected_count)):
        demand(type(manifest[field]) is int and manifest[field] == expected, f'Manifest {field} differs')
    result_path, csv_path, producer_path = Path(result_path), Path(csv_path), Path(producer_path)
    demand(result_path.name != csv_path.name, 'Manifest outputs need distinct filenames')
    fieldset(manifest['files'], (result_path.name,csv_path.name), 'manifest files')
    for path in (result_path,csv_path):
        identity=manifest['files'][path.name]
        fieldset(identity, ('sha256','bytes'), 'manifest file identity')
        demand(identity['sha256'] == sha256(path.read_bytes()).hexdigest(), 'Manifest output hash differs')
        demand(type(identity['bytes']) is int and identity['bytes'] == path.stat().st_size,
               'Manifest output size differs')
    producer=manifest['producer']
    fieldset(producer, ('file','sha256','python_version'), 'manifest producer')
    demand(producer['file'] == producer_path.name, 'Manifest producer filename differs')
    demand(producer['sha256'] == sha256(producer_path.read_bytes()).hexdigest(), 'Manifest producer hash differs')
    demand(isinstance(producer['python_version'],str) and bool(producer['python_version'].strip()),
           'Manifest producer Python version is empty')
    interpretation=manifest['interpretation']
    fieldset(interpretation, ('arithmetic','archived_identity_allowance','common_offset','raw_weighted_ratio',
                             'count_ratio','scope','extended7'), 'manifest interpretation')
    demand(all(isinstance(text,str) and bool(text.strip()) for text in interpretation.values()),
           'Manifest interpretation fields must contain text')
    return {'manifest_sha256':sha256(Path(manifest_path).read_bytes()).hexdigest(),
            'manifest_counts_source_menu_domain_checked':True,
            'output_file_byte_identities_checked':True,'producer_current_bytes_match_record':True,
            'producer_python_version_recorded_only':producer['python_version'],
            'interpretation_prose_semantically_verified':False,
            'provenance_limit':'Hashes match supplied local bytes; they do not authenticate historical execution or authorship.'}


def verify(input_path, schema, menu, result_path, *, csv_path=None, manifest_path=None, producer_path=None):
    demand(manifest_path is None or csv_path is not None, 'Manifest verification requires explicit CSV')
    demand(producer_path is None or manifest_path is not None, 'Producer path requires manifest verification')
    source = read_source(input_path, schema, menu)
    def no_constant(value):
        raise VerificationError('Nonfinite JSON constant '+value)
    result = json.loads(Path(result_path).read_text(encoding='utf-8'),
                        object_pairs_hook=_unique_json, parse_constant=no_constant)
    fieldset(result, ('format_version','units','source','menu','penalty_domain','groups'), 'result')
    demand(type(result['format_version']) is int and result['format_version'] == 1, 'Unknown format version')
    fieldset(result['units'], UNITS, 'units')
    fieldset(result['penalty_domain'], DOMAIN, 'penalty domain')
    demand(type(result['units']['decimal_significant_digits']) is int,
           'Decimal precision metadata must be an integer')
    demand(type(result['penalty_domain']['zero_boundary_reported']) is bool,
           'Zero-boundary metadata must be boolean')
    demand(result['units'] == UNITS and result['penalty_domain'] == DOMAIN, 'Units or penalty domain differ')
    fieldset(result['source'], ('sha256','schema','source_rows','path','columns','identity_rounding_allowance_pp'), 'source')
    demand(result['source']['sha256'] == source['sha256'], 'Input SHA256 differs')
    demand(result['source']['schema'] == schema and result['source']['path'] == source['path'], 'Source path/schema differs')
    demand(type(result['source']['source_rows']) is int and result['source']['source_rows'] == source['rows'], 'Source row count differs')
    demand(result['source']['columns'] == source['columns'], 'Source header differs')
    demand(result['source']['identity_rounding_allowance_pp'] == str(ROUNDING), 'Rounding allowance differs')
    fieldset(result['menu'], ('scope','policies'), 'menu')
    demand(result['menu']['scope'] == menu, 'Menu scope differs')
    named_list(result['menu']['policies'], selected_menu(menu), 'menu policies')
    demand(isinstance(result['groups'], list) and bool(result['groups']), 'Result contains no groups')
    expected_groups = source['groups']
    seen = set()
    summaries = []
    for group in result['groups']:
        fieldset(group, ('learner','quota_fraction','country_n','share_basis','baseline_plateau_wedge_pp',
                         'baseline_inverse_fraction','baseline_inverse_origin','policies'), 'group')
        quota = exact_fraction(group['quota_fraction'], 'group quota')
        key = group['learner'], quota, group['share_basis']
        demand(key in expected_groups and key not in seen, 'Unknown or duplicate result group')
        seen.add(key)
        expected = expected_groups[key]
        demand(type(group['country_n']) is int and group['country_n'] == 11, 'Group country_n differs')
        number_object(group['baseline_plateau_wedge_pp'], expected['wedge'], 'plateau wedge')
        number_object(group['baseline_inverse_fraction'], expected['baseline_inverse'], 'baseline inverse')
        origin = 'source_field' if schema == 'h7-aggregate' else 'derived_from_baseline_raw_and_anchor'
        demand(group['baseline_inverse_origin'] == origin, 'Baseline inverse provenance differs')
        label = f'{key[0]}/{key[1]}/{key[2]}'
        summaries.append(verify_group(expected, group['policies'], label))
    demand(seen == set(expected_groups), 'Missing result groups')
    receipt = {'status':'PASS','scope':'Independent source-anchored exact affine-arrangement verification',
            'input_sha256':source['sha256'], 'result_sha256':sha256(Path(result_path).read_bytes()).hexdigest(),
            'schema':schema,'menu':menu,'groups':len(seen),
            'policy_rows':sum(s['policy_rows'] for s in summaries),
            'intersection_knots':sum(s['intersection_knots'] for s in summaries),
            'arrangement_atoms':sum(s['arrangement_atoms'] for s in summaries),
            'selected_exclusion_assumed':False,
            'limits':'Arithmetic on supplied aggregate decimals; no empirical re-fit, uncertainty inference or monetary-cost validation.'}
    if csv_path is not None:
        receipt['csv_verification'] = verify_csv(result,csv_path)
    if manifest_path is not None:
        receipt['manifest_verification'] = verify_manifest(
            result,result_path,csv_path,manifest_path,
            producer_path or Path(__file__).resolve().with_name('phase_regimes.py'))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--schema', choices=tuple(FIELDS), required=True)
    parser.add_argument('--menu', choices=('acquisition6','extended7'), required=True)
    parser.add_argument('--result', type=Path, required=True)
    parser.add_argument('--csv', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--producer', type=Path,
                        help='Current builder file for byte-identity check; defaults to sibling phase_regimes.py')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    receipt = verify(args.input, args.schema, args.menu, args.result,
                     csv_path=args.csv,manifest_path=args.manifest,producer_path=args.producer)
    content = json.dumps(receipt, indent=2, ensure_ascii=False)+'\n'
    if args.out:
        demand(not args.out.exists(), 'Receipt output already exists')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(content, encoding='utf-8')
    print(content, end='')


if __name__ == '__main__':
    try:
        main()
    except (VerificationError, OSError, ValueError, KeyError, TypeError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        raise SystemExit(1)
