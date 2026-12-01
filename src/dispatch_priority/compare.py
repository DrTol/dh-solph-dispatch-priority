"""Compare independently solved dispatch against user-supplied reference series."""
from __future__ import annotations
import csv, json
from pathlib import Path


def compare_series(root:Path, case:str, results:Path):
    with (root/f'data/private/reference_{case}.csv').open(newline='',encoding='utf-8') as file:
        ref = list(csv.DictReader(file))
    with (results/f'{case}_dispatch.csv').open(newline='',encoding='utf-8') as file:
        got = list(csv.DictReader(file))
    if len(ref)!=len(got):
        raise ValueError('Different row counts')
    mapping = {'hp':'hp_heat_mwh','biomass':'biomass_heat_mwh','ng':'ng_heat_mwh'}
    report = {}
    for unit, ref_field in mapping.items():
        errors=[]
        for a,b in zip(ref,got):
            if a['timestamp'] != b['timestamp']:
                raise ValueError('Timestamp mismatch')
            errors.append(float(b[f'{unit}_mw'])-float(a[ref_field]))
        report[unit] = {'bias_mwh':sum(errors),
                        'mae_mw':sum(abs(e) for e in errors)/len(errors),
                        'rmse_mw':(sum(e*e for e in errors)/len(errors))**0.5}
    return report
