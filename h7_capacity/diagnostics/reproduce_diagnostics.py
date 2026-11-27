#!/usr/bin/env python3
"""Reproduce the finite-menu, country-omission and selector analyses from aggregates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'input'
METHODS = ROOT / 'methods'
sys.path.insert(0, str(METHODS))
from selector_diagnostics import check_local_replay, selector_results


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(script, *args):
    subprocess.run([sys.executable, '-B', str(METHODS / script), *map(str, args)], check=True, stdout=subprocess.DEVNULL)


def check_inputs_and_references():
    provenance = json.loads((ROOT / 'provenance.json').read_text(encoding='utf-8'))
    expected_inputs = provenance['inputs']
    actual_inputs = {p.name: sha256(p) for p in INPUT.glob('*.csv')}
    if actual_inputs != {name: spec['sha256'] for name, spec in expected_inputs.items()}:
        raise ValueError('Aggregate input inventory or SHA-256 differs from the archived projection')
    reference = ROOT / 'reference'
    present = {p.relative_to(reference).as_posix() for p in reference.rglob('*.csv')}
    required = set(('acquisition6/phase_regimes.csv', 'extended7/phase_regimes.csv', 'country_omission/country_deletion_menu_intervals.csv', 'country_omission/country_deletion_menu_sequences.csv', 'selector/band_eligibility.csv', 'selector/learner_quota_mean_losses.csv', 'selector/primary_choices_and_yield_losses.csv'))
    if present != required:
        raise ValueError(f'Reference CSV inventory differs: missing={sorted(required-present)}, extra={sorted(present-required)}')


def calculate(directory, local_run):
    check_inputs_and_references()
    source = INPUT / 'equal_country_policy_summaries.csv'
    for menu in ('acquisition6', 'extended7'):
        path = directory / menu
        run('phase_regimes.py', '--input', source, '--schema', 'h7-aggregate', '--menu', menu, '--outdir', path)
        run('verify_phase_regimes.py', '--input', source, '--schema', 'h7-aggregate', '--menu', menu,
            '--result', path/'phase_regimes.json', '--csv', path/'phase_regimes.csv',
            '--manifest', path/'phase_regimes_manifest.json', '--out', path/'independent_check.json')
    deletion = directory/'country_omission'
    run('country_deletion_sensitivity.py', '--input', INPUT/'country_policy_results.csv', '--outdir', deletion)
    receipt = json.loads((deletion/'FRONTIER_SENSITIVITY_RECEIPT.json').read_text())
    frontier = {field:receipt[field] for field in ('menus_checked','interval_rows','deletion_menus','changed_sequences','selected_supported_menus')}
    selector = directory/'selector'; selector.mkdir()
    diagnostics = selector_results(INPUT/'country_policy_results.csv', INPUT/'selector_validation_means.csv', selector)
    result = {'frontier':frontier,'selector':diagnostics,'input_sha256':{p.name:sha256(p) for p in sorted(INPUT.glob('*.csv'))}}
    if local_run is not None:
        result['local_H7_outputs'] = check_local_replay(local_run, INPUT)
    reference = ROOT/'reference'
    matches = []
    for expected in sorted(reference.rglob('*.csv')):
        relative = expected.relative_to(reference)
        if sha256(expected) != sha256(directory/relative):
            raise ValueError(f'Recomputed CSV differs from archived reference: {relative}')
        matches.append(relative.as_posix())
    if not matches:
        raise ValueError('No reference CSVs found')
    result['reference_CSVs_verified'] = matches
    (directory/'diagnostics.json').write_text(json.dumps(result, indent=2)+'\n',encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='A new output directory outside this package')
    parser.add_argument('--h7-run', type=Path, help='Optional folder containing locally reproduced H7 CSV outputs')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output == ROOT or ROOT in output.parents:
        parser.error('Provide a new output directory outside the extracted package')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='h7_reproduction_') as tmp:
        staging = Path(tmp)/'results'; staging.mkdir()
        result = calculate(staging, args.h7_run.resolve() if args.h7_run else None)
        if output.exists():
            raise FileExistsError(output)
        os.rename(staging, output)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
