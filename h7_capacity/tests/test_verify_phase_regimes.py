"""Adversarial source and result mutations for the independent verifier.

The complete synthetic fixture has analytically specified intervals; it does
not call the builder or the verifier's arrangement algorithm to fabricate its
answers. Selected is allowed to win in a second fixture.
"""
from copy import deepcopy
import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('independent_verifier', HERE/'verify_phase_regimes.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def number(q):
    with localcontext() as ctx:
        ctx.prec = 40
        d = format(Decimal(q.numerator)/Decimal(q.denominator), 'f')
    return {'exact':str(q),'decimal':d}


def fixture(folder, selected_wins=False, extended=False):
    values = {'B':(F(0),F(0)), 'Band_0.1':(F(1,10),F(1)),
              'Band_0.25':(F(1,4),F(2)), 'Band_0.5':(F(1,2),F(3)),
              'Full':(F(1),F(4)), 'Selected':(F(3,4), F(5) if selected_wins else F(5,2)),
              'SectorFixed':(F(1),F(7,2))}
    intervals = {'B':(F(10),None),'Band_0.1':(F(20,3),F(10)),
                 'Band_0.25':(F(6) if selected_wins else F(4), F(20,3)),
                 'Band_0.5':None if selected_wins else (F(2),F(4)),
                 'Full':None if selected_wins else (F(0),F(2)),
                 'Selected':(F(0),F(6)) if selected_wins else None,
                 'SectorFixed':None}
    menu = v.ALL_POLICIES if extended else v.BASE_MENU
    scope = 'extended7' if extended else 'acquisition6'
    fields = list(v.FIELDS['h7-aggregate'])
    rows, originals = [], {}
    for family in v.FAMILIES:
        for quota in v.QUOTAS:
            for policy in v.ALL_POLICIES:
                share,a = values[policy]
                b = quota-F(1,1000)
                raw = a-F(1,10)
                row = dict(zip(fields, (family, number(quota)['decimal'], policy, '11',
                                        number(share)['decimal'],number(share)['decimal'],
                                        number(raw)['decimal'], number(a)['decimal'],
                                        number(b)['decimal'], number(quota+raw/100)['decimal'])))
                rows.append(row)
                originals[family,quota,policy] = row,len(rows)+1
    source = folder/'source.csv'
    with source.open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle, fieldnames=fields);writer.writeheader();writer.writerows(rows)
    result = {'format_version':1,'units':dict(v.UNITS),
              'source':{'sha256':sha256(source.read_bytes()).hexdigest(),'schema':'h7-aggregate',
                        'source_rows':56,'path':str(source.resolve()),'columns':fields,
                        'identity_rounding_allowance_pp':'1/200000000000'},
              'menu':{'scope':scope,'policies':list(menu)},'penalty_domain':dict(v.DOMAIN),'groups':[]}
    for family in v.FAMILIES:
        for quota in v.QUOTAS:
            for basis in ('weighted_mass','establishment_count'):
                group = {'learner':family,'quota_fraction':str(quota),'country_n':11,
                         'share_basis':basis,'baseline_plateau_wedge_pp':number(F(1,10)),
                         'baseline_inverse_fraction':number(quota-F(1,1000)),
                         'baseline_inverse_origin':'source_field','policies':[]}
                for policy in menu:
                    share,a = values[policy];raw=a-F(1,10);interval=intervals[policy]
                    row,line = originals[family,quota,policy]
                    nonempty=interval is not None
                    regime={'status':'nonempty' if nonempty else 'empty','nonnegative_exists':nonempty,
                            'positive_exists':nonempty,'zero_winner':nonempty and interval[0]==0,
                            'singleton':False,'lower_included':nonempty,
                            'upper_included':nonempty and interval[1] is not None}
                    if nonempty:
                        regime.update(lower_exact=str(interval[0]),upper_exact=None if interval[1] is None else str(interval[1]))
                    witnesses={'lower':[],'upper':[]}
                    if nonempty:
                        for label,r in zip(('lower','upper'),interval):
                            if r is not None:
                                witnesses[label]=sorted(p for p in menu if p!=policy and values[p][1]-r*values[p][0]==a-r*share)
                    record={'policy':policy,'query_share':number(share),'anchored_pp':number(a),
                            'raw_pp':number(raw),'regime':regime,'boundary_witnesses':witnesses,
                            'pairwise_dominators':sorted(p for p in menu if p!=policy and values[p][0]<=share and values[p][1]>=a and values[p]!=(share,a)),
                            'duplicate_coordinate_policies':sorted(p for p in menu if p!=policy and values[p]==(share,a)),
                            'same_share_superior_policies':sorted(p for p in menu if p!=policy and values[p][0]==share and values[p][1]>a),
                            'source_fields':row,'source_row_number':line,
                            'raw_weighted_conditional_cost_ratio_percent':number(raw/share) if share and basis=='weighted_mass' else None,
                            'raw_count_sensitivity_ratio':number(raw/share) if share and basis=='establishment_count' else None,
                            'anchored_slope_percent':number(a/share) if share else None}
                    group['policies'].append(record)
                result['groups'].append(group)
    target=folder/'result.json';target.write_text(json.dumps(result),encoding='utf-8')
    return source,target,result,rows,scope


class ArrangementTests(unittest.TestCase):
    def test_zero_only_boundary_is_not_positive_regime(self):
        regimes,_,_,_=v.arrangement({'low':(F(0),F(0)),'high':(F(1),F(0))})
        self.assertEqual(regimes,{'low':(F(0),None),'high':(F(0),F(0))})

    def test_positive_singleton_and_equal_slope_duplicates(self):
        points={'low':(F(0),F(0)),'mid':(F(1,2),F(1)),
                'mid_copy':(F(1,2),F(1)),'high':(F(1),F(2)),
                'inferior':(F(1,2),F(0))}
        regimes,winners,_,_=v.arrangement(points)
        self.assertEqual(regimes['mid'],(F(2),F(2)))
        self.assertEqual(regimes['mid_copy'],(F(2),F(2)))
        self.assertEqual(winners(F(2)),{'low','mid','mid_copy','high'})
        self.assertIsNone(regimes['inferior'])

    def test_tiny_regime_not_lost_to_tolerance_or_dense_grid(self):
        eps=F(1,10**30)
        points={'B':(F(0),F(0)),'middle':(F(1,2),F(1)+eps),'Full':(F(1),F(2))}
        intervals,_,_,_=v.arrangement(points)
        self.assertEqual(intervals['middle'],(F(2)-2*eps,F(2)+2*eps))

    def test_empty_core_menu_is_rejected(self):
        with self.assertRaises(v.VerificationError):v.arrangement({})


class SourceAnchoredTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
        self.source,self.target,self.result,self.rows,self.scope=fixture(self.folder)
    def tearDown(self):self.temp.cleanup()
    def run_verifier(self):return v.verify(self.source,'h7-aggregate',self.scope,self.target)
    def write_result(self,result):self.target.write_text(json.dumps(result),encoding='utf-8')

    def test_hand_derived_complete_fixture(self):
        receipt=self.run_verifier()
        self.assertEqual(receipt['groups'],16);self.assertEqual(receipt['policy_rows'],96)

    def test_selected_winning_is_accepted_not_universal_exclusion(self):
        self.source,self.target,self.result,self.rows,self.scope=fixture(self.folder,selected_wins=True)
        self.assertEqual(self.run_verifier()['status'],'PASS')

    def test_seven_policy_complete_menu(self):
        self.source,self.target,self.result,self.rows,self.scope=fixture(self.folder,extended=True)
        self.assertEqual(self.run_verifier()['policy_rows'],112)

    def test_result_mutations_are_rejected(self):
        mutations={
            'empty_groups':lambda x:x.update(groups=[]),
            'missing_group':lambda x:x['groups'].pop(),
            'duplicate_group':lambda x:x['groups'].append(deepcopy(x['groups'][0])),
            'unknown_group':lambda x:x['groups'][0].update(learner='unknown'),
            'missing_policy':lambda x:x['groups'][0]['policies'].pop(),
            'duplicate_policy':lambda x:x['groups'][0]['policies'].append(deepcopy(x['groups'][0]['policies'][0])),
            'unknown_policy':lambda x:x['groups'][0]['policies'][0].update(policy='rogue'),
            'coordinate':lambda x:x['groups'][0]['policies'][1]['query_share'].update(exact='1/9'),
            'decimal_only':lambda x:x['groups'][0]['policies'][1]['anchored_pp'].update(decimal='1.0001'),
            'lower_endpoint':lambda x:x['groups'][0]['policies'][0]['regime'].update(lower_exact='9'),
            'unbounded_endpoint':lambda x:x['groups'][0]['policies'][0]['regime'].update(upper_exact='1000'),
            'domain_flag':lambda x:x['groups'][0]['policies'][0]['regime'].update(positive_exists=False),
            'unknown_flag':lambda x:x['groups'][0]['policies'][0]['regime'].update(safe=True),
            'numeric_boolean':lambda x:x['groups'][0]['policies'][0]['regime'].update(positive_exists=1),
            'zero_flag':lambda x:x['groups'][0]['policies'][0]['regime'].update(zero_winner=True),
            'witness':lambda x:x['groups'][0]['policies'][0]['boundary_witnesses'].update(lower=[]),
            'self_witness':lambda x:x['groups'][0]['policies'][0]['boundary_witnesses'].update(lower=['B','Band_0.1']),
            'dominance':lambda x:x['groups'][0]['policies'][-1].update(pairwise_dominators=[]),
            'source_hash':lambda x:x['source'].update(sha256='0'*64),
            'source_schema':lambda x:x['source'].update(schema='h7-q50'),
            'source_count':lambda x:x['source'].update(source_rows=55),
            'source_fields':lambda x:x['groups'][0]['policies'][0]['source_fields'].update(country_n='10'),
            'row_number':lambda x:x['groups'][0]['policies'][0].update(source_row_number=1000),
            'cost_units':lambda x:x['groups'][0]['policies'][1].update(raw_count_sensitivity_ratio=number(F(9))),
            'negative_bound':lambda x:x['groups'][0]['policies'][0]['regime'].update(lower_exact='-1'),
            'unknown_field':lambda x:x.update(approved=True),
            'wedge':lambda x:x['groups'][0]['baseline_plateau_wedge_pp'].update(exact='1/5'),
            'domain_numeric_boolean':lambda x:x['penalty_domain'].update(zero_boundary_reported=1),
            'precision_float':lambda x:x['units'].update(decimal_significant_digits=40.0),
        }
        for name,mutation in mutations.items():
            with self.subTest(mutation=name):
                result=deepcopy(self.result);mutation(result);self.write_result(result)
                with self.assertRaises(v.VerificationError):self.run_verifier()

    def test_source_mutations_even_rehashed_are_rejected(self):
        mutations={
            'empty':lambda rows:rows.clear(),
            'missing':lambda rows:rows.pop(),
            'duplicate':lambda rows:rows.append(deepcopy(rows[0])),
            'unknown_policy':lambda rows:rows[0].update(policy='rogue'),
            'unknown_family':lambda rows:rows[0].update(family='rogue'),
            'nan':lambda rows:rows[0].update(query_weight_fraction_mean='NaN'),
            'inf':lambda rows:rows[0].update(anchored_B_capacity_difference_pp_mean='Infinity'),
            'negative_share':lambda rows:rows[0].update(query_firm_fraction_mean='-0.1'),
            'out_of_range_share':lambda rows:rows[0].update(query_weight_fraction_mean='1.1'),
            'country_n':lambda rows:rows[0].update(country_n='10'),
            'raw_identity':lambda rows:rows[0].update(raw_B_capacity_difference_pp_mean='8'),
            'anchored_identity':lambda rows:rows[1].update(anchored_B_capacity_difference_pp_mean='8'),
            'changed_valid_coordinate':lambda rows:rows[1].update(query_weight_fraction_mean='0.11'),
        }
        for name,mutation in mutations.items():
            with self.subTest(mutation=name):
                rows=deepcopy(self.rows);mutation(rows)
                with self.source.open('w',encoding='utf-8',newline='') as handle:
                    writer=csv.DictWriter(handle,fieldnames=v.FIELDS['h7-aggregate']);writer.writeheader();writer.writerows(rows)
                result=deepcopy(self.result);result['source']['sha256']=sha256(self.source.read_bytes()).hexdigest()
                self.write_result(result)
                with self.assertRaises(v.VerificationError):self.run_verifier()

    def test_json_duplicate_keys_and_nonfinite_constants_are_rejected(self):
        for text in ('{"format_version":1,"format_version":1}', '{"value":NaN}'):
            with self.subTest(text=text):
                self.target.write_text(text)
                with self.assertRaises(v.VerificationError):self.run_verifier()

    def test_schema_and_menu_are_explicit(self):
        with self.assertRaises(v.VerificationError):v.read_source(self.source,'auto','acquisition6')
        with self.assertRaises(v.VerificationError):v.read_source(self.source,'h7-aggregate','default')
        with self.assertRaises(v.VerificationError):v.read_source(self.source,'h7-q50','extended7')

    def test_duplicate_or_missing_source_header_is_rejected(self):
        original=self.source.read_text()
        header,body=original.split('\n',1)
        for altered in (header+',country_n\n'+body, header.replace('family,','')+'\n'+body):
            with self.subTest(header=altered.splitlines()[0]):
                self.source.write_text(altered)
                with self.assertRaises(v.VerificationError):v.read_source(self.source,'h7-aggregate','acquisition6')

    def test_archived_q50_source_coordinates_match_aggregate_exactly(self):
        repo=HERE.parent
        aggregate=v.read_source(repo/'reported_results/H7/equal_country_policy_summaries.csv','h7-aggregate','acquisition6')
        q50=v.read_source(HERE/'fixtures/H7_capacity_policy_menu_q50_R6.csv','h7-q50','acquisition6')
        for key,group in q50['groups'].items():
            other=aggregate['groups'][key]
            self.assertEqual(group['wedge'],other['wedge'])
            self.assertLessEqual(100*abs(group['baseline_inverse']-other['baseline_inverse']),v.ROUNDING)
            for policy,point in group['points'].items():
                for field in ('share','a','r'):
                    self.assertEqual(point[field],other['points'][policy][field])

    def build_companions(self):
        # Integration fixture: the verifier remains independent and imports no builder.
        outside=tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        directory=Path(outside.name)/'built'
        command=[sys.executable,str(HERE/'phase_regimes.py'),'--input',str(self.source),
                 '--schema','h7-aggregate','--menu','acquisition6','--outdir',str(directory)]
        subprocess.run(command,check=True,capture_output=True,text=True)
        paths={'result':directory/'phase_regimes.json','csv':directory/'phase_regimes.csv',
               'manifest':directory/'phase_regimes_manifest.json'}
        return paths

    def verify_companions(self,paths):
        return v.verify(self.source,'h7-aggregate','acquisition6',paths['result'],
                        csv_path=paths['csv'],manifest_path=paths['manifest'])

    def test_complete_export_bundle_verifies(self):
        paths=self.build_companions()
        receipt=self.verify_companions(paths)
        self.assertEqual(receipt['csv_verification']['csv_rows'],96)
        self.assertTrue(receipt['manifest_verification']['producer_current_bytes_match_record'])
        self.assertFalse(receipt['manifest_verification']['interpretation_prose_semantically_verified'])

    def test_csv_semantic_mutations_are_rejected_even_with_updated_manifest_hash(self):
        paths=self.build_companions()
        original_manifest=json.loads(paths['manifest'].read_text())
        with paths['csv'].open(newline='') as handle:
            reader=csv.DictReader(handle);headers=reader.fieldnames;original=list(reader)
        mutations={
            'cell':lambda rows:rows[0].update(lower_decimal='0'),
            'missing':lambda rows:rows.pop(),
            'duplicate':lambda rows:rows.append(deepcopy(rows[0])),
            'unknown_key':lambda rows:rows[0].update(policy='unknown'),
            'boolean':lambda rows:rows[0].update(positive_exists='1'),
            'undefined_ratio':lambda rows:rows[0].update(raw_count_sensitivity_ratio_exact='0'),
        }
        for name,mutate in mutations.items():
            with self.subTest(mutation=name):
                rows=deepcopy(original);mutate(rows)
                with paths['csv'].open('w',newline='') as handle:
                    writer=csv.DictWriter(handle,fieldnames=headers);writer.writeheader();writer.writerows(rows)
                manifest=deepcopy(original_manifest)
                manifest['files'][paths['csv'].name]={'sha256':sha256(paths['csv'].read_bytes()).hexdigest(),
                                                     'bytes':paths['csv'].stat().st_size}
                paths['manifest'].write_text(json.dumps(manifest))
                with self.assertRaises(v.VerificationError):self.verify_companions(paths)
        paths['csv'].write_text('wrong_header\nvalue\n')
        with self.assertRaises(v.VerificationError):self.verify_companions(paths)

    def test_manifest_identity_and_structural_mutations_are_rejected(self):
        paths=self.build_companions();original=json.loads(paths['manifest'].read_text())
        mutations={
            'group_count':lambda x:x.update(group_count=0),
            'row_count':lambda x:x.update(policy_record_count=95),
            'status':lambda x:x.update(status='PASS'),
            'source':lambda x:x['source'].update(sha256='0'*64),
            'source_count_float':lambda x:x['source'].update(source_rows=56.0),
            'menu':lambda x:x['menu'].update(scope='extended7'),
            'domain':lambda x:x['penalty_domain'].update(positive='r>=0'),
            'domain_numeric_boolean':lambda x:x['penalty_domain'].update(zero_boundary_reported=1),
            'file_hash':lambda x:x['files']['phase_regimes.csv'].update(sha256='0'*64),
            'file_bytes':lambda x:x['files']['phase_regimes.json'].update(bytes=0),
            'missing_file':lambda x:x['files'].pop('phase_regimes.csv'),
            'extra_file':lambda x:x['files'].update(extra={'sha256':'0'*64,'bytes':0}),
            'producer_hash':lambda x:x['producer'].update(sha256='0'*64),
            'producer_name':lambda x:x['producer'].update(file='other.py'),
            'empty_interpretation':lambda x:x['interpretation'].update(scope=''),
        }
        for name,mutate in mutations.items():
            with self.subTest(mutation=name):
                changed=deepcopy(original);mutate(changed);paths['manifest'].write_text(json.dumps(changed))
                with self.assertRaises(v.VerificationError):self.verify_companions(paths)

    def test_manifest_requires_explicit_csv_and_producer_requires_manifest(self):
        with self.assertRaises(v.VerificationError):
            v.verify(self.source,'h7-aggregate','acquisition6',self.target,manifest_path=self.folder/'manifest.json')
        with self.assertRaises(v.VerificationError):
            v.verify(self.source,'h7-aggregate','acquisition6',self.target,producer_path=HERE/'phase_regimes.py')


if __name__=='__main__':unittest.main()
