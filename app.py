
import os
import json
import re
import time
from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from google import genai
from google.genai import types


# ============================================================
# НАСТРОЙКИ ПРИЛОЖЕНИЯ
# ============================================================

st.set_page_config(
    page_title="Coffee Shop Finance AI",
    page_icon="☕",
    layout="wide",
)

CURRENCY = "₸"
FORECAST_DAYS = 30
MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
]

REQUIRED_COLUMNS = [
    "date",
    "type",
    "category",
    "amount_kzt",
    "description",
    "current_balance",
]


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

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


def extract_json_object(raw_text):
    """Извлекает JSON-объект из ответа модели."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return json.loads(cleaned[start : end + 1])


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


# ============================================================
# ВСТРОЕННЫЙ ПРИМЕР КОФЕЙНИ
# ============================================================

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


# ============================================================
# ФИНАНСОВЫЙ АНАЛИЗ + WHAT-IF СЦЕНАРИЙ
# ============================================================

def analyze_business(
    df,
    forecast_days=FORECAST_DAYS,
    leak_reduction_pct=0.0,
    revenue_increase_pct=0.0,
):
    """Анализирует показатели и пересчитывает прогноз с учётом What-If слайдеров."""
    df = df.copy().sort_values("date").reset_index(drop=True)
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


# ============================================================
# PLOTLY: ГРАФИК БАЛАНСА И КАССОВОГО РАЗРЫВА
# ============================================================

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


# ============================================================
# GEMINI AI: ВЫЗОВ С ПОВТОРОМ ПРИ 503 + MATH GUARD
# ============================================================

def get_gemini_key():
    """Получает ключ из переменной окружения или Streamlit Secrets."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        try:
            key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            key = None

    if not key:
        raise RuntimeError(
            "Не найден GEMINI_API_KEY. Добавьте его в Secrets на Streamlit Cloud "
            "или в переменные окружения."
        )
    return key


def generate_with_retry(client, prompt, temperature=0.2, json_mode=True):
    """Вызывает Gemini с повтором при 503 UNAVAILABLE и резервными моделями."""
    last_error = None
    config = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )

    for model_name in MODEL_CANDIDATES:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                return getattr(response, "text", "") or ""
            except Exception as err:
                last_error = err
                err_str = str(err)
                if "503" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break

    raise RuntimeError(f"Сервис Gemini временно недоступен после повторов: {last_error}")


def _validate_steps_structure(payload):
    """Проверяет структуру ответа (3 шага на русском и 3 на английском)."""
    if not isinstance(payload, dict):
        raise ValueError("Ответ модели не является JSON-объектом.")
    for lang in ["ru", "en"]:
        if lang not in payload or not isinstance(payload[lang], list) or len(payload[lang]) != 3:
            raise ValueError(f"В секции {lang} должно быть ровно 3 шага.")


def advisor_agent(client, report):
    """Формирует план спасения из 3 шагов на русском и 3 на английском."""
    prompt = f"""
Вы — уважительный финансовый консультант небольшой кофейни в Казахстане.
Обращайтесь к владельцу на «Вы». Все суммы — в тенге (KZT).

Финансовый отчёт (с учётом текущих What-If параметров):
{json.dumps(report, ensure_ascii=False, indent=2)}

Требования:
- Ровно 3 конкретных шага на русском языке ("ru") и ровно 3 на английском ("en").
- Английские шаги — смысловой перевод русских.
- Простые слова, без сложных финансовых терминов.
- Привязывайте советы к числам из отчёта, не придумывайте новых финансовых чисел.
- Если кассовый разрыв не прогнозируется, не утверждайте обратное.
- Без вступления и заключения.

Верните только JSON:
{{
  "ru": ["Шаг 1", "Шаг 2", "Шаг 3"],
  "en": ["Step 1", "Step 2", "Step 3"]
}}
"""
    raw = generate_with_retry(client, prompt, temperature=0.2, json_mode=True)
    result = extract_json_object(raw)
    _validate_steps_structure(result)
    return result


def verify_advice_against_report(client, report, draft_advice):
    """
    Math Guard (этап самопроверки):
    Сверяет сгенерированные шаги с метриками Pandas и при расхождении
    делает одну попытку перегенерации по эталонным данным.
    """
    verified_metrics = {
        "current_balance_kzt": report["current_balance_kzt"],
        "cash_gap_date": report["cash_gap_date"],
        "cash_gap_deficit_kzt": report["cash_gap_deficit_kzt"],
        "health_index": report["health_index"],
        "main_leak_category": report["main_leak_category"],
        "leak_growth_kzt": report["leak_growth_kzt"],
        "leak_growth_pct": report["leak_growth_pct"],
        "avg_daily_income_kzt": report["avg_daily_income_kzt"],
        "avg_daily_expenses_kzt": report["avg_daily_expenses_kzt"],
        "avg_daily_net_kzt": report["avg_daily_net_kzt"],
    }

    audit_prompt = f"""
You are FinAI Math Guard.
Verify whether DRAFT_ADVICE is consistent with VERIFIED_PANDAS_METRICS.

VERIFIED_PANDAS_METRICS:
{json.dumps(verified_metrics, ensure_ascii=False, indent=2)}

DRAFT_ADVICE:
{json.dumps(draft_advice, ensure_ascii=False, indent=2)}

Check:
1. Are dates, deficits, balances, health scores, leak categories, and growth percentages consistent with VERIFIED_PANDAS_METRICS?
2. Does it avoid claiming a cash gap when cash_gap_date is null, or claiming no cash gap when cash_gap_date is set?
3. Are financial numbers grounded in VERIFIED_PANDAS_METRICS rather than invented?

Return ONLY valid JSON:
{{
  "consistent": true,
  "reason": "Short note on metric consistency in Russian"
}}
"""
    audit_raw = generate_with_retry(client, audit_prompt, temperature=0.0, json_mode=True)
    audit_data = extract_json_object(audit_raw) or {}
    is_consistent = bool(audit_data.get("consistent", False))
    reason = str(audit_data.get("reason") or "Проверка ключевых метрик выполнена.").strip()

    if is_consistent:
        return draft_advice, True, reason

    repair_prompt = f"""
Вы — уважительный финансовый консультант небольшой кофейни в Казахстане.
Обращайтесь к владельцу на «Вы».

Предыдущий черновик не прошёл сверку с расчётами Pandas ({reason}).
Перепишите план спасения с нуля, опираясь ТОЛЬКО на проверенные показатели:
{json.dumps(verified_metrics, ensure_ascii=False, indent=2)}

Требования:
- Ровно 3 конкретных шага на русском языке ("ru") и ровно 3 на английском ("en").
- Английские шаги — смысловой перевод русских.
- Не придумывайте новые финансовые показатели.
- Без вступления и заключения.

Верните только JSON:
{{
  "ru": ["Шаг 1", "Шаг 2", "Шаг 3"],
  "en": ["Step 1", "Step 2", "Step 3"]
}}
"""
    repaired_raw = generate_with_retry(client, repair_prompt, temperature=0.1, json_mode=True)
    repaired_advice = extract_json_object(repaired_raw)
    _validate_steps_structure(repaired_advice)

    return repaired_advice, False, f"Выполнена одна перегенерация по данным Pandas ({reason})."


# ============================================================
# ИНТЕРФЕЙС STREAMLIT
# ============================================================

st.title("☕ Coffee Shop Finance AI")
st.caption("Финансовый анализ кофейни • Казахстан • KZT")

st.sidebar.header("Загрузка данных")

uploaded_file = st.sidebar.file_uploader(
    "Загрузите CSV-файл с разделителем ;",
    type=["csv"],
)

if st.sidebar.button("Запустить пример кофейни", use_container_width=True):
    st.session_state["demo_mode"] = True
    st.session_state["uploaded_mode"] = False
    st.session_state.pop("last_advice_pack", None)

if uploaded_file is not None:
    if st.sidebar.button("Анализировать мой CSV", use_container_width=True):
        st.session_state["uploaded_mode"] = True
        st.session_state["demo_mode"] = False
        st.session_state.pop("last_advice_pack", None)

st.sidebar.divider()
st.sidebar.header("Симулятор «Что если?» (What-If)")

leak_reduction_pct = st.sidebar.slider(
    "Сократить расходы на главную утечку на X%",
    min_value=0,
    max_value=80,
    value=0,
    step=5,
)

revenue_increase_pct = st.sidebar.slider(
    "Увеличить выручку на Y%",
    min_value=0,
    max_value=80,
    value=0,
    step=5,
)

df = None

if st.session_state.get("uploaded_mode", False):
    if uploaded_file is not None:
        try:
            df = load_csv(uploaded_file)
            st.success("CSV успешно загружен и очищен.")
        except Exception as error:
            st.error(f"Ошибка чтения CSV: {error}")

elif st.session_state.get("demo_mode", False):
    df = create_demo_data()
    st.info(
        "Используются встроенные тестовые данные кофейни. "
        "Это демонстрационный пример, а не реальные финансовые данные."
    )

else:
    st.info(
        "Загрузите свой CSV или нажмите "
        "«Запустить пример кофейни» в боковой панели."
    )
    st.stop()

report, forecast_df = analyze_business(
    df=df,
    forecast_days=FORECAST_DAYS,
    leak_reduction_pct=leak_reduction_pct,
    revenue_increase_pct=revenue_increase_pct,
)

st.subheader("Финансовая сводка")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Текущий баланс", money(report["current_balance_kzt"]))

if report["cash_gap_date"]:
    col2.metric("Дата кассового разрыва", report["cash_gap_date"])
    col3.metric("Сумма дефицита", money(report["cash_gap_deficit_kzt"]))
else:
    col2.metric("Дата кассового разрыва", "Не прогнозируется")
    col3.metric("Сумма дефицита", money(0))

col4.metric("Индекс здоровья", f'{report["health_index"]} / 100')

st.subheader("Главная категория-утечка")
st.write(f'Категория: **{report["main_leak_category"]}**')
st.write(
    f'Изменение расходов: '
    f'**{money(report["leak_growth_kzt"])}** '
    f'({report["leak_growth_pct"]:.1f}%)'
)

if leak_reduction_pct > 0 or revenue_increase_pct > 0:
    st.caption(
        f"Активен сценарий What-If: сокращение утечки на {leak_reduction_pct}% "
        f"(экономия ~{money(report['what_if_daily_leak_savings_kzt'])}/день), "
        f"рост выручки на {revenue_increase_pct}%."
    )

col5, col6, col7 = st.columns(3)
col5.metric("Средний дневной доход", money(report["avg_daily_income_kzt"]))
col6.metric("Средние дневные расходы", money(report["avg_daily_expenses_kzt"]))
col7.metric("Средний чистый поток", money(report["avg_daily_net_kzt"]))

st.subheader("Прогноз баланса")
chart = create_balance_chart(df, forecast_df)
st.plotly_chart(chart, use_container_width=True)

with st.expander("Посмотреть полный финансовый отчёт"):
    st.json(report)

with st.expander("Посмотреть исходные транзакции"):
    st.dataframe(df, use_container_width=True)

st.subheader("AI-советник: план спасения кофейни")

if st.button("Получить план спасения от Gemini", type="primary"):
    with st.spinner("Gemini формирует план и проходит Math Guard..."):
        try:
            api_key = get_gemini_key()
            client = genai.Client(api_key=api_key)
            draft_advice = advisor_agent(client, report)
            final_advice, verified_metrics, audit_note = verify_advice_against_report(
                client=client,
                report=report,
                draft_advice=draft_advice,
            )
            st.session_state["last_advice_pack"] = {
                "advice": final_advice,
                "verified_metrics": verified_metrics,
                "audit_note": audit_note,
            }
        except Exception as error:
            st.error(f"Не удалось получить рекомендации: {error}")

advice_pack = st.session_state.get("last_advice_pack")

if advice_pack:
    advice = advice_pack["advice"]
    verified_metrics = advice_pack["verified_metrics"]
    audit_note = advice_pack["audit_note"]

    if verified_metrics:
        st.success(
            "🛡️ Math Guard: проверенные ключевые метрики совпадают с расчётами Pandas. "
            "Примечание: проверка охватывает ключевые показатели, а не достоверность всего текста."
        )
    else:
        st.warning(
            f"⚠️ Math Guard: {audit_note} "
            "Повторная автоматическая проверка после исправления не проводилась."
        )

    st.caption(f"Аудит метрик: {audit_note}")

    st.markdown("### План на русском языке")
    for i, step in enumerate(advice["ru"], start=1):
        st.markdown(f"**{i}.** {step}")

    st.markdown("### Rescue plan in English")
    for i, step in enumerate(advice["en"], start=1):
        st.markdown(f"**{i}.** {step}")

st.divider()
st.subheader("Methodology & Limitations")
st.markdown(
    """
* **Sharp inflation spikes:** Linear daily cash-flow projections do not automatically model sudden price shocks from suppliers or rapid input cost inflation.
* **Seasonality without 2+ years of history:** Short transaction histories cannot reliably separate recurring seasonal cycles (such as holidays, weather shifts, or academic terms) from structural trends.
* **Sudden force majeure events:** Unexpected disruptions—such as equipment breakdowns, lease changes, temporary closures, or sharp foot-traffic drops—are outside deterministic baseline forecasts.
"""
)

st.caption(
    "Индекс здоровья и прогноз являются ориентировочными "
    "управленческими оценками, а не финансовым аудитом."
)
