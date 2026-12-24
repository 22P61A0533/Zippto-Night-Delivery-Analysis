# Zippto Night Delivery Analysis

**India AI Open – Round 2 | Data Analyst (Build)**

## Project Overview

Zippto is a 10-minute grocery delivery application that launched midnight-to-4 AM delivery across four cities. This project analyzes whether night delivery is financially sustainable and whether offering free delivery increases customer engagement and ordering frequency.

The analysis covers data quality, unit economics, 12 business questions, a randomized free-delivery experiment, and an interactive Power BI dashboard.

## Dataset Information

The original dataset contains approximately 340,000 raw order rows across 16 weeks, beginning 3 August 2026.

The analysis uses:
- Order transactions and refund records
- Customer, store and rider information
- Experiment assignment data
- Gross margin, packaging and night store cost assumptions
- Rider cost by hour

The dataset contains data quality issues, including duplicate records, inconsistent city names, mixed UTC and IST timestamps, test orders and refund records.

**Data availability:** The public repository includes analysis scripts and selected aggregated outputs. Raw transactions and customer-level data are excluded.

## Project Objectives

1. Clean and validate the raw data.
2. Calculate contribution margin by city and hour band.
3. Answer all 12 business questions using SQL and Python.
4. Evaluate the free-delivery experiment.
5. Build and validate an interactive Power BI dashboard.
6. Prepare a one-page CFO recommendation memo.
7. Document the use and validation of AI.

## Project Structure

```text
Zippto_Night_Delivery_Analysis/
│
├── Python/
│   └── Python analysis scripts
│
├── SQL/
│   └── SQL queries
│
├── DataFiles/
│   └── Approved aggregated CSV and JSON files
│
├── Other/
│   └── Analysis summary text files
│
├── Reports/
│   ├── M6_CFO_Memo.docx
│   ├── Zippto_Final_Report.docx
│   └── Zippto_Final_Report.pdf
│
├── questions.md
├── README.md
└── .gitignore
```

The Power BI `.pbix` file and SQLite database are maintained locally and excluded from the public repository.

## Analysis Modules

### M1 – Data Quality
- Identified and removed duplicate records.
- Standardized city names.
- Converted timestamps to IST.
- Separated refunds from delivered orders.
- Removed test orders.
- Validated the cleaned datasets.

### M2 – Unit Economics
- Calculated net revenue and contribution margin.
- Included rider, packaging and night store costs.
- Compared night and day profitability.
- Analyzed profitability by city and hour band.

### M3 – Business Questions
- Answered all 12 business questions.
- Created SQL queries.
- Compared SQL and Python results.

### M4 – Experiment Analysis
- Checked randomization and baseline balance.
- Compared conversion, order frequency, AOV and contribution margin.
- Calculated statistical significance and confidence intervals.
- Examined weekly trends for possible novelty effects.

### M5 – Power BI Dashboard
- Created KPI cards and business performance charts.
- Compared city-wise night delivery performance.
- Visualized control versus free-delivery experiment results.
- Included weekly experiment trends.
- Added interactive City, Night/Day and Experiment Group slicers.
- Verified dashboard calculations against Python analysis outputs.

**Status:** Dashboard completed and locally validated. Online publication is not included in this repository.

### M6 – CFO Memo
Prepared a business recommendation supported by financial and experimental evidence.

### M7 – AI Judgment
Documented where AI assisted the analysis, how outputs were validated and the importance of independently checking AI-generated results.

## Key Findings

- Total cleaned delivered orders: **316,981**.
- Night delivered orders since launch: **29,343**.
- Night contribution margin: **-₹7,14,893.05**.
- Night contribution margin per order: **-₹24.36**.
- Non-night contribution margin per order: **₹94.90**.
- Free delivery increased night orders per assigned user by approximately **14.85%**.
- Free delivery also resulted in lower contribution margin per assigned user.
- The observed conversion-rate difference was not statistically significant.

## Tools and Technologies

- Python
- SQL
- SQLite
- Power BI

## Conclusion

The analysis indicates that night delivery is currently contribution-margin negative. Although free delivery increased ordering frequency and GMV per assigned user, it also worsened contribution margin per user.

The findings do not support a universal free-delivery rollout without further cost optimization and targeted experimentation.