
from datetime import timedelta
import pandas as pd
import plotly.graph_objects as go

CURRENCY = "₸"
FORECAST_DAYS = 30

REQUIRED_COLUMNS = [
    "date",
    "type",
    "category",
    "amount_kzt",
    "description",
    "current_balance",
]


def money(value):
    """Форматирует число в тенге."""
    if value is None or pd.isna(value):
        value = 0
    return f"{float(value):,.0f} ₸".replace(",", " ")


def clean_number(value):
    """Приводит суммы к float, поддерживая пробелы, запятые и точки."""
    if value is None or pd.isna(value):
        return 0.0

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    text = text.replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
    text = text.replace("₸", "").replace("KZT", "").replace("kzt", "")

    if "." in text and "," in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")

    return float(text)


def normalize_type(value):
    """Нормализует тип операции к income или expense."""
    val = str(value).strip().lower()
    income_words = {"income", "revenue", "sale", "sales", "доход", "выручка", "продажа"}
    expense_words = {"expense", "cost", "payment", "расход", "затрата", "платеж", "платёж"}

    if val in income_words:
        return "income"
    if val in expense_words:
        return "expense"
    return val


def load_csv(uploaded_file):
    """Читает CSV с разделителем ; и очищает данные."""
    df = pd.read_csv(
        uploaded_file,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
    )

    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            "В CSV не найдены обязательные колонки: "
            + ", ".join(missing)
            + "\nОжидаемые колонки: "
            + ", ".join(REQUIRED_COLUMNS)
        )

    df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)
    df = df.dropna(subset=["date"]).copy()

    df["amount_kzt"] = df["amount_kzt"].apply(clean_number)
    df["current_balance"] = df["current_balance"].apply(clean_number)

    for col in ["type", "category", "description"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df["type"] = df["type"].apply(normalize_type)
    df = df.sort_values("date").reset_index(drop=True)

    if df.empty:
        raise ValueError("CSV не содержит корректных строк с датами.")

    return df


def create_demo_data():
    """Создаёт синтетические тестовые данные кофейни."""
    dates = pd.date_range(
        end=pd.Timestamp.today().normalize(),
        periods=90,
        freq="D",
    )

    rows = []
    balance = 1_500_000.0

    for i, date in enumerate(dates):
        income = float(175_000 + (i % 7) * 3_500)
        rows.append({
            "date": date,
            "type": "income",
            "category": "sales",
            "amount_kzt": income,
            "description": "Ежедневная выручка кофейни",
        })
        balance += income

        if i % 7 == 1:
            expense = 115_000.0
            rows.append({
                "date": date,
                "type": "expense",
                "category": "coffee_beans",
                "amount_kzt": expense,
                "description": "Закупка кофейных зерен",
            })
            balance -= expense

        if i % 4 == 2:
            expense = float(48_000 + (i // 20) * 4_000)
            rows.append({
                "date": date,
                "type": "expense",
                "category": "milk_syrups",
                "amount_kzt": expense,
                "description": "Молоко и сиропы",
            })
            balance -= expense

        if i % 10 == 4:
            expense = float(36_000 + (i // 25) * 3_000)
            rows.append({
                "date": date,
                "type": "expense",
                "category": "packaging_delivery",
                "amount_kzt": expense,
                "description": "Упаковка и доставка",
            })
            balance -= expense

        if date.day == 5:
            expense = 260_000.0
            rows.append({
                "date": date,
                "type": "expense",
                "category": "salaries",
                "amount_kzt": expense,
                "description": "Зарплата сотрудников",
            })
            balance -= expense

        if date.day == 1:
            expense = 180_000.0
            rows.append({
                "date": date,
                "type": "expense",
                "category": "rent",
                "amount_kzt": expense,
                "description": "Аренда помещения",
            })
            balance -= expense

    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    signed_amount = df["amount_kzt"].where(df["type"] == "income", -df["amount_kzt"])
    df["current_balance"] = (1_500_000.0 + signed_amount.cumsum()).astype(float)
    return df


def analyze_business(
    df,
    forecast_days=FORECAST_DAYS,
    leak_reduction_pct=0.0,
    revenue_increase_pct=0.0,
):
    """Анализирует показатели и пересчитывает прогноз с учётом What-If слайдеров."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    df["amount_kzt"] = pd.to_numeric(df["amount_kzt"], errors="coerce").fillna(0.0).astype(float)
    df["current_balance"] = pd.to_numeric(df["current_balance"], errors="coerce").fillna(0.0).astype(float)
    df["type"] = df["type"].apply(normalize_type)

    income_df = df[df["type"] == "income"]
    expense_df = df[df["type"] == "expense"].copy()

    total_income = float(income_df["amount_kzt"].sum())
    total_expenses = float(expense_df["amount_kzt"].sum())
    current_balance = float(df.iloc[-1]["current_balance"])

    days_count = max(int(df["date"].dt.normalize().nunique()), 1)

    avg_daily_income = total_income / days_count
    avg_daily_expenses = total_expenses / days_count

    if not expense_df.empty:
        midpoint = expense_df["date"].min() + (expense_df["date"].max() - expense_df["date"].min()) / 2

        first_half = (
            expense_df[expense_df["date"] <= midpoint]
            .groupby("category")["amount_kzt"]
            .sum()
        )
        second_half = (
            expense_df[expense_df["date"] > midpoint]
            .groupby("category")["amount_kzt"]
            .sum()
        )

        trend = pd.DataFrame({"first": first_half, "second": second_half}).fillna(0.0)
        trend["growth_kzt"] = trend["second"] - trend["first"]

        main_leak_category = str(trend["growth_kzt"].idxmax())
        first_value = float(trend.loc[main_leak_category, "first"])
        second_value = float(trend.loc[main_leak_category, "second"])

        leak_growth_kzt = second_value - first_value
        leak_growth_pct = ((second_value - first_value) / first_value * 100.0) if first_value > 0 else 0.0

        leak_daily_avg = (
            float(expense_df[expense_df["category"] == main_leak_category]["amount_kzt"].sum())
            / days_count
        )
    else:
        main_leak_category = "нет данных"
        leak_growth_kzt = 0.0
        leak_growth_pct = 0.0
        leak_daily_avg = 0.0

    rev_factor = 1.0 + (float(revenue_increase_pct) / 100.0)
    leak_cut_factor = max(0.0, min(1.0, float(leak_reduction_pct) / 100.0))

    sim_daily_income = avg_daily_income * rev_factor
    saved_daily_leak = leak_daily_avg * leak_cut_factor
    sim_daily_expenses = max(0.0, avg_daily_expenses - saved_daily_leak)
    sim_daily_net = sim_daily_income - sim_daily_expenses

    last_date = df["date"].max().normalize()
    future_dates = pd.date_range(
        start=last_date + timedelta(days=1),
        periods=forecast_days,
        freq="D",
    )

    forecast_balances = [
        float(current_balance + sim_daily_net * (i + 1))
        for i in range(forecast_days)
    ]

    forecast_df = pd.DataFrame({
        "date": future_dates,
        "balance": forecast_balances,
    })

    negative_forecast = forecast_df[forecast_df["balance"] < 0]
    if not negative_forecast.empty:
        cash_gap_date = negative_forecast.iloc[0]["date"]
        cash_gap_deficit = abs(float(negative_forecast.iloc[0]["balance"]))
    else:
        cash_gap_date = None
        cash_gap_deficit = 0.0

    min_forecast_balance = float(forecast_df["balance"].min())

    score = 50.0
    if sim_daily_income > 0:
        margin = sim_daily_net / sim_daily_income
        score += max(-20.0, min(20.0, margin * 100.0))

    if sim_daily_expenses > 0:
        cash_days = current_balance / sim_daily_expenses
        if cash_days >= 30:
            score += 20.0
        elif cash_days >= 14:
            score += 10.0
        elif cash_days >= 7:
            score += 0.0
        else:
            score -= 15.0

    if min_forecast_balance >= 0:
        score += 10.0
    else:
        score -= 20.0

    health_index = int(max(0, min(100, round(score))))

    report = {
        "currency": "KZT",
        "current_balance_kzt": round(float(current_balance), 2),
        "total_income_kzt": round(float(total_income), 2),
        "total_expenses_kzt": round(float(total_expenses), 2),
        "base_avg_daily_income_kzt": round(float(avg_daily_income), 2),
        "base_avg_daily_expenses_kzt": round(float(avg_daily_expenses), 2),
        "avg_daily_income_kzt": round(float(sim_daily_income), 2),
        "avg_daily_expenses_kzt": round(float(sim_daily_expenses), 2),
        "avg_daily_net_kzt": round(float(sim_daily_net), 2),
        "what_if_leak_reduction_pct": float(leak_reduction_pct),
        "what_if_revenue_increase_pct": float(revenue_increase_pct),
        "what_if_daily_leak_savings_kzt": round(float(saved_daily_leak), 2),
        "forecast_days": int(forecast_days),
        "forecast_balance_kzt": round(float(forecast_balances[-1]), 2),
        "min_forecast_balance_kzt": round(float(min_forecast_balance), 2),
        "cash_gap_date": (
            cash_gap_date.strftime("%Y-%m-%d")
            if cash_gap_date is not None
            else None
        ),
        "cash_gap_deficit_kzt": round(float(cash_gap_deficit), 2),
        "health_index": int(health_index),
        "main_leak_category": str(main_leak_category),
        "leak_growth_kzt": round(float(leak_growth_kzt), 2),
        "leak_growth_pct": round(float(leak_growth_pct), 2),
    }

    return report, forecast_df


def create_balance_chart(df, forecast_df):
    """Строит график баланса, прогноза и зоны кассового разрыва."""
    chart = go.Figure()

    chart.add_trace(go.Scatter(
        x=df["date"],
        y=df["current_balance"],
        mode="lines",
        name="Исторический баланс",
        line=dict(color="#16803D", width=3),
    ))

    chart.add_trace(go.Scatter(
        x=forecast_df["date"],
        y=forecast_df["balance"],
        mode="lines",
        name="Прогноз (What-If)",
        line=dict(color="#218838", width=3, dash="dash"),
    ))

    chart.add_trace(go.Scatter(
        x=forecast_df["date"],
        y=forecast_df["balance"].clip(upper=0),
        mode="lines",
        name="Кассовый разрыв",
        line=dict(color="#DC3545", width=1),
        fill="tozeroy",
        fillcolor="rgba(220,53,69,0.25)",
    ))

    chart.add_hline(
        y=0,
        line_dash="dot",
        line_color="red",
        annotation_text="Нулевой баланс",
    )

    chart.update_layout(
        title="Динамика баланса и прогноз кассового разрыва",
        xaxis_title="Дата",
        yaxis_title="Баланс (KZT)",
        template="plotly_white",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
    )

    return chart
