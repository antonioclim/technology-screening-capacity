#!/usr/bin/env python3
"""Build and independently verify the unreleased finite-menu extension.

Run from any directory with --output pointing to a new directory outside this
repository. This command uses retained aggregate tables and synthetic checks;
it does not fit models, fetch data or publish a release.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent


def compare_q50(full, subset):
    """Check adapter parity for every exported geometric/scientific value."""
    relevant = ('query_share', 'anchored_pp', 'raw_pp', 'regime',
                'boundary_witnesses', 'pairwise_dominators',
                'duplicate_coordinate_policies', 'same_share_superior_policies',
                'raw_weighted_conditional_cost_ratio_percent',
                'raw_count_sensitivity_ratio', 'anchored_slope_percent')
    def index(data):
        return {(g['learner'], g['share_basis'], p['policy']):
                {k: p[k] for k in relevant}
                for g in data['groups'] if Fraction(g['quota_fraction']) == Fraction(1, 2)
                for p in g['policies']}
    a, b = index(full), index(subset)
    if len(a) != 24 or a != b:
        raise ValueError('The two explicit source adapters disagree at q=0.5')
    return {'status': 'PASS', 'policy_records': 24,
            'compared_fields': list(relevant),
            'scope': 'Exact parity of retained policy coordinates and derived geometry; source lineage differs by design.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('--output must name a new directory')
    if output == REPOSITORY or REPOSITORY in output.parents:
        parser.error('--output must be outside the repository')
    output.mkdir(parents=True)
    (output / 'logs').mkdir()
    receipt = {
        'status': 'RUNNING', 'started_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Candidate unit tests, independent synthetic checks and retained aggregate derivations',
        'python': platform.python_version(), 'platform': platform.platform(),
        'packages': {}, 'commands': [], 'models_fitted': 0,
        'microdata_accessed': False, 'empirical_reexecution': False,
        'publication_performed': False,
        'numerical_contracts': {
            'candidate_inverse': '64*epsilon*max(target, local cumulative case mass); explicit infeasible positive targets and numerical range guards',
            'inherited_checker_label': 'INDEPENDENT_PRIMITIVES.json retains the unmodified historical checker\'s tolerance label and limited synthetic scope. That label does not describe the revised candidate inverse.',
            'targeted_candidate_tests': 'test_capacity_local_tolerance.py and the separately retained independent primitive-review fixtures cover the revised numerical cases.',
        },
    }
    for name in ('numpy', 'pandas'):
        try:
            receipt['packages'][name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            receipt['packages'][name] = None
    receipt_path = output / 'PHASE2_REPRODUCTION_RECEIPT.json'
    def save():
        tmp = receipt_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(tmp, receipt_path)
    def run(label, arguments):
        command = [sys.executable, '-B', *map(str, arguments)]
        process = subprocess.run(command, cwd=REPOSITORY,
                                 env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
                                 capture_output=True)
        for kind, data in (('stdout', process.stdout), ('stderr', process.stderr)):
            (output / 'logs' / f'{label}.{kind}.txt').write_bytes(data)
        receipt['commands'].append({'name': label, 'arguments': list(map(str, arguments)),
                                    'exit_code': process.returncode})
        save()
        if process.returncode:
            raise RuntimeError(f'{label} failed; inspect logs/{label}.stderr.txt')
        print(f'{label}: PASS', flush=True)
    try:
        save()
        run('allocation_tests', ['-m', 'unittest', 'discover', '-s', 'acquisition/software', '-p', 'test*.py', '-v'])
        run('regime_tests', ['-m', 'unittest', 'discover', '-s', 'h7_capacity/tests', '-p', 'test*.py', '-v'])
        run('independent_primitives', [REPOSITORY / 'acquisition/independent/independent_h7.py',
                                      '--synthetic', '--output', output / 'INDEPENDENT_PRIMITIVES.json'])
        run('aggregate_contracts', [HERE / 'check_aggregate_contracts.py',
                                    '--source-repository', REPOSITORY,
                                    '--report', output / 'AGGREGATE_CONTRACTS.json',
                                    '--cost-table', output / 'RAW_COST_SENSITIVITY_R6.csv'])
        source = REPOSITORY / 'reported_results/H7/equal_country_policy_summaries.csv'
        fixture = HERE / 'fixtures/H7_capacity_policy_menu_q50_R6.csv'
        for label, path, schema, menu in (
                ('acquisition6', source, 'h7-aggregate', 'acquisition6'),
                ('extended7', source, 'h7-aggregate', 'extended7'),
                ('q50', fixture, 'h7-q50', 'acquisition6')):
            destination = output / label
            run('build_' + label, [HERE / 'phase_regimes.py', '--input', path,
                                   '--schema', schema, '--menu', menu, '--outdir', destination])
            run('verify_' + label, [HERE / 'verify_phase_regimes.py', '--input', path,
                                    '--schema', schema, '--menu', menu,
                                    '--result', destination / 'phase_regimes.json',
                                    '--csv', destination / 'phase_regimes.csv',
                                    '--manifest', destination / 'phase_regimes_manifest.json',
                                    '--out', destination / 'independent_verification.json'])
        main_result = json.loads((output / 'acquisition6/phase_regimes.json').read_text())
        q50_result = json.loads((output / 'q50/phase_regimes.json').read_text())
        parity = compare_q50(main_result, q50_result)
        (output / 'ADAPTER_PARITY.json').write_text(json.dumps(parity, indent=2) + '\n')
        receipt.update(status='PASS', completed_utc=datetime.now(timezone.utc).isoformat(),
                       adapter_parity=parity,
                       input_hashes={str(p.relative_to(REPOSITORY)): sha256(p.read_bytes()).hexdigest()
                                     for p in (source, fixture)},
                       software_hashes={str(p.relative_to(REPOSITORY)): sha256(p.read_bytes()).hexdigest()
                                        for p in (HERE / 'phase_regimes.py', HERE / 'verify_phase_regimes.py',
                                                  Path(__file__), REPOSITORY / 'acquisition/software/acquisition_primitives.py')})
        save()
        print(json.dumps({'status': 'PASS', 'subprocess_steps': len(receipt['commands']),
                          'q50_adapter_records': parity['policy_records'], 'models_fitted': 0}))
    except Exception as error:
        receipt.update(status='FAILED', reason=str(error))
        save()
        raise


if __name__ == '__main__':
    main()
