"""Minimal fixed-capacity oemof.solph heat system benchmark."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from datetime import datetime
from .priorities import solve_with_priorities, rank_priorities


def read_demand(path: Path):
    timestamps, demand = [], []
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if not {'timestamp', 'demand_mw'}.issubset(reader.fieldnames or []):
            raise ValueError('Demand CSV requires timestamp,demand_mw columns')
        for row in reader:
            timestamps.append(datetime.strptime(row['timestamp'], '%Y-%m-%d %H:%M:%S'))
            demand.append(float(row['demand_mw']))
    if not timestamps:
        raise ValueError('Empty demand file')
    if any(v < 0 for v in demand):
        raise ValueError('Negative heat demand')
    if any((b-a).total_seconds() != 3600 for a,b in zip(timestamps,timestamps[1:])):
        raise ValueError('Demand timestamps must represent consecutive hourly intervals')
    return timestamps, demand


def build_model(timestamps, demand, technical):
    import pandas as pd
    from oemof import solph

    hp = technical['hp']
    bio = technical['biomass']
    ng = technical['ng']
    es = solph.EnergySystem(timeindex=pd.DatetimeIndex(timestamps), infer_last_interval=True)
    heat = solph.Bus(label='heat')
    power = solph.Bus(label='electricity')
    biomass_fuel = solph.Bus(label='biomass_fuel')
    ng_fuel = solph.Bus(label='natural_gas_fuel')
    es.add(heat, power, biomass_fuel, ng_fuel)

    es.add(solph.components.Source(label='electricity_supply',
        outputs={power:solph.Flow(variable_costs=hp['electricity_price_eur_mwh'])}))
    es.add(solph.components.Source(label='biomass_supply',
        outputs={biomass_fuel:solph.Flow(variable_costs=bio['fuel_price_eur_mwh'])}))
    es.add(solph.components.Source(label='natural_gas_supply',
        outputs={ng_fuel:solph.Flow(variable_costs=ng['fuel_price_eur_mwh'])}))

    source_components = {}
    for name, bus, capacity, efficiency in [
        ('hp', power, hp['heat_capacity_mw'], hp['cop']),
        ('biomass', biomass_fuel, bio['heat_capacity_mw'], bio['efficiency']),
        ('ng', ng_fuel, ng['heat_capacity_mw'], ng['efficiency']),
    ]:
        # Output capacity is specified in MW_heat; electricity/fuel is derived.
        unit = solph.components.Converter(
            label=name,
            inputs={bus: solph.Flow()},
            outputs={heat: solph.Flow(nominal_capacity=capacity)},
            conversion_factors={heat: float(efficiency)},
        )
        es.add(unit)
        source_components[name] = (unit, heat)

    peak = max(demand)
    es.add(solph.components.Sink(label='heat_demand',
        inputs={heat:solph.Flow(nominal_capacity=peak,fix=[v/peak for v in demand])}))
    return solph.Model(es), source_components


def run_case(config_path: Path, case_name: str, output_root: Path):
    import pyomo.environ as pyo

    config_path = config_path.resolve()
    root = config_path.parent.parent
    cfg = json.loads(config_path.read_text(encoding='utf-8'))
    timestamps, demand = read_demand(root / cfg['demand_csv'])
    model, flows = build_model(timestamps, demand, cfg['technical'])
    report = solve_with_priorities(
        model, flows, cfg['priorities'][case_name],
        solver=cfg.get('solver','highs'),
        allowance_fraction=cfg.get('economic_tolerance_fraction', 0.005),
        # No electricity-export revenues in this minimal model, so net=gross.
        gross_cost_reference=None,
    )
    dispatch = []
    for t, timestamp in enumerate(timestamps):
        row = {'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
               'demand_mw': demand[t]}
        for unit, (src, bus) in flows.items():
            row[f'{unit}_mw'] = float(pyo.value(model.flow[src, bus, t]))
        residual = sum(row[f'{unit}_mw'] for unit in flows)-demand[t]
        if abs(residual)>1e-4:
            raise RuntimeError(f'Heat balance mismatch at {timestamp}: {residual}')
        dispatch.append(row)
    output_root.mkdir(parents=True,exist_ok=True)
    with (output_root/f'{case_name}_dispatch.csv').open('w',newline='',encoding='utf-8') as file:
        writer = csv.DictWriter(file,fieldnames=dispatch[0].keys()); writer.writeheader(); writer.writerows(dispatch)
    summary = {
        'case':case_name,'hours':len(dispatch), 'demand_mwh':sum(demand),
        'heat_mwh':{u:sum(r[f'{u}_mw'] for r in dispatch) for u in flows},
        'original_economic_optimum_eur':report.original_optimum,
        'final_actual_operating_cost_eur':report.final_actual_cost,
        'priority_cost_increase_eur':report.final_actual_cost-report.original_optimum,
        'permitted_priority_cost_increase_eur':report.allowable_cost_increase,
        'priority_stages':report.stages,
        'priority_levels':report.priority_levels,
        'priority_ranks':rank_priorities(report.priority_levels),
        'economic_cost_cap_eur': report.original_optimum + report.allowable_cost_increase,
        'economic_cost_cap_residual_eur': (
            report.original_optimum + report.allowable_cost_increase - report.final_actual_cost
        ),
        'model_notes':cfg['notes'],
    }
    (output_root/f'{case_name}_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary
