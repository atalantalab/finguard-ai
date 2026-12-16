
import streamlit as st
from math_engine import (
    FORECAST_DAYS,
    analyze_business,
    create_balance_chart,
    create_demo_data,
    load_csv,
    money,
)
from ai_agents import generate_verified_advice

st.set_page_config(
    page_title="Coffee Shop Finance AI",
    page_icon="☕",
    layout="wide",
)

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
            final_advice, verified_metrics, audit_note = generate_verified_advice(report)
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
