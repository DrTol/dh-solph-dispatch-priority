from pathlib import Path
from dispatch_priority.benchmark import read_demand
from dispatch_priority.priorities import normalize_priorities, rank_priorities, PRIORITY_RANK

ROOT=Path(__file__).resolve().parents[1]

def test_sample_coverage():
    dates, demand=read_demand(ROOT/'data/samples/sample_48h.csv')
    assert len(dates)==48
    assert dates[0].strftime('%Y-%m-%d %H:%M')=='2024-01-01 00:00'
    assert dates[-1].strftime('%Y-%m-%d %H:%M')=='2024-01-02 23:00'
    assert all(value >= 0 for value in demand)

def test_priority_defaults_and_normalization():
    units={'hp':1,'biomass':2,'ng':3}
    assert normalize_priorities({'biomass':'High','ng':'Low'},units)=={
      'hp':'calculated','biomass':'high','ng':'low'}

def test_invalid_priority():
    try:
        normalize_priorities({'hp':'ultra'}, {'hp':1})
    except ValueError:
        return
    assert False,'invalid priority not rejected'


def test_ordinal_priority_labels_and_calculated():
    units={'hp':1,'biomass':2,'ng':3,'st':4}
    actual=normalize_priorities({'hp':None,'biomass':3,'ng':'Low (1)','st':'Medium (2)'}, units)
    assert actual=={'hp':'calculated','biomass':'high','ng':'low','st':'medium'}
    assert rank_priorities(actual)=={'hp':None,'biomass':3,'ng':1,'st':2}
    assert PRIORITY_RANK['calculated'] is None


def test_blank_calculated_and_no_cost_coefficients():
    assert normalize_priorities({'hp':''},{'hp':object()})=={'hp':'calculated'}
    assert normalize_priorities({'hp':'normal'},{'hp':object()})=={'hp':'medium'}
