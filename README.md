# FinGuard AI
### AI-Assisted Cash-Flow Monitoring and Early-Warning Analytics for Small Businesses

> **FinGuard AI helps small-business owners understand their cash position, spot rising expense categories, and explore practical actions before a potential cash shortfall becomes urgent.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/App-Streamlit-FF4B4B)](https://streamlit.io/)
[![Analytics](https://img.shields.io/badge/Analytics-pandas%20%7C%20Plotly-150458)](https://pandas.pydata.org/)
[![AI](https://img.shields.io/badge/AI-Google%20Gemini-4285F4)](https://ai.google.dev/)

**Live demo:** [https://finguard-ai-app.streamlit.app/] (https://finguard-ai-app.streamlit.app/) 
**Repository:** _This GitHub repository_

---

## The Problem

Small businesses can be profitable on paper and still struggle to pay rent, payroll, suppliers, or other bills on time. The challenge is often not simply how much a business earns, but **when cash enters and leaves the business** and whether enough cash is available when a payment is due.

The Federal Reserve Banks’ *2024 Report on Employer Firms* found that among surveyed U.S. employer firms, **49% reported uneven cash flow**, while 52% reported challenges paying operating expenses. These findings illustrate the importance of cash-flow visibility; they are not Kazakhstan-specific statistics and should not be interpreted as estimates for Kazakhstani businesses.  
Source: [2024 Small Business Credit Survey — Report on Employer Firms](https://www.fedsmallbusiness.org/-/media/project/clevelandfedtenant/fsbsite/reports/2024/2024-report-on-employer-firms.pdf)

Many small-business owners rely on spreadsheets or review their finances only after a problem appears. FinGuard AI is designed as an accessible, visual early-warning tool that turns transaction history into a clearer cash-flow picture and a short list of possible next actions.

## The Solution

FinGuard AI is a Python-based financial analysis web application built with Streamlit. It allows users to upload a transaction CSV or launch a built-in sample business with one click.

The application combines **deterministic financial calculations** with an **AI-generated advisory layer**:

1. **Math Agent** — calculates cash-flow metrics, projects the balance, identifies potential cash-shortfall dates, estimates a business-health indicator, and detects expense categories with the largest increase.
2. **AI Advisor Agent** — receives the prepared metrics and produces a concise action plan in Russian and English. The AI advises on the figures; it does not replace or independently verify the accounting calculations.

The goal is to make financial warning signs easier to understand and support earlier, better-informed decisions.

## Key Features

- **CSV transaction upload** — reads financial history using a semicolon (`;`) delimiter and cleans spaces and common formatting in numeric fields.
- **One-click demo mode** — built-in sample coffee-shop data lets reviewers explore the dashboard without uploading a file.
- **Cash-balance forecasting** — projects the balance over a configurable horizon using average daily net cash flow.
- **Cash-shortfall warning** — highlights the first projected date on which the balance falls below zero, when that event occurs within the forecast window.
- **Interactive Plotly chart** — displays historical and projected balance, with a green positive-balance line and a red shaded area below zero.
- **Business-health index (0–100)** — a transparent, heuristic indicator based on selected cash-flow and liquidity measures.
- **Expense-leak detector** — compares expense categories across two periods and highlights the category with the largest absolute increase.
- **Gemini-powered action plan** — returns three practical recommendations in Russian and three in English, grounded in the report’s metrics.
- **KZT-first reporting** — financial amounts are displayed in Kazakhstani tenge (₸).

## Application Preview

_Add screenshots or GIFs here once captured from the working app._

| Store metrics & health index | Store cash-flow chart | Bakery cash-gap chart | Bakery AI recovery plan |
|---|---|---|---|
| ![Store metrics](assets/store.png) | ![Store chart](assets/store1.png) | ![Bakery chart](assets/bakery.png) | ![Bakery AI plan](assets/bakery1.png) |

Suggested screenshots:
- `assets/store.png` — profitable store metrics and health index
- `assets/store1.png` — profitable store cash-flow chart
- `assets/bakery.png` — bakery cash-gap / loss chart
- `assets/bakery1.png` — bakery AI recovery plan

## How It Works

```mermaid
flowchart TD
    A[CSV transaction history] --> B[Data cleaning and validation]
    B --> C[Math Agent: pandas calculations]
    C --> D[Financial report: KZT metrics]
    D --> E[Streamlit dashboard and Plotly chart]
    D --> F[AI Advisor Agent: Google Gemini]
    F --> G[3 recommendations in Russian]
    F --> H[3 recommendations in English]
    E --> I[Owner reviews warning signs]
    G --> I
    H --> I
```

### Architecture

**Data layer**
- Reads transaction records from a CSV file.
- Normalizes dates, transaction types, categories, and numeric amounts.
- Sorts records chronologically and prepares the dataset for analysis.

**Math Agent**
- Aggregates income and expenses.
- Calculates average daily income, expenses, and net cash flow.
- Projects the balance over the forecast period.
- Finds the first projected negative balance, if any.
- Compares expense-category totals between periods.
- Produces a heuristic health index and a structured report.

**Dashboard**
- Streamlit provides the user interface, upload control, demo button, metric cards, and data tables.
- Plotly visualizes historical and forecast balances.

**AI Advisor Agent**
- Sends the calculated report to Google Gemini.
- Requests a concise bilingual plan linked to reported figures.
- Checks that the response contains exactly three items in each language.

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Application | Python | Core implementation |
| Web interface | Streamlit | Interactive dashboard |
| Data processing | pandas | CSV parsing and financial calculations |
| Visualization | Plotly | Interactive cash-balance chart |
| AI advisory | Google Gemini API (`google-genai`) | Bilingual action recommendations |
| Deployment | Streamlit Community Cloud | Public web demo |

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/atalantalab/finguard-ai.git
cd FinGuard-AI
```

Replace `atalantalab/finguard-ai` with the actual repository address.

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

If `requirements.txt` is not available yet:

```bash
python -m pip install streamlit pandas plotly google-genai
```

### 3. Configure the Gemini API key

Create a local file named `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

Alternatively, set the `GEMINI_API_KEY` environment variable.

**Security:** Never commit API keys, credentials, or `.streamlit/secrets.toml` to a public repository. Add the secrets file to `.gitignore`. For Streamlit Community Cloud, configure the key in the app’s Secrets settings.

### 4. Run the application

```bash
streamlit run app.py
```

Open the local URL shown by Streamlit in your browser.

### 5. Try the demo

Choose **“Run Coffee Shop Demo”** (or the equivalent demo button in the interface) to load the built-in sample dataset. No external CSV is required for the demo.

## CSV Data Format

The app expects a semicolon-delimited CSV with transaction records. Core columns:

| Column | Description | Example |
|---|---|---|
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

Use consistent transaction types and dates. Amounts should be positive transaction values; the `type` column determines whether the transaction is income or expense. `current_balance` should represent the balance after each transaction.

## Example Use Case

A coffee-shop owner uploads several months of transaction history. FinGuard AI summarizes the current balance and average daily cash movement, projects the balance, and identifies expense categories whose costs have increased between periods. The dashboard makes potential payment pressure visible, and the AI advisor proposes a short set of actions—such as reviewing supplier prices, reducing avoidable spending, or planning cash reserves around upcoming obligations.

The built-in sample data is **synthetic demonstration data**. It is not a verified bank statement or evidence of the performance of a real coffee shop.

## Project Impact

FinGuard AI demonstrates how lightweight data analytics and generative AI can be combined to make financial information more understandable for small-business owners.

Potential value:
- Improve visibility into cash-flow patterns and upcoming risks.
- Help owners investigate rising expense categories sooner.
- Turn a financial summary into a short, accessible action checklist.
- Provide an interactive prototype for exploring early-warning financial analytics.

The project is an **early-warning and decision-support prototype**. It does not guarantee that a business will avoid insolvency, and it does not make lending decisions.

## Limitations and Responsible Use

- The forecast is an estimate based on historical averages. It may not capture seasonality, irregular bills, future sales changes, taxes, loan repayments, or payment timing unless those are represented in the transaction data and model.
- The health index is a heuristic score designed for this prototype. It is **not a validated bank credit score**, creditworthiness assessment, or lending recommendation.
- Expense-growth results depend on the chosen comparison periods and data quality. A category may show a high percentage increase simply because its earlier-period spending was small or zero.
- Gemini-generated recommendations may be incomplete or incorrect. Review them against the business’s actual situation before taking action.
- Do not upload sensitive personal information, account credentials, or unredacted banking details to an AI service.
- This application is not a substitute for an accountant, financial adviser, or lender’s formal assessment.

## Roadmap

- [ ] Validate CSV parsing against additional bank-export formats.
- [ ] Add configurable rent, payroll, supplier-payment, and tax schedules.
- [ ] Add stress scenarios for lower sales and higher expenses.
- [ ] Improve forecast logic with recurring obligations and seasonality.
- [ ] Add unit tests for calculations, data cleaning, and edge cases.
- [ ] Create test datasets for a profitable clothing shop and a bakery under financial pressure.
- [ ] Add exportable PDF/CSV analysis reports.
- [ ] Capture screenshots and publish a short English-language demo video.
- [ ] Deploy a public demo through Streamlit Community Cloud.

## Repository Structure

```text
FinGuard-AI/
├── app.py                  # Streamlit application
├── coffee_shop_data.csv    # Optional sample transaction file
├── requirements.txt        # Python dependencies
├── .gitignore              # Excludes secrets and local files
├── README.md                # Project overview and documentation
└── docs/
    └── images/              # Screenshots for the README
```

Adjust this structure to match the files actually committed to the repository.

## Acknowledgements and Documentation Principles

This README follows the idea that project documentation should quickly explain the problem, the solution, how to run the software, and its limitations. GitHub recommends using a README to explain a project’s purpose, usefulness, and getting-started steps. Tom Preston-Werner’s essay on *Readme Driven Development* argues that writing a concise project description helps clarify what the software is intended to do.

- [GitHub Docs: About README files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [Tom Preston-Werner: Readme Driven Development](https://tom.preston-werner.com/2010/08/23/readme-driven-development)
- [Federal Reserve Banks: 2024 Small Business Credit Survey — Report on Employer Firms](https://www.fedsmallbusiness.org/-/media/project/clevelandfedtenant/fsbsite/reports/2024/2024-report-on-employer-firms.pdf)

## Author

**Project author:** _atalantalab_  
**Project:** FinGuard AI / FinAI  
**Purpose:** Financial analytics and AI-assisted cash-flow early warning for small businesses

---

*FinGuard AI is an educational and decision-support prototype. All financial forecasts, scores, and AI-generated suggestions should be reviewed before being used in real business decisions.*
