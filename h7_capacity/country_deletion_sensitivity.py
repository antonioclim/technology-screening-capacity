#!/usr/bin/env python3
"""Exact, descriptive menu sensitivity to deleting a reporting country.

No model is fitted, no selector is changed and no sampling interval is estimated.
Decimal country aggregates are read as exact rational inputs. India is already
one reporting country in the source and is deleted as one unit.
"""
import argparse,csv,hashlib,json
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path

MENU6=('B','Band_0.1','Band_0.25','Band_0.5','Full','Selected')
MENU7=(*MENU6,'SectorFixed')

def val(s):
    d=Decimal(s)
    if not d.is_finite() or s!=s.strip(): raise ValueError('Non-finite or padded input')
    return F(d)

def solve(points):
    """Pairwise inequalities; returns all exact closed optimality intervals."""
    out={}
    for p,(x,y) in points.items():
        lo,hi,impossible=F(0),None,False
        for k,(a,b) in points.items():
            if x==a:
                if y<b: impossible=True
            elif x>a:
                edge=(y-b)/(x-a);hi=edge if hi is None else min(hi,edge)
            else:lo=max(lo,(b-y)/(a-x))
        exists=not impossible and (hi is None or lo<=hi)
        out[p]=(lo,hi) if exists else None
    return out

def check_arrangement(points,intervals):
    """Independent verification by ordering utilities at every knot/open cell."""
    knots={F(0)}
    for p,(x,y) in points.items():
        for k,(a,b) in points.items():
            if x!=a:
                t=(y-b)/(x-a)
                if t>=0:knots.add(t)
    ks=sorted(knots); probes=ks+[(a+b)/2 for a,b in zip(ks,ks[1:])]+[ks[-1]+1]
    for r in probes:
        utilities={p:y-r*x for p,(x,y) in points.items()};best=max(utilities.values())
        winners={p for p,u in utilities.items() if u==best}
        asserted={p for p,iv in intervals.items() if iv is not None and iv[0]<=r and (iv[1] is None or r<=iv[1])}
        if winners!=asserted:raise AssertionError((r,winners,asserted))
    return len(probes)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--outdir',type=Path,required=True);a=ap.parse_args()
    a.outdir.mkdir(parents=True,exist_ok=True)
    rows=list(csv.DictReader(a.input.open(newline='',encoding='utf-8')))
    groups=defaultdict(dict);countries=set()
    fields=['query_weight_fraction','query_firm_fraction','anchored_B_capacity_difference_pp','raw_B_capacity_difference_pp']
    for r in rows:
        k=(r['family'],r['quota']);key=(r['country'],r['policy'])
        if key in groups[k]:raise ValueError('duplicate key')
        groups[k][key]={f:val(r[f]) for f in fields};countries.add(r['country'])
    assert len(countries)==11 and len(groups)==8 and len(rows)==616
    expected={(c,p) for c in countries for p in MENU7}
    assert all(set(g)==expected for g in groups.values())
    outputs=[];checks=0;comparisons=[];summary=[]
    for (family,q),g in sorted(groups.items()):
        for basis,xkey in [('weighted','query_weight_fraction'),('count','query_firm_fraction')]:
            baseline={}
            for omitted in ['NONE',*sorted(countries)]:
                retained=sorted(countries-({omitted} if omitted!='NONE' else set()))
                pts={p:(sum(g[c,p][xkey] for c in retained)/len(retained),sum(g[c,p]['anchored_B_capacity_difference_pp'] for c in retained)/len(retained)) for p in MENU7}
                raw={p:sum(g[c,p]['raw_B_capacity_difference_pp'] for c in retained)/len(retained) for p in MENU7}
                # Existing CSV accounting includes floating rounding, not exact identities.
                offsets=[raw[p]-pts[p][1] for p in MENU7]
                assert max(offsets)-min(offsets)<=F('5e-12')
                for menu,policies in [('acquisition6',MENU6),('extended7',MENU7)]:
                    points={p:pts[p] for p in policies};iv=solve(points);checks+=check_arrangement(points,iv)
                    buckets=defaultdict(list)
                    for policy,interval in iv.items():
                        if interval is not None:buckets[interval].append(policy)
                    winners=tuple(tuple(sorted(buckets[v])) for v in sorted(buckets,key=lambda v:(v[0],v[1] is None,v[1] or F(0))))
                    if omitted=='NONE':baseline[menu]=winners
                    for p in policies:
                        v=iv[p]
                        outputs.append({'family':family,'quota':q,'basis':basis,'omitted_country':omitted,'retained_country_n':len(retained),'menu':menu,'policy':p,'query_share_exact':str(pts[p][0]),'anchored_pp_exact':str(pts[p][1]),'interval_exists':v is not None,'lower_percent_exact':str(v[0]) if v else '', 'upper_percent_exact':str(v[1]) if v and v[1] is not None else '', 'upper_unbounded':bool(v and v[1] is None),'lower_percent':float(v[0]) if v else '', 'upper_percent':float(v[1]) if v and v[1] is not None else ''})
                    summary.append({'family':family,'quota':q,'basis':basis,'omitted_country':omitted,'menu':menu,'winner_sequence':' > '.join(' = '.join(group) if len(group)==1 else '{'+' = '.join(group)+'}' for group in winners),'same_sequence_as_full':winners==baseline[menu]})
    def write(name,data):
        with (a.outdir/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    write('country_deletion_menu_intervals.csv',outputs);write('country_deletion_menu_sequences.csv',summary)
    primary=[r for r in outputs if r['family']=='logistic' and r['quota']=='0.5' and r['basis']=='weighted' and r['menu']=='acquisition6']
    primaryranges={p:{edge:{'min':min(r[edge] for r in primary if r['policy']==p and r['omitted_country']!='NONE' and r['interval_exists'] and r[edge]!=''), 'max':max(r[edge] for r in primary if r['policy']==p and r['omitted_country']!='NONE' and r['interval_exists'] and r[edge]!='')} for edge in ['lower_percent','upper_percent'] if any(r['policy']==p and r['omitted_country']!='NONE' and r['interval_exists'] and r[edge]!='' for r in primary)} for p in MENU6}
    changes=[r for r in summary if r['omitted_country']!='NONE' and not r['same_sequence_as_full']]
    selected=[r for r in outputs if r['policy']=='Selected' and r['interval_exists']]
    receipt={'status':'PASS','analysis':'fixed_fit_descriptive_country_deletion_menu_sensitivity','input_sha256':hashlib.sha256(a.input.read_bytes()).hexdigest(),'source_rows':len(rows),'reporting_countries':sorted(countries),'menus_checked':len(summary),'interval_rows':len(outputs),'exact_arrangement_probes':checks,'deletion_menus':len([r for r in summary if r['omitted_country']!='NONE']),'changed_sequences':len(changes),'selected_supported_menus':len(selected),'primary_weighted_q50_ranges_percent':primaryranges,'primary_changed_sequences':[r for r in changes if r['family']=='logistic' and r['quota']=='0.5' and r['basis']=='weighted' and r['menu']=='acquisition6'],'changed_sequence_records':changes,'selected_support_records':selected,'limits':['No refits; retained country-level outcomes are reused.','Deletion ranges are descriptive sensitivity ranges, not confidence intervals.','These equal-country utilities do not measure costs or choose a deployable policy.','Raw input decimals are exact for this calculation, not a claim of population certainty.','Sub-picopercentage rounding in archived accounting is not overwritten.']}
    (a.outdir/'FRONTIER_SENSITIVITY_RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ['changed_sequence_records','selected_support_records']},indent=2))
if __name__=='__main__':main()
