import pandas as pd
import pytest
from app.services.analytics import parse_energy_csv, analytics, simulate, cost_analysis
from app.services.prices import parse_price_csv
from app.schemas import SimulationRequest

def test_csv_validation_and_deduplication():
    raw=b"timestamp,consumption_kwh\n2026-01-01T00:00:00,2\n2026-01-01T00:00:00,3\n2026-01-01T01:00:00,4\n"
    df,meta=parse_energy_csv(raw)
    assert len(df)==2 and meta["accepted"]==2 and meta["rejected"]==1

def test_invalid_and_negative_rows_are_rejected():
    raw=b"timestamp,consumption_kwh\nnot-a-date,3\n2026-01-01T00:00:00,-1\n2026-01-01T01:00:00,4\n"
    df,meta=parse_energy_csv(raw)
    assert len(df)==1 and meta["rejected"]==2

def test_analytics_totals():
    df=pd.DataFrame({"timestamp":["2026-01-01T00:00:00Z","2026-01-01T01:00:00Z"],"consumption_kwh":[2,4]})
    assert analytics(df)["total_kwh"]==6

def test_simulation():
    req=SimulationRequest(source_start_hour=18,target_start_hour=2,energy_kwh=30,source_price_eur_mwh=160,target_price_eur_mwh=70,days=22)
    assert simulate(req)["difference_eur"]==59.4

def test_price_csv_accepts_finki_processed_column():
    raw=b"timestamp_utc,price_MEMO_eur_per_mwh\n2026-01-01T00:00:00Z,100\n2026-01-01T01:00:00Z,120\n"
    rows,meta=parse_price_csv(raw,"MEMO")
    assert len(rows)==2 and rows[1]["price_eur_mwh"]==120

def test_costs_match_on_utc_hour():
    usage=pd.DataFrame({"timestamp":["2026-01-01T00:00:00Z","2026-01-01T01:00:00Z"],"consumption_kwh":[10,10]})
    prices=pd.DataFrame({"timestamp":["2026-01-01T00:00:00Z","2026-01-01T01:00:00Z"],"price_eur_mwh":[100,200],"market":["MEMO","MEMO"]})
    result=cost_analysis(usage,prices)
    assert result["energy_cost_eur"]==3.0
    assert result["matched_hours"]==2
