
import os
import json
import re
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
GEMINI_MODEL = "gemini-3.5-flash-lite"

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
    if pd.isna(value):
        value = 0
    return f"{float(value):,.0f} ₸".replace(",", " ")


def clean_number(value):
    """
    Приводит суммы к числовому виду.
    Поддерживает:
    150000
    150 000
    150 000 (неразрывный пробел)
    150000,50
    150,000.50
    """
    if pd.isna(value):
        return 0.0

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    text = text.replace("\u00a0", "")
    text = text.replace("\u202f", "")
    text = text.replace(" ", "")
    text = text.replace("₸", "")
    text = text.replace("KZT", "")
    text = text.replace("kzt", "")

    # Если есть и точка, и запятая, предполагаем:
    # точка — разделитель тысяч, запятая — десятичный.
    if "." in text and "," in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")

    # Только запятая: считаем её десятичным разделителем.
    elif "," in text:
        text = text.replace(",", ".")

    return float(text)


def normalize_type(value):
    """Нормализует тип операции к income или expense."""
    value = str(value).strip().lower()

    income_words = [
        "income", "revenue", "sale", "sales",
        "доход", "выручка", "продажа",
    ]

    expense_words = [
        "expense", "cost", "payment",
        "расход", "затрата", "платеж", "платёж",
    ]

    if value in income_words:
        return "income"

    if value in expense_words:
        return "expense"

    return value


def extract_json_object(raw_text):
    """Извлекает JSON-объект из текстового ответа модели."""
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
    """
    Читает CSV с разделителем ;.
    Очищает заголовки, пробелы и числовые значения.
    """
    df = pd.read_csv(
        uploaded_file,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
    )

    # Убираем пробелы из названий колонок
    df.columns = [
        str(col).strip().lower()
        for col in df.columns
    ]

    # Если файл экспортирован с пробелами в заголовках
    df.columns = [
        col.replace(" ", "_")
        for col in df.columns
    ]

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            "В CSV не найдены обязательные колонки: "
            + ", ".join(missing)
            + "\nОжидаемые колонки: "
            + ", ".join(REQUIRED_COLUMNS)
        )

    # Преобразование даты
    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce",
        dayfirst=True,
    )

    # Удаляем строки с некорректными датами
    df = df.dropna(subset=["date"]).copy()

    # Очищаем суммы
    df["amount_kzt"] = df["amount_kzt"].apply(clean_number)
    df["current_balance"] = df["current_balance"].apply(clean_number)

    # Убираем пробелы в текстовых колонках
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
    """
    Создаёт тестовые данные без внешнего файла.
    Данные синтетические и предназначены для демонстрации.
    """
    dates = pd.date_range(
        end=pd.Timestamp.today().normalize(),
        periods=90,
        freq="D",
    )

    rows = []
    balance = 1_500_000

    for i, date in enumerate(dates):
        # Ежедневная выручка
        income = 175_000 + (i % 7) * 3_500

        rows.append({
            "date": date,
            "type": "income",
            "category": "sales",
            "amount_kzt": income,
            "description": "Ежедневная выручка кофейни",
        })

        balance += income

        # Закупки кофейных зерен
        if i % 7 == 1:
            expense = 115_000
            rows.append({
                "date": date,
                "type": "expense",
                "category": "coffee_beans",
                "amount_kzt": expense,
                "description": "Закупка кофейных зерен",
            })
            balance -= expense

        # Молоко и сиропы: постепенно увеличивающиеся расходы
        if i % 4 == 2:
            expense = 48_000 + (i // 20) * 4_000
            rows.append({
                "date": date,
                "type": "expense",
                "category": "milk_syrups",
                "amount_kzt": expense,
                "description": "Молоко и сиропы",
            })
            balance -= expense

        # Упаковка и доставка
        if i % 10 == 4:
            expense = 36_000 + (i // 25) * 3_000
            rows.append({
                "date": date,
                "type": "expense",
                "category": "packaging_delivery",
                "amount_kzt": expense,
                "description": "Упаковка и доставка",
            })
            balance -= expense

        # Зарплата 5-го числа
        if date.day == 5:
            expense = 260_000
            rows.append({
                "date": date,
                "type": "expense",
                "category": "salaries",
                "amount_kzt": expense,
                "description": "Зарплата сотрудников",
            })
            balance -= expense

        # Аренда 1-го числа
        if date.day == 1:
            expense = 180_000
            rows.append({
                "date": date,
                "type": "expense",
                "category": "rent",
                "amount_kzt": expense,
                "description": "Аренда помещения",
            })
            balance -= expense

    df = pd.DataFrame(rows)
    df = df.sort_values("date").reset_index(drop=True)

    # Рассчитываем накопительный баланс в хронологическом порядке
    signed_amount = df["amount_kzt"].where(
        df["type"] == "income",
        -df["amount_kzt"],
    )

    df["current_balance"] = 1_500_000 + signed_amount.cumsum()

    return df


# ============================================================
# ФИНАНСОВЫЙ АНАЛИЗ
# ============================================================

def analyze_business(df, forecast_days=FORECAST_DAYS):
    """
    Анализирует кофейню:
    баланс, доходы, расходы, прогноз,
    дефицит, индекс здоровья и категорию-утечку.
    """

    df = df.copy()
    df = df.sort_values("date").reset_index(drop=True)

    df["amount_kzt"] = pd.to_numeric(
        df["amount_kzt"],
        errors="coerce",
    ).fillna(0)

    df["type"] = df["type"].apply(normalize_type)

    income_df = df[df["type"] == "income"]
    expense_df = df[df["type"] == "expense"]

    total_income = income_df["amount_kzt"].sum()
    total_expenses = expense_df["amount_kzt"].sum()

    current_balance = float(df.iloc[-1]["current_balance"])

    # Количество дней истории
    days_count = max(
        df["date"].dt.normalize().nunique(),
        1,
    )

    avg_daily_income = total_income / days_count
    avg_daily_expenses = total_expenses / days_count
    avg_daily_net = avg_daily_income - avg_daily_expenses

    # --------------------------------------------------------
    # Прогноз баланса
    # --------------------------------------------------------

    last_date = df["date"].max().normalize()

    future_dates = pd.date_range(
        start=last_date + timedelta(days=1),
        periods=forecast_days,
        freq="D",
    )

    forecast_balances = [
        current_balance + avg_daily_net * (i + 1)
        for i in range(forecast_days)
    ]

    forecast_df = pd.DataFrame({
        "date": future_dates,
        "balance": forecast_balances,
    })

    # --------------------------------------------------------
    # Кассовый разрыв
    # --------------------------------------------------------

    negative_forecast = forecast_df[
        forecast_df["balance"] < 0
    ]

    if not negative_forecast.empty:
        cash_gap_date = negative_forecast.iloc[0]["date"]
        cash_gap_deficit = abs(
            float(negative_forecast.iloc[0]["balance"])
        )
    else:
        cash_gap_date = None
        cash_gap_deficit = 0.0

    min_forecast_balance = float(
        forecast_df["balance"].min()
    )

    # --------------------------------------------------------
    # Главная категория-утечка
    # --------------------------------------------------------

    expense_df = expense_df.copy()

    if not expense_df.empty:
        midpoint = expense_df["date"].min() + (
            expense_df["date"].max()
            - expense_df["date"].min()
        ) / 2

        first_half = expense_df[
            expense_df["date"] <= midpoint
        ].groupby("category")["amount_kzt"].sum()

        second_half = expense_df[
            expense_df["date"] > midpoint
        ].groupby("category")["amount_kzt"].sum()

        trend = pd.DataFrame({
            "first": first_half,
            "second": second_half,
        }).fillna(0)

        trend["growth_kzt"] = (
            trend["second"] - trend["first"]
        )

        # Категория с максимальным абсолютным ростом расходов
        main_leak_category = trend["growth_kzt"].idxmax()

        first_value = float(
            trend.loc[main_leak_category, "first"]
        )

        second_value = float(
            trend.loc[main_leak_category, "second"]
        )

        if first_value > 0:
            leak_growth_pct = (
                (second_value - first_value)
                / first_value
            ) * 100
        else:
            leak_growth_pct = 0

        leak_growth_kzt = (
            second_value - first_value
        )

    else:
        main_leak_category = "нет данных"
        leak_growth_pct = 0
        leak_growth_kzt = 0

    # --------------------------------------------------------
    # Индекс здоровья бизнеса 0–100
    # --------------------------------------------------------
    # Это ориентировочный управленческий индекс,
    # а не банковский рейтинг или аудит.

    score = 50

    # Прибыльность
    if avg_daily_income > 0:
        margin = avg_daily_net / avg_daily_income
        score += max(-20, min(20, margin * 100))

    # Запас денег в днях средних расходов
    if avg_daily_expenses > 0:
        cash_days = current_balance / avg_daily_expenses

        if cash_days >= 30:
            score += 20
        elif cash_days >= 14:
            score += 10
        elif cash_days >= 7:
            score += 0
        else:
            score -= 15

    # Устойчивость прогнозного баланса
    if min_forecast_balance >= 0:
        score += 10
    else:
        score -= 20

    health_index = max(
        0,
        min(100, round(score)),
    )

    report = {
        "currency": "KZT",
        "current_balance_kzt": round(current_balance, 2),
        "total_income_kzt": round(total_income, 2),
        "total_expenses_kzt": round(total_expenses, 2),
        "avg_daily_income_kzt": round(avg_daily_income, 2),
        "avg_daily_expenses_kzt": round(avg_daily_expenses, 2),
        "avg_daily_net_kzt": round(avg_daily_net, 2),
        "forecast_days": forecast_days,
        "forecast_balance_kzt": round(
            float(forecast_balances[-1]), 2
        ),
        "min_forecast_balance_kzt": round(
            min_forecast_balance, 2
        ),
        "cash_gap_date": (
            cash_gap_date.strftime("%Y-%m-%d")
            if cash_gap_date is not None
            else None
        ),
        "cash_gap_deficit_kzt": round(
            cash_gap_deficit, 2
        ),
        "health_index": health_index,
        "main_leak_category": str(main_leak_category),
        "leak_growth_kzt": round(
            float(leak_growth_kzt), 2
        ),
        "leak_growth_pct": round(
            float(leak_growth_pct), 2
        ),
    }

    return report, forecast_df


# ============================================================
# PLOTLY: ГРАФИК БАЛАНСА И КАССОВОГО РАЗРЫВА
# ============================================================

def create_balance_chart(df, forecast_df):
    """
    Зелёная зона — баланс выше нуля.
    Красная заливка — баланс ниже нуля.
    """

    chart = go.Figure()

    # Исторический баланс
    chart.add_trace(go.Scatter(
        x=df["date"],
        y=df["current_balance"],
        mode="lines",
        name="Исторический баланс",
        line=dict(color="#16803D", width=3),
    ))

    # Прогнозный баланс
    chart.add_trace(go.Scatter(
        x=forecast_df["date"],
        y=forecast_df["balance"],
        mode="lines",
        name="Прогноз",
        line=dict(color="#218838", width=3, dash="dash"),
    ))

    # Красная зона ниже нуля
    chart.add_trace(go.Scatter(
        x=forecast_df["date"],
        y=forecast_df["balance"].clip(upper=0),
        mode="lines",
        name="Кассовый разрыв",
        line=dict(color="#DC3545", width=1),
        fill="tozeroy",
        fillcolor="rgba(220,53,69,0.25)",
    ))

    # Линия нулевого баланса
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
# GEMINI AI: ПЛАН СПАСЕНИЯ + MATH GUARD SELF-VERIFICATION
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
            "Не найден GEMINI_API_KEY. "
            "Добавьте его в переменные окружения "
            "или в .streamlit/secrets.toml."
        )

    return key


def _validate_steps_structure(payload):
    """Проверяет формат ответа с 3 шагами на русском и английском."""
    if not isinstance(payload, dict):
        raise ValueError("Ответ модели не является JSON-объектом.")
    for language in ["ru", "en"]:
        if language not in payload:
            raise ValueError(f"Модель не вернула секцию {language}.")
        if not isinstance(payload[language], list) or len(payload[language]) != 3:
            raise ValueError(f"В секции {language} должно быть ровно 3 шага.")


def advisor_agent(client, report):
    """
    Gemini получает отчёт math_agent и возвращает
    ровно 3 рекомендации на русском и 3 на английском.
    """

    prompt = f"""
Вы — уважительный финансовый консультант небольшой кофейни
в Казахстане. Общайтесь с владельцем на «Вы».

Все денежные суммы — казахстанские тенге (KZT).

Ниже находится готовый финансовый отчёт:
{json.dumps(report, ensure_ascii=False, indent=2, default=str)}

Задача:
Составить короткий и понятный план спасения бизнеса.

Требования:
- Ровно 3 конкретных шага на русском языке.
- Ровно 3 конкретных шага на английском языке.
- Английские шаги должны быть смысловым переводом русских.
- Простые слова, без сложных финансовых терминов.
- Уважительный деловой тон, обращение на «Вы».
- Каждый пункт должен быть конкретным действием.
- Привязывайте советы к числам из отчёта.
- Не придумывайте финансовые данные.
- Если кассовый разрыв не прогнозируется, не утверждайте обратное.
- Не добавляйте вступление и заключение.

Верните только JSON в следующем формате:
{{
  "ru": [
    "Первый конкретный шаг",
    "Второй конкретный шаг",
    "Третий конкретный шаг"
  ],
  "en": [
    "First concrete action",
    "Second concrete action",
    "Third concrete action"
  ]
}}
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    result = extract_json_object(getattr(response, "text", "") or "")
    _validate_steps_structure(result)
    return result


def verify_advice_against_report(client, report, draft_advice):
    """
    Math Guard (этап самопроверки):
    Сверяет сгенерированные шаги с ключевыми показателями отчёта Pandas.
    При расхождении выполняет одну попытку переписать шаги по эталонным данным
    и возвращает (final_advice, verified_key_metrics, audit_notes).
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
1. Are mentioned dates, deficits, balances, health scores, leak categories, and growth percentages consistent with VERIFIED_PANDAS_METRICS?
2. Does it avoid claiming a cash gap when cash_gap_date is null, or claiming no cash gap when cash_gap_date is set?
3. Are financial numbers grounded in VERIFIED_PANDAS_METRICS rather than invented?

Return ONLY valid JSON:
{{
  "consistent": true,
  "reason": "Short note on metric consistency in Russian"
}}
"""

    audit_resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=audit_prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0,
        ),
    )

    audit_data = extract_json_object(getattr(audit_resp, "text", "") or "") or {}
    is_consistent = bool(audit_data.get("consistent", False))
    reason = str(audit_data.get("reason") or "Проверка ключевых метрик выполнена.").strip()

    if is_consistent:
        return draft_advice, True, reason

    # Одна попытка перегенерации строго по эталонным метрикам Pandas
    repair_prompt = f"""
Вы — уважительный финансовый консультант небольшой кофейни
в Казахстане. Обращайтесь к владельцу на «Вы».

Предыдущий черновик рекомендаций не прошёл проверку согласованности с расчётами Pandas.
Причина: {reason}

Перепишите план спасения с нуля, опираясь ТОЛЬКО на проверенные показатели:
{json.dumps(verified_metrics, ensure_ascii=False, indent=2)}

Требования:
- Ровно 3 конкретных шага на русском языке ("ru") и ровно 3 на английском ("en").
- Английские шаги — смысловой перевод русских.
- Не придумывайте новые финансовые показатели, которых нет в списке выше.
- Без вступления и заключения.

Верните только JSON:
{{
  "ru": ["Шаг 1", "Шаг 2", "Шаг 3"],
  "en": ["Step 1", "Step 2", "Step 3"]
}}
"""

    repair_resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=repair_prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )

    repaired_advice = extract_json_object(getattr(repair_resp, "text", "") or "")
    _validate_steps_structure(repaired_advice)

    # После перегенерации без повторного аудита не ставим зелёный статус
    return repaired_advice, False, f"Выполнена одна перегенерация по данным Pandas ({reason})."


# ============================================================
# ИНТЕРФЕЙС STREAMLIT
# ============================================================

st.title("☕ Coffee Shop Finance AI")
st.caption(
    "Финансовый анализ кофейни • Казахстан • KZT"
)

st.sidebar.header("Загрузка данных")

uploaded_file = st.sidebar.file_uploader(
    "Загрузите CSV-файл с разделителем ;",
    type=["csv"],
)

if st.sidebar.button(
    "Запустить пример кофейни",
    use_container_width=True,
):
    st.session_state["demo_mode"] = True
    st.session_state["uploaded_mode"] = False
    st.session_state.pop("last_advice_pack", None)

if uploaded_file is not None:
    if st.sidebar.button(
        "Анализировать мой CSV",
        use_container_width=True,
    ):
        st.session_state["uploaded_mode"] = True
        st.session_state["demo_mode"] = False
        st.session_state.pop("last_advice_pack", None)

# ------------------------------------------------------------
# Выбор источника данных
# ------------------------------------------------------------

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


# ------------------------------------------------------------
# Анализ
# ------------------------------------------------------------

report, forecast_df = analyze_business(df)

st.subheader("Финансовая сводка")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Текущий баланс",
    money(report["current_balance_kzt"]),
)

if report["cash_gap_date"]:
    col2.metric(
        "Дата кассового разрыва",
        report["cash_gap_date"],
    )
    col3.metric(
        "Сумма дефицита",
        money(report["cash_gap_deficit_kzt"]),
    )
else:
    col2.metric(
        "Дата кассового разрыва",
        "Не прогнозируется",
    )
    col3.metric(
        "Сумма дефицита",
        money(0),
    )

col4.metric(
    "Индекс здоровья",
    f'{report["health_index"]} / 100',
)

st.subheader("Главная категория-утечка")

st.write(
    f'Категория: **{report["main_leak_category"]}**'
)

st.write(
    f'Изменение расходов: '
    f'**{money(report["leak_growth_kzt"])}** '
    f'({report["leak_growth_pct"]:.1f}%)'
)

# ------------------------------------------------------------
# Дополнительные метрики
# ------------------------------------------------------------

col5, col6, col7 = st.columns(3)

col5.metric(
    "Средний дневной доход",
    money(report["avg_daily_income_kzt"]),
)

col6.metric(
    "Средние дневные расходы",
    money(report["avg_daily_expenses_kzt"]),
)

col7.metric(
    "Средний чистый поток",
    money(report["avg_daily_net_kzt"]),
)

# ------------------------------------------------------------
# График
# ------------------------------------------------------------

st.subheader("Прогноз баланса")

chart = create_balance_chart(df, forecast_df)

st.plotly_chart(
    chart,
    use_container_width=True,
)

# ------------------------------------------------------------
# Таблица финансового отчёта
# ------------------------------------------------------------

with st.expander("Посмотреть полный финансовый отчёт"):
    st.json(report)

with st.expander("Посмотреть исходные транзакции"):
    st.dataframe(
        df,
        use_container_width=True,
    )

# ------------------------------------------------------------
# AI-советник + Math Guard
# ------------------------------------------------------------

st.subheader("AI-советник: план спасения кофейни")

if st.button(
    "Получить план спасения от Gemini",
    type="primary",
):
    with st.spinner(
        "Gemini формирует план и проходит Math Guard..."
    ):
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
            st.error(
                f"Не удалось получить рекомендации: {error}"
            )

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

    for i, step in enumerate(
        advice["ru"],
        start=1,
    ):
        st.markdown(f"**{i}.** {step}")

    st.markdown("### Rescue plan in English")

    for i, step in enumerate(
        advice["en"],
        start=1,
    ):
        st.markdown(f"**{i}.** {step}")

st.caption(
    "Индекс здоровья и прогноз являются ориентировочными "
    "управленческими оценками, а не финансовым аудитом."
)
