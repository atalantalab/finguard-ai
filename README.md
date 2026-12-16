```markdown
# FinGuard AI
### AI-Assisted Cash-Flow Monitoring and Early-Warning Analytics for Small Businesses

> **FinGuard AI helps small-business owners understand their cash position, spot rising expense categories, and explore practical actions before a potential cash shortfall becomes urgent.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/App-Streamlit-FF4B4B)](https://streamlit.io/)
[![Analytics](https://img.shields.io/badge/Analytics-pandas%20%7C%20Plotly-150458)](https://pandas.pydata.org/)
[![AI](https://img.shields.io/badge/AI-Google%20Gemini-4285F4)](https://ai.google.dev/)

**Live demo:** [https://finguard-ai-app.streamlit.app/](https://finguard-ai-app.streamlit.app/)  
**Repository:** _This GitHub repository_

---

## The Problem

Small businesses can be profitable on paper and still struggle to pay rent, payroll, suppliers, or other bills on time. The challenge is often not simply how much a business earns, but **when cash enters and leaves the business** and whether enough cash is available when a payment is due.

The Federal Reserve Banks’ *2024 Report on Employer Firms* found that among surveyed U.S. employer firms, **49% reported uneven cash flow**, while 52% reported challenges paying operating expenses. These findings illustrate the importance of cash-flow visibility; they are not Kazakhstan-specific statistics and should not be interpreted as estimates for Kazakhstani businesses.  
Source: [2024 Small Business Credit Survey — Report on Employer Firms](https://www.fedsmallbusiness.org/-/media/project/clevelandfedtenant/fsbsite/reports/2024/2024-report-on-employer-firms.pdf)

Many small-business owners rely on spreadsheets or review their finances only after a problem appears. FinGuard AI is designed as an accessible, visual early-warning tool that turns transaction history into a clearer cash-flow picture and a short list of possible next actions.

## The Solution

FinGuard AI is a Python-based financial analysis web application built with Streamlit. It allows users to upload a transaction CSV or launch a built-in sample business with one click.

The application combines **deterministic financial calculations** with an **AI-generated and self-verified advisory layer**:

1. **Math Engine (`math_engine.py`)** — cleans CSV inputs, calculates cash-flow metrics, simulates What-If scenarios (`0–80%`), projects balances, identifies potential cash-shortfall dates, estimates a business-health index (`0–100`), and detects expense categories with the largest increase.
2. **AI Advisor & Critic / Verifier Agent (`ai_agents.py`)** — generates a concise 3-step action plan in Russian and English grounded in the report, then runs a **Math Guard** audit against verified `pandas` metrics (with retry/fallback handling and single-pass regeneration if needed).

The goal is to make financial warning signs easier to understand and support earlier, better-informed decisions.

## Key Features

- **CSV transaction upload** — reads financial history using a semicolon (`;`) delimiter and cleans spaces and common formatting in numeric fields.
- **One-click demo mode** — built-in sample coffee-shop data lets reviewers explore the dashboard without uploading a file.
- **What-If scenario simulator** — interactive sliders (`0–80%`) for reducing the top expense leak and increasing revenue, dynamically updating the forecast and chart.
- **Cash-balance forecasting** — projects the balance over a 30-day horizon using daily net cash flow.
- **Cash-shortfall warning** — highlights the first projected date on which the balance falls below zero and the shortfall amount in KZT.
- **Interactive Plotly chart** — displays historical and projected balance, with a green line and a red shaded shortfall zone below zero.
- **Business-health index (0–100)** — a transparent, heuristic indicator based on cash-flow margin, liquidity runway, and forecast solvency.
- **Expense-leak detector** — compares expense categories across two periods and highlights the category with the largest increase.
- **Math Guard self-verification** — checks generated recommendations against `pandas` metrics before displaying them.
- **KZT-first reporting** — financial amounts are displayed in Kazakhstani tenge (`₸`).

## Application Preview

| Store metrics & health index | Store cash-flow chart | Bakery cash-gap chart | Bakery AI recovery plan |
|---|---|---|---|
| ![Store metrics](assets/store.png) | ![Store chart](assets/store1.png) | ![Bakery chart](assets/bakery.png) | ![Bakery AI plan](assets/bakery1.png) |

## How It Works

### Data Flow Architecture

```text
[CSV / Demo Data]
       │
       ▼
[Math Engine (pandas)] ──► Cash-flow metrics, Health Index, Cash-Gap Forecast, What-If (0–80%)
       │
       ▼
[AI Advisor (Gemini)]  ──► Draft 3-step rescue plan (RU + EN)
       │
       ▼
[Critic / Math Guard]  ──► Verifies numbers against pandas metrics (retry / 1x repair if needed)
       │
       ▼
[Streamlit Dashboard]  ──► KPI cards, Plotly chart, What-If sliders, Verified advice, Limitations

```

### Architecture

* **Data & Math Layer (`math_engine.py`)** — parses semicolon-delimited CSVs or generates demo coffee-shop transactions, normalizes dates/types/amounts, runs What-If simulations, computes the health index and cash-gap forecast, and builds the Plotly chart.
* **AI & Verification Layer (`ai_agents.py`)** — calls Google Gemini (`google-genai`) with retry/fallback logic, generates bilingual 3-step recommendations, and audits numerical consistency via **Math Guard**.
* **Presentation Layer (`app.py`)** — provides the Streamlit UI, file uploader, What-If sliders, KPI cards, Plotly visualization, expandable report/table views, and methodology notes.
* **Unit Tests (`test_math.py`)** — automated `pytest` checks validating number/type normalization, leak detection, cash-gap forecasting, health index bounds, and What-If recalculation.

## Comparative Business Analysis (3 Scenarios)

Evaluated on synthetic/test transaction datasets in KZT (baseline What-If `0%`):

| Business Scenario | Current Balance | Cash-Gap Forecast | Deficit | Health Index | Top Expense Leak | Avg. Daily Net Flow |
| --- | --- | --- | --- | --- | --- | --- |
| **Coffee Shop (Demo)** | `13 804 500 ₸` | None projected | `0 ₸` | `100 / 100` | `salaries` (`+260 000 ₸`, `100.0%`) | `+136 717 ₸` |
| **Clothing Store (`clothing_store.csv`)** | `2 090 000 ₸` | None projected | `0 ₸` | `90 / 100` | `inventory` (`0.0%` period delta) | `+118 000 ₸` |
| **Bakery (`bakery_cash_gap.csv`)** | `83 000 ₸` | `2026-10-18` | `10 800 ₸` | `0 / 100` | `flour_ingredients` (`+60 000 ₸`, `63.2%`) | `-13 400 ₸` |

## Technology Stack

| Component | Technology | Purpose |
| --- | --- | --- |
| Application | Python | Core implementation |
| Web interface | Streamlit | Interactive dashboard |
| Data processing | `pandas` | CSV parsing and financial calculations |
| Visualization | Plotly | Interactive cash-balance chart |
| AI advisory & audit | Google Gemini API (`google-genai`) | Bilingual recommendations & Math Guard check |
| Testing | `pytest` | Unit tests for financial calculations |
| Deployment | Streamlit Community Cloud | Public web demo |

## Quick Start

### 1. Clone the repository

```bash
git clone [https://github.com/atalantalab/finguard-ai.git](https://github.com/atalantalab/finguard-ai.git)
cd finguard-ai

```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt

```

If `requirements.txt` is not available yet:

```bash
python -m pip install streamlit pandas plotly google-genai pytest

```

### 3. Configure the Gemini API key

Create a local file named `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"

```

Alternatively, set the `GEMINI_API_KEY` environment variable.

**Security:** Never commit API keys, credentials, or `.streamlit/secrets.toml` to a public repository. Add the secrets file to `.gitignore`. For Streamlit Community Cloud, configure the key in the app’s Secrets settings.

### 4. Run the application and tests

```bash
streamlit run app.py
pytest -v test_math.py

```

### 5. Try the demo

Choose **“Запустить пример кофейни”** (or upload a semicolon-delimited CSV) to explore the dashboard without external setup.

## CSV Data Format

The app expects a semicolon-delimited CSV with transaction records. Core columns:

| Column | Description | Example |
| --- | --- | --- |
| `date` | Transaction date | `2026-12-11` |
| `type` | `income` or `expense` | `expense` |
| `category` | Transaction category | `milk_syrups` |
| `amount_kzt` | Positive transaction amount in KZT | `45000` |
| `description` | Human-readable transaction note | `Milk and syrups purchase` |
| `current_balance` | Balance after the transaction | `906542` |

Example:

```csv
date;type;category;amount_kzt;description;current_balance
2026-12-10;income;sales;185000;Daily coffee shop sales;901000
2026-12-10;expense;milk_syrups;45000;Milk and syrups purchase;856000
2026-12-11;income;sales;190000;Daily coffee shop sales;1046000
2026-12-11;expense;rent;139458;Rent payment;906542

```

## Limitations

* **Sharp inflation spikes:** Linear daily cash-flow projections do not automatically model sudden price shocks from suppliers or rapid input cost inflation.
* **Seasonality without 2+ years of history:** Short transaction histories cannot reliably separate recurring seasonal cycles (such as holidays, weather shifts, or academic terms) from structural trends.
* **Sudden force majeure events:** Unexpected disruptions—such as equipment breakdowns, lease changes, temporary closures, or sharp foot-traffic drops—are outside deterministic baseline forecasts.
* **Heuristic scoring & LLM scope:** The business-health index is a prototype management heuristic (not a bank credit score), and Math Guard checks metric consistency rather than guaranteeing full factual or accounting accuracy.

## Roadmap

* [x] Split code into `math_engine.py`, `ai_agents.py`, and `app.py`
* [x] Add `test_math.py` unit tests and What-If (`0–80%`) scenario sliders
* [x] Create test datasets for a clothing shop and a bakery under cash-gap pressure
* [x] Deploy a public demo through Streamlit Community Cloud
* [ ] Add configurable rent, payroll, supplier-payment, and tax schedules
* [ ] Add exportable PDF/CSV analysis reports and capture final screenshots

## Repository Structure

```text
FinGuard-AI/
├── app.py                  # Streamlit user interface
├── math_engine.py          # Data loading, financial calculations, What-If, Plotly chart
├── ai_agents.py            # Gemini advisor and Math Guard self-verification
├── test_math.py            # Unit tests for math_engine.py
├── requirements.txt        # Python dependencies
├── README.md               # Project overview and documentation
└── assets/                 # Screenshots for the README

```

## Acknowledgements and Documentation Principles

This README follows the idea that project documentation should quickly explain the problem, the solution, how to run the software, and its limitations. GitHub recommends using a README to explain a project’s purpose, usefulness, and getting-started steps. Tom Preston-Werner’s essay on *Readme Driven Development* argues that writing a concise project description helps clarify what the software is intended to do.

* [GitHub Docs: About README files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
* [Tom Preston-Werner: Readme Driven Development](https://tom.preston-werner.com/2010/08/23/readme-driven-development)
* [Federal Reserve Banks: 2024 Small Business Credit Survey — Report on Employer Firms](https://www.fedsmallbusiness.org/-/media/project/clevelandfedtenant/fsbsite/reports/2024/2024-report-on-employer-firms.pdf)

## Author

**Project author:** *atalantalab*

**Project:** FinGuard AI / FinAI

**Purpose:** Financial analytics and AI-assisted cash-flow early warning for small businesses

---

*FinGuard AI is an educational and decision-support prototype. All financial forecasts, scores, and AI-generated suggestions should be reviewed before being used in real business decisions.*

```

```
