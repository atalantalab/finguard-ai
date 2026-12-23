# FinGuard AI

### Cash-flow monitoring and early-warning analytics for small businesses

> FinGuard AI turns transaction history into a clear cash-flow forecast, highlights rising expenses, and helps owners explore practical next steps before a cash shortage becomes urgent.

**Live demo:** [finguard-ai-app.streamlit.app](https://finguard-ai-app.streamlit.app/)  
**Source code:** [github.com/atalantalab/finguard-ai](https://github.com/atalantalab/finguard-ai)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/App-Streamlit-FF4B4B)
![pandas and Plotly](https://img.shields.io/badge/Analytics-pandas%20%7C%20Plotly-150458)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4)

## See it in action

## Bakery cash-gap walkthrough

1. **Problem (`01-problem.png`):** Balance **83,000 ₸**, projected gap **-10,800 ₸** on **2026-10-18**, Health Index **0 / 100**, top leakage `flour_ingredients` (**60,000 ₸; 63.2%**).
   ![Problem](assets/01-problem.png)

2. **What-If simulation (`02-what-if.png`):** Reducing the top leakage by **70%** removes the projected gap (**0 ₸**) and raises the Health Index from **0** to **65 / 100**.
   ![What-If](assets/02-what-if.png)

3. **AI advisor & Math Guard (`03-ai-guard.png`):** Bilingual rescue plan (RU/EN) alongside the Math Guard audit note and regeneration warning.
   ![AI and Math Guard](assets/03-ai-guard.png)

| Store metrics and chart | Store AI advisor and limits | Bakery metrics and cash-gap chart | Bakery AI advisor and limits |
|---|---|---|---|
| ![Store metrics and chart](assets/store2.png) | ![Store AI advisor and limits](assets/store1%20(2).png) | ![Bakery metrics and cash-gap chart](assets/bakery1%20(2).png) | ![Bakery AI advisor and limits](assets/bakery2.png) |

## What it does

Small businesses can look profitable and still lack enough cash when rent, payroll, supplier invoices, or other bills are due. FinGuard AI makes the timing of money in and out easier to see.

Upload a semicolon-delimited transaction CSV or open the built-in coffee-shop demo. The app calculates the financial metrics with Python and pandas, then displays the results in a Streamlit dashboard with an interactive Plotly chart. If configured, Google Gemini turns the calculated report into a short action plan in Russian and English.

### At a glance

- **Forecast:** project the cash balance for 30 days and flag the first projected cash gap.
- **What-If simulator:** use sliders from 0% to 80% to model lower top-category expenses or higher revenue.
- **Expense comparison:** find the category with the largest increase between two periods.
- **Health index:** view a transparent prototype score from 0 to 100.
- **AI action plan:** receive three recommendations in Russian and three in English, with a Math Guard check against the calculated metrics.
- **KZT-first display:** show financial amounts in Kazakhstani tenge (₸).

## Quick start

~~~bash
git clone https://github.com/atalantalab/finguard-ai.git
cd finguard-ai
python -m pip install -r requirements.txt
streamlit run app.py
~~~

Open the local URL printed by Streamlit. Choose **«Запустить пример кофейни»** to explore the dashboard with built-in sample data, or upload your own CSV.

To enable Gemini recommendations, create `.streamlit/secrets.toml`:

~~~toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
~~~

You can also set `GEMINI_API_KEY` as an environment variable. Never commit API keys, credentials, or the secrets file. Add it to `.gitignore`; for Streamlit Community Cloud, enter the key in the app's Secrets settings.

## How it works

1. **Load data.** The app reads a transaction CSV or creates the sample coffee-shop dataset.
2. **Clean and calculate.** `math_engine.py` normalizes dates, transaction types, categories, and amounts, then calculates cash-flow metrics, the health index, the forecast, and expense changes.
3. **Explore scenarios.** What-If sliders recalculate the forecast as revenue or the largest expense category changes.
4. **Draft recommendations.** `ai_agents.py` sends the prepared report to Google Gemini and requests three practical steps in each supported language.
5. **Check the numbers.** The Critic / Math Guard checks numerical claims against the verified pandas metrics. Retry and fallback handling is used when needed.
6. **Review the result.** `app.py` presents the metrics, chart, scenarios, recommendations, and methodology notes in Streamlit.

~~~text
[CSV or demo data]
          │
          ▼
[Math Engine: clean data and calculate metrics]
          │
          ├──► [What-If scenarios and cash-gap forecast]
          │
          ▼
[AI Advisor: draft a 3-step plan in Russian and English]
          │
          ▼
[Critic / Math Guard: compare numbers with pandas metrics]
          │
          ▼
[Streamlit dashboard: KPIs, chart, scenarios, and advice]
~~~

## Sample scenario comparison

These are reference results from the included synthetic or test datasets, using the baseline What-If setting of 0%. They are demonstrations, not current financial statements for real businesses.

| Sample business | Current balance | Projected cash gap | Deficit | Health index | Largest expense change | Average daily net flow |
|---|---:|---|---:|---:|---|---:|
| **Coffee shop demo** | 13,804,500 ₸ | None projected | 0 ₸ | 100 / 100 | salaries (+260,000 ₸; 100.0%) | +136,717 ₸ |
| **Clothing store** | 2,090,000 ₸ | None projected | 0 ₸ | 90 / 100 | inventory (0.0% period change) | +118,000 ₸ |
| **Bakery** | 83,000 ₸ | 2026-10-18* | 10,800 ₸ | 0 / 100 | flour_ingredients (+60,000 ₸; 63.2%) | −13,400 ₸ |

*The bakery date is the result recorded for the sample dataset; it is not a live forecast from today's date.*

## CSV format

The app expects a semicolon-delimited CSV. Amounts are positive values; `type` determines whether each transaction is income or expense. `current_balance` is the balance after the transaction.

| Column | Meaning | Example |
|---|---|---|
| `date` | Transaction date | 2026-12-11 |
| `type` | `income` or `expense` | expense |
| `category` | Expense or income category | milk_syrups |
| `amount_kzt` | Positive amount in KZT | 45000 |
| `description` | Short transaction note | Milk and syrups purchase |
| `current_balance` | Balance after the transaction | 906542 |

~~~csv
date;type;category;amount_kzt;description;current_balance
2026-12-10;income;sales;185000;Daily coffee shop sales;901000
2026-12-10;expense;milk_syrups;45000;Milk and syrups purchase;856000
2026-12-11;income;sales;190000;Daily coffee shop sales;1046000
2026-12-11;expense;rent;139458;Rent payment;906542
~~~

Use consistent dates, transaction types, and categories. The parser cleans spaces and common number formatting, but review your CSV before relying on the results.

## Technology

| Area | Technology | Role |
|---|---|---|
| Application | Python 3.10+ | Core implementation |
| Interface | Streamlit | Upload, controls, dashboard, and tables |
| Financial calculations | pandas | CSV processing and deterministic metrics |
| Charts | Plotly | Interactive cash-balance forecast |
| AI advisor and check | Google Gemini API (`google-genai`) | Bilingual recommendations and Math Guard audit |
| Automated checks | pytest | Calculation and data-handling checks |
| Hosting | Streamlit Community Cloud | Public demo |

## Project structure

~~~text
finguard-ai/
├── app.py                      # Streamlit interface
├── math_engine.py              # Data loading, calculations, What-If, and chart logic
├── ai_agents.py                # Gemini advisor and Math Guard
├── test_math.py                # Unit tests for financial calculations
├── requirements.txt            # Python dependencies
├── coffee_shop_data (4).csv    # Sample coffee-shop dataset
├── README.md                   # Project overview and instructions
└── assets/                     # README screenshots
~~~

Run the calculation tests with:

~~~bash
pytest -v test_math.py
~~~

## Limitations and responsible use

- The baseline forecast projects daily net cash flow from the available history. It does not automatically account for future seasonality, irregular bills, taxes, loan payments, inflation spikes, equipment failures, lease changes, or sudden sales drops unless those effects are represented in the data or scenario.
- Short histories cannot reliably separate seasonal patterns from lasting changes. Two or more years of data may be needed to study longer seasonal cycles.
- The health index is a prototype management heuristic, not a validated credit score, creditworthiness assessment, or lending recommendation.
- Expense changes depend on data quality and the periods selected. A high percentage can result from a very small or zero earlier-period amount.
- Math Guard checks that recommendation numbers match calculated metrics. It does not prove that a recommendation is complete, factually correct, or suitable for the business.
- Gemini-generated suggestions may be incomplete or incorrect. Review them with the business's actual obligations and, when appropriate, an accountant or financial adviser.
- Do not upload account credentials, sensitive personal information, or unredacted banking details to an AI service.
- Demo and comparison data are synthetic or test data. They are not bank statements or evidence of real-business performance.

FinGuard AI is an educational, early-warning, and decision-support prototype. It does not guarantee that a business will avoid insolvency and does not make lending decisions.

## Roadmap

- [x] Split code into `math_engine.py`, `ai_agents.py`, and `app.py`.
- [x] Add `test_math.py` checks and What-If sliders from 0% to 80%.
- [x] Test clothing-store and bakery cash-gap scenarios.
- [x] Deploy the public Streamlit demo.
- [ ] Add configurable rent, payroll, supplier-payment, and tax schedules.
- [ ] Add exportable PDF and CSV reports.
- [ ] Capture and publish a short English-language demo video.

## Documentation

This README puts the purpose, value, preview, and run instructions first so a visitor can understand the project quickly. It follows GitHub's guidance to explain what a repository does, why it is useful, and how to get started, along with the Readme Driven Development idea that writing the explanation helps clarify the product itself.

- [GitHub Docs: About README files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [Tom Preston-Werner: Readme Driven Development](https://tom.preston-werner.com/2010/08/23/readme-driven-development)
- [Federal Reserve Banks: 2024 Small Business Credit Survey — Report on Employer Firms](https://www.fedsmallbusiness.org/-/media/project/clevelandfedtenant/fsbsite/reports/2024/2024-report-on-employer-firms.pdf)

The Federal Reserve survey cited above covers U.S. employer firms: 49% reported uneven cash flow and 52% reported difficulty paying operating expenses. These figures illustrate the problem; they are not estimates for Kazakhstan.

## Author

**Project author:** [atalantalab](https://github.com/atalantalab)  
**Project:** FinGuard AI  
**Focus:** Financial analytics and AI-assisted cash-flow early warning for small businesses

---

*Review all forecasts, scores, and AI-generated suggestions before using them in real business decisions.*
