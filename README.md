# Zippto – Night Delivery Business Analytics

An end-to-end Data Analytics project analyzing the business performance, customer behavior, and profitability of midnight-to-4 AM grocery deliveries for Zippto, a 10-minute grocery delivery platform.

## Project Overview

Zippto launched midnight-to-4 AM grocery delivery across four cities and introduced a free night delivery experiment for a randomly assigned group of customers.

The objective of this project is to evaluate whether night delivery is commercially sustainable, understand customer ordering behavior, measure operational performance, and assess the impact of free delivery on night orders.

This project uses Python for data cleaning and business analysis and Power BI for interactive data visualization.

## Business Problem

Zippto wants to understand:

- Is night delivery generating profitable business?
- How does night delivery perform compared to daytime delivery?
- Which cities are performing well or poorly?
- Are customers ordering repeatedly during night hours?
- Does free delivery increase night order frequency?
- Should Zippto continue, optimize, or reconsider its night delivery strategy?

## Project Objectives

1. Clean and validate raw business datasets.
2. Analyze night vs day order performance.
3. Calculate city-wise revenue and contribution margins.
4. Evaluate customer retention and refund behavior.
5. Measure the impact of the free delivery experiment.
6. Build an interactive Power BI dashboard.
7. Provide data-driven business recommendations.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Data cleaning and analysis |
| Pandas | Data manipulation |
| NumPy | Numerical operations |
| Power BI | Interactive dashboards |
| DAX | Business calculations |
| Excel / CSV | Dataset storage |
| Git & GitHub | Version control |

## Dataset Description

The project uses the following datasets:

| Dataset | Description |
|---|---|
| orders.csv | Order transactions and delivery information |
| customers.csv | Customer details and city information |
| stores.csv | Store details and night delivery availability |
| riders.csv | Rider information |
| experiment_assignment.csv | Free delivery and control group assignments |
| cost_rider_by_hour.csv | Hour-wise rider cost |
| cost_sheet.json | Business cost assumptions |

## Business Definitions

- Night orders: Orders placed between 12:00 AM and 4:00 AM IST.
- Day orders: Orders placed during all other hours.
- Launch date: 28 September 2026.
- Analysis period: 16 weeks.
- Net GMV: Gross merchandise value minus refunds.
- Night contribution margin: Net revenue after applicable discounts and operational costs.

## Data Cleaning

The raw dataset required several data quality improvements:

- Removed duplicate order records.
- Standardized inconsistent city names.
- Converted UTC timestamps into Indian Standard Time (IST).
- Preserved timestamps already recorded in IST.
- Standardized order statuses.
- Identified and excluded test orders from business KPIs.
- Linked refund records to their original delivered orders.
- Converted numeric columns into appropriate data types.

The original raw datasets were preserved, and cleaned data was saved separately.

## Business Questions

The analysis addresses the following 12 questions:

1. How many delivered orders were recorded across the entire analysis period?
2. What is the city-wise net GMV since launch?
3. What percentage of orders were placed during night hours?
4. How does Average Order Value (AOV) compare between night and day?
5. How does on-time delivery performance compare between night and day?
6. What is the contribution margin per order for night and day deliveries?
7. Which city has the most negative night contribution margin?
8. What percentage of night customers placed two or more night orders?
9. How does the refund rate compare between night and day?
10. How many duplicate order rows were removed?
11. How many raw order rows contained UTC timestamps?
12. How did night orders per assigned user differ between free delivery and control groups?

## Key Findings

The following are preliminary findings from the Python analysis:

| Metric | Result |
|---|---:|
| Total delivered orders | 316,981 |
| Duplicate rows removed | 3,702 |
| Night delivered orders since launch | 29,343 |
| Night order share | 16.89% |
| Night AOV | ₹475.08 |
| Day AOV | ₹575.30 |
| Night on-time delivery | 80.31% |
| Day on-time delivery | 66.58% |
| Night repeat rate | 85.72% |
| Night contribution margin/order | -₹24.36 |
| Day contribution margin/order | ₹94.88 |

### City-wise Night Contribution Margin

| City | Contribution Margin / Order |
|---|---:|
| Hyderabad | -₹54.67 |
| Gurugram | -₹53.49 |
| Mumbai | -₹12.34 |
| Bengaluru | -₹4.69 |

### Free Delivery Experiment

| Experiment Group | Night Orders per Assigned User |
|---|---:|
| Free Delivery | 0.7467 |
| Control | 0.6501 |
| Percentage Lift | 14.85% |

These results indicate that free delivery was associated with higher night ordering frequency. However, the profitability impact must also be evaluated before making a final business decision.

## Power BI Dashboard

The project dashboard is designed around four analytical sections:

### 1. Executive Overview
- Total delivered orders
- Net GMV
- Average Order Value
- Night order share
- On-time delivery percentage
- Weekly order trends

### 2. Night vs Day Performance
- Night vs day order comparison
- AOV comparison
- Delivery performance
- Refund rate
- Customer repeat rate

### 3. City & Profitability Analysis
- City-wise net GMV
- Contribution margin per order
- Operational costs
- Hour-wise profitability
- City-level performance comparison

### 4. Experiment Analysis
- Free delivery vs control
- Night orders per assigned user
- Percentage lift
- Weekly experiment trends
- Customer ordering behavior

## Project Structure

```text
Zippto/
│
├── data/
│   ├── raw/
│   │   ├── orders.csv
│   │   ├── customers.csv
│   │   ├── stores.csv
│   │   ├── riders.csv
│   │   ├── experiment_assignment.csv
│   │   ├── cost_rider_by_hour.csv
│   │   └── cost_sheet.json
│   │
│   └── processed/
│       └── orders_cleaned_final.csv
│
├── analysis/
│   └── business_analysis.py
│
├── dashboard/
│   └── Zippto_Dashboard.pbix
│
├── README.md
└── requirements.txt
```

## How to Run the Project

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Zippto
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Activate the Environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install pandas numpy
```

### 5. Run the Analysis

```bash
python analysis/business_analysis.py
```

The analysis generates cleaned datasets and business analysis reports inside the processed data directory.

### 6. Open the Power BI Dashboard

Open the `.pbix` file using Power BI Desktop.

## Business Recommendations

Based on the preliminary findings:

1. Review the cost structure of night delivery before expanding operations.
2. Prioritize cost optimization in Hyderabad and Gurugram.
3. Investigate why daytime delivery has lower on-time performance.
4. Evaluate whether free delivery increases profitable customer activity.
5. Monitor repeat customers and refund behavior to improve long-term performance.

## Learning Outcomes

Through this project, I gained practical experience in:

- Real-world data cleaning and preprocessing.
- Exploratory Data Analysis (EDA).
- Business KPI development.
- Revenue and contribution margin analysis.
- A/B experiment evaluation.
- Python-based data analysis.
- Power BI dashboard development.
- Translating analytical results into business recommendations.

## Author👤

**Vivek Belwal**

GitHub: [Your GitHub Profile](https://github.com/vivek-belwal)

LinkedIn: [Your LinkedIn Profile](www.linkedin.com/in/vivek-belwal-7201a13a7)

---

*This project was developed as a practical business analytics case study to understand the profitability and operational performance of a quick-commerce night delivery service.*
