
import os
import json
import re
import time
import streamlit as st
from google import genai
from google.genai import types

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
]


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


def create_gemini_client():
    """Создаёт клиент Google GenAI."""
    return genai.Client(api_key=get_gemini_key())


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


def generate_verified_advice(report):
    """Полный цикл: советник Gemini -> проверка Math Guard."""
    client = create_gemini_client()
    draft_advice = advisor_agent(client, report)
    return verify_advice_against_report(
        client=client,
        report=report,
        draft_advice=draft_advice,
    )
