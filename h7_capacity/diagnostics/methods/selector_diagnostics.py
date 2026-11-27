"""Reconstruct selector comparisons from cross-country means and country yields."""
import csv
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

BAND_POLICY = {'0': 'B', '0.1': 'Band_0.1', '0.25': 'Band_0.25', '0.5': 'Band_0.5', '1': 'Full'}
INNER_FIELDS = [f'inner_mean_r_{band}' for band in BAND_POLICY]
SELECTOR_FIELDS = ['outer_heldout', 'family', 'quota', 'inner_country_n', *INNER_FIELDS]
FAMILIES = ('logistic', 'tree')
QUOTAS = ('0.2', '0.35', '0.5', '0.75')
THRESHOLD = Fraction('0.25') + Fraction('1e-12')
YIELD = 'cases_per_100_expected_contacts'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(path):
    with Path(path).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def write_rows(path, rows):
    with Path(path).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)


def keyed(rows, keys):
    records = {tuple(row[key] for key in keys): row for row in rows}
    require(len(records) == len(rows), 'Duplicate reporting key')
    return records


def mean(values):
    values = tuple(values)
    return sum(values, Fraction()) / len(values)


def choose(losses):
    return next(band for band in BAND_POLICY if losses[band] <= THRESHOLD)


def selector_results(country_path, selectors_path, output):
    results = keyed(read_rows(country_path), ('family', 'quota', 'country', 'policy'))
    selectors = keyed(read_rows(selectors_path), ('outer_heldout', 'family', 'quota'))
    countries = sorted({key[2] for key in results})
    require(len(countries) == 11, 'The H7 report contains eleven primary reporting countries')
    require(set(selectors) == set(product([*countries, 'SECONDARY'], FAMILIES, QUOTAS)), 'Incomplete selector grid')
    require(len(results) == 616, 'Unexpected country reporting grid')
    details, comparisons = [], []
    for family, quota in product(FAMILIES, QUOTAS):
        def y(country, policy):
            return Fraction(results[family, quota, country, policy][YIELD])
        for held in countries:
            inner = selectors[held, family, quota]
            require(inner['inner_country_n'] == '10', 'Primary selectors use ten validation countries')
            frozen = {band: mean(y(c, 'Full') - y(c, policy) for c in countries if c != held)
                      for band, policy in BAND_POLICY.items()}
            nested = {band: Fraction(inner['inner_mean_r_1']) - Fraction(inner[f'inner_mean_r_{band}']) for band in BAND_POLICY}
            band, alternative = choose(nested), choose(frozen)
            require(abs(y(held, BAND_POLICY[band]) - y(held, 'Selected')) < Fraction('5e-12'), 'Selected yield differs from chosen band')
            observed = y(held, 'Full') - y(held, 'Selected')
            details.append({'family': family, 'quota': quota, 'outer_country': held, 'nested_choice': band,
                            'frozen_choice': alternative, 'choice_changed': band != alternative,
                            'heldout_Full_minus_Selected': float(observed), 'exceeds_inner_tolerance': observed > THRESHOLD})
            for band in BAND_POLICY:
                comparisons.append({'family': family, 'quota': quota, 'outer_country': held, 'nominal_band': band,
                                    'nested_loss': float(nested[band]), 'frozen_loss': float(frozen[band]),
                                    'nested_minus_frozen': float(nested[band] - frozen[band]),
                                    'eligibility_changed': (nested[band] <= THRESHOLD) != (frozen[band] <= THRESHOLD)})
    interior = [r for r in comparisons if r['nominal_band'] in ('0.1', '0.25', '0.5')]
    grouped = []
    for fam, q in product(FAMILIES, QUOTAS):
        sub = [r for r in details if (r['family'], r['quota']) == (fam, q)]
        losses = [Fraction(results[fam,q,r['outer_country'],'Full'][YIELD]) - Fraction(results[fam,q,r['outer_country'],'Selected'][YIELD]) for r in sub]
        grouped.append({'family': fam, 'quota': q, 'country_count':len(losses),'mean_Full_minus_Selected':float(mean(losses)),
                        'max_Full_minus_Selected':float(max(losses)), 'count_exceeding_tolerance':sum(x > THRESHOLD for x in losses)})
    write_rows(output / 'band_eligibility.csv', comparisons)
    write_rows(output / 'primary_choices_and_yield_losses.csv', details)
    write_rows(output / 'learner_quota_mean_losses.csv', grouped)
    return {'primary_decisions':len(details), 'different_choices':sum(r['choice_changed'] for r in details),
            'interior_band_comparisons':len(interior), 'different_interior_eligibility':sum(r['eligibility_changed'] for r in interior),
            'primary_losses_exceeding_tolerance':sum(r['exceeds_inner_tolerance'] for r in details),
            'learner_quota_groups':len(grouped), 'group_mean_losses_exceeding_tolerance':sum(r['mean_Full_minus_Selected'] > THRESHOLD for r in grouped)}


def check_local_replay(directory, inputs):
    """Compare supplied means to a locally generated H7 run and compute secondary counts."""
    from hashlib import sha256
    import json
    provenance = json.loads((inputs.parent / 'provenance.json').read_text(encoding='utf-8'))
    profiles = provenance['local_H7_replay_profiles']
    names = sorted(profiles['historical'])
    received = {name: sha256((directory/name).read_bytes()).hexdigest() for name in names}
    profile = next((label for label, expected in profiles.items() if received == expected), None)
    if profile is None:
        # Preserve the original check for a separately generated result set whose
        # two published public summary tables agree exactly with the archive.
        public_names = ('country_policy_results.csv', 'equal_country_policy_summaries.csv')
        require(all(received[name] == sha256((inputs/name).read_bytes()).hexdigest() for name in public_names),
                'Local H7 tables match neither recorded run nor the published aggregate-input checksums')
        profile = 'independent_matching_public_aggregates'
    selectors = read_rows(directory/'selector_decisions.csv')
    published = read_rows(inputs/'selector_validation_means.csv')
    labels = ('outer_heldout', 'family', 'quota')
    pmap = keyed(published, labels)
    lmap = keyed(selectors, labels)
    require(set(pmap) == set(lmap), 'Selector rows differ from the reference projection')
    for key, row in lmap.items():
        require(row['inner_country_n'] == pmap[key]['inner_country_n'], 'Selector country count differs')
        for field in INNER_FIELDS:
            stored, computed = pmap[key][field], row[field]
            if profile != 'corrected':
                require(stored == computed, 'Historical selector string differs from the reference projection')
            else:
                require(abs(Fraction(stored)-Fraction(computed)) < Fraction('5e-12'), 'Corrected selector yield differs from the reference projection')
    validation = read_rows(directory/'inner_validation_results.csv'); grouped = defaultdict(lambda: defaultdict(list))
    for r in validation:
        grouped[r['outer_heldout'],r['family'],r['quota'],r['nominal_band']][r['country']].append(Fraction(r['yield']))
    validated = 0
    for r in selectors:
        held,fam,q = r['outer_heldout'],r['family'],r['quota']
        means = {}
        for band in BAND_POLICY:
            countries = grouped[held,fam,q,band]
            require(len(countries)==int(r['inner_country_n']) and held not in countries, 'Inner reporting country membership differs')
            means[band] = mean(mean(sources) for sources in countries.values())
            require(abs(means[band]-Fraction(r[f'inner_mean_r_{band}']))<Fraction('5e-12'), 'Local cross-country validation mean differs')
            validated+=1
        require(choose({b:means['1']-v for b,v in means.items()})==r['selected_nominal_band'], 'Local selector choice differs')
    secondary = [r for r in read_rows(directory/'source_policy_results.csv') if r['route']=='secondary_targets' and r['policy'] in ('Full','Selected')]
    sec = keyed(secondary,('source','family','quota','policy'))
    expected = set(product(('BurkinaFaso','Cambodia'),FAMILIES,QUOTAS,('Full','Selected')))
    require(set(sec)==expected, 'Incomplete secondary result grid')
    losses = [Fraction(sec[source,fam,q,'Full'][YIELD]) - Fraction(sec[source,fam,q,'Selected'][YIELD]) for source,fam,q in product(('BurkinaFaso','Cambodia'),FAMILIES,QUOTAS)]
    return {'authenticated_local_profile':profile,'inner_source_rows_read':len(validation),'cross_country_mean_checks':validated,'selectors_checked':len(selectors),
            'secondary_evaluations':len(losses),'secondary_losses_exceeding_tolerance':sum(loss>THRESHOLD for loss in losses)}
