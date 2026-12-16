
import pandas as pd
from math_engine import (
    analyze_business,
    clean_number,
    create_demo_data,
    normalize_type,
)


def test_clean_number_and_normalize_type():
    assert clean_number("150 000") == 150000.0
    assert clean_number("45 000,50 ₸") == 45000.5
    assert normalize_type("Выручка") == "income"
    assert normalize_type("расход") == "expense"


def test_main_leak_category_detection():
    df = pd.DataFrame([
        {"date": "2026-10-01", "type": "income", "category": "sales", "amount_kzt": 200000, "description": "s1", "current_balance": 1200000},
        {"date": "2026-10-02", "type": "expense", "category": "rent", "amount_kzt": 100000, "description": "r1", "current_balance": 1100000},
        {"date": "2026-10-03", "type": "expense", "category": "milk_syrups", "amount_kzt": 20000, "description": "m1", "current_balance": 1080000},
        {"date": "2026-10-20", "type": "income", "category": "sales", "amount_kzt": 200000, "description": "s2", "current_balance": 1280000},
        {"date": "2026-10-21", "type": "expense", "category": "rent", "amount_kzt": 100000, "description": "r2", "current_balance": 1180000},
        {"date": "2026-10-22", "type": "expense", "category": "milk_syrups", "amount_kzt": 140000, "description": "m2", "current_balance": 1040000},
    ])

    report, _ = analyze_business(df, forecast_days=30)
    assert report["main_leak_category"] == "milk_syrups"
    assert report["leak_growth_kzt"] == 120000.0


def test_cash_gap_date_and_deficit():
    df = pd.DataFrame([
        {"date": "2026-11-01", "type": "income", "category": "sales", "amount_kzt": 50000, "description": "s1", "current_balance": 250000},
        {"date": "2026-11-02", "type": "expense", "category": "rent", "amount_kzt": 150000, "description": "r1", "current_balance": 100000},
    ])

    report, _ = analyze_business(df, forecast_days=30)
    assert report["cash_gap_date"] is not None
    assert report["cash_gap_deficit_kzt"] > 0
    assert report["min_forecast_balance_kzt"] < 0


def test_health_index_range_and_what_if_recalculation():
    demo_df = create_demo_data()
    base_report, _ = analyze_business(
        demo_df,
        forecast_days=30,
        leak_reduction_pct=0,
        revenue_increase_pct=0,
    )
    boosted_report, _ = analyze_business(
        demo_df,
        forecast_days=30,
        leak_reduction_pct=40,
        revenue_increase_pct=20,
    )

    assert 0 <= base_report["health_index"] <= 100
    assert 0 <= boosted_report["health_index"] <= 100
    assert boosted_report["avg_daily_income_kzt"] > base_report["avg_daily_income_kzt"]
    assert boosted_report["avg_daily_expenses_kzt"] < base_report["avg_daily_expenses_kzt"]
    assert boosted_report["forecast_balance_kzt"] > base_report["forecast_balance_kzt"]
