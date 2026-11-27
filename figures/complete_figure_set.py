"""Assemble the capacity and country-deletion figures beside the six original plots."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CAPACITY = HERE.parent / 'h7_capacity'
DIAGNOSTICS = CAPACITY / 'diagnostics'
S5_REFERENCE_EXPORTS = {
    'pdf': 'ac2ee9dd61c83b8c19252b1f343b761d69886a20c01460fb4a4a2a1f3feb2e43',
    'png': '522b4052fa0920431af98c6dd0cd44db8579a0ff4de4c44f8a32638f7d81ef73',
}


def complete(stage, output, execute, atomic, native_export):
    native_available = shutil.which('soffice') is not None and shutil.which('pdftoppm') is not None
    if native_export and not native_available:
        raise RuntimeError('Native export needs LibreOffice Draw (soffice) and Poppler (pdftoppm).')
    # Both archived input summaries carry the exact references used by the publication.
    inputs = DIAGNOSTICS / 'input'
    pins = json.loads((DIAGNOSTICS / 'provenance.json').read_text())['inputs']
    for name in ['country_policy_results.csv', 'equal_country_policy_summaries.csv']:
        actual = sha256((inputs / name).read_bytes()).hexdigest()
        if actual != pins[name]['sha256']:
            raise ValueError(f'Figure input differs from the archived aggregate: {name}')
    cap = stage / 'capacity'
    execute([CAPACITY / 'build_h7_capacity.py', '--input', inputs / 'equal_country_policy_summaries.csv',
             '--output', cap], output / 'receipts/capacity_build')
    execute([CAPACITY / 'verify_h7_capacity.py', '--input', inputs / 'equal_country_policy_summaries.csv',
             '--derived', cap, '--report', output / 'receipts/capacity.json'],
            output / 'receipts/capacity_verify')
    omissions = stage / 'deletions'
    execute([DIAGNOSTICS / 'methods/country_deletion_sensitivity.py', '--input', inputs / 'country_policy_results.csv',
             '--outdir', omissions], output / 'receipts/country_deletions')
    table = 'country_deletion_menu_intervals.csv'
    if (omissions / table).read_bytes() != (DIAGNOSTICS / 'reference/country_omission' / table).read_bytes():
        raise ValueError('Country omission intervals differ from the archived reference.')
    s5 = stage / 's5'
    args = [DIAGNOSTICS / 'build_figure_s5.py', omissions / table, s5]
    if native_available:
        args.append('--native-export')
    execute(args, output / 'receipts/s5_build')
    if (s5 / 'Figure_S5.svg').read_bytes() != (HERE / 'editable_svg/Figure_S5.svg').read_bytes():
        raise ValueError('Reconstructed Figure S5 SVG differs from the archived edition.')
    origins = {}
    for ext, directory in [('png','preview_png'),('pdf','vector_pdf'),('svg','editable_svg'),('odg','native_odg')]:
        f3 = cap / f'Figure_3_capacity_q50.{ext}'
        atomic(output / ext / f'Figure_3.{ext}', f3.read_bytes())
        f5 = s5 / f'Figure_S5.{ext}'
        if f5.exists():
            origins[ext] = 'reconstructed from the country-deletion table'
        elif not native_available and ext in ('png','pdf'):
            f5 = HERE / directory / f'Figure_S5.{ext}'
            if sha256(f5.read_bytes()).hexdigest() != S5_REFERENCE_EXPORTS[ext]:
                raise ValueError(f'Bundled S5 {ext.upper()} differs from its checked reference hash.')
            origins[ext] = 'bundled reference export; native renderer unavailable'
        else:
            raise FileNotFoundError(f5)
        atomic(output / ext / f'Figure_S5.{ext}', f5.read_bytes())
    for drawing in sorted((HERE / 'native_odg').glob('*.odg')):
        target = output / 'odg' / drawing.name
        if not target.exists():
            atomic(target, drawing.read_bytes())
    if native_export:
        native = output / 'native_pdf'
        native.mkdir()
        with TemporaryDirectory(prefix='papere-draw-') as profile:
            subprocess.run(['soffice','-env:UserInstallation='+Path(profile).as_uri(),'--headless',
                            '--convert-to','pdf:draw_pdf_Export','--outdir',str(native),
                            *map(str,sorted((output/'odg').glob('*.odg')))], check=True)
        expected = {p.stem for p in (output/'odg').glob('*.odg')}
        produced = {p.stem for p in native.glob('*.pdf') if p.stat().st_size > 0}
        if len(expected) != 8 or produced != expected:
            raise ValueError('Incomplete native eight-figure PDF export.')
    return {'Figure_S5':origins,'all_eight_native_pdf_exports':native_export,
            'native_drawings':'Figures 3 and S5 regenerated; the other six are the bundled editable sources.',
            'additional_input_sha256':{n:pins[n]['sha256'] for n in ('country_policy_results.csv','equal_country_policy_summaries.csv')}}
