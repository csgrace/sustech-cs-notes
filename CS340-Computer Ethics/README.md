# Computational Ethics — Bias Mitigation in Employment Prediction

[![SUSTech](https://img.shields.io/badge/SUSTech-CS340-8B5CF6?style=flat-square)](#)
[![Course](https://img.shields.io/badge/Course-Computational%20Ethics-purple?style=flat-square)](#)
[![Language](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-TensorFlow%20%2B%20Fairlearn-orange?style=flat-square)](#)
[![Status](https://img.shields.io/badge/Status-Completed-success?style=flat-square)](#)

> **CS340 Computational Ethics — Capstone Project**

This project tackles algorithmic bias in a real-world employment prediction model. Using the ACSEmployment dataset (646,917 records from the American Community Survey), we implemented and evaluated multiple bias mitigation techniques — spanning data pre-processing, train-time adversarial debiasing, and post-processing calibration — to reduce disparate impact across sensitive attributes (SEX and RAC1P) while preserving predictive accuracy.

---

## Problem Statement

The task is to predict employment status (`EMPLOYED`) based on demographic, education, and household features. Standard ML models trained on this data inadvertently encode societal biases, leading to systematically different error rates across gender and racial groups. 

**Challenge**: Improve fairness metrics across 13 evaluation criteria without significantly sacrificing overall accuracy.

---

## Dataset

| Property | Detail |
|----------|--------|
| **Source** | American Community Survey (ACS) PUMS 2018 |
| **Geography** | California (CA) & Texas (TX) |
| **Size** | 646,917 records |
| **Features** | Age, education, marital status, disability, citizenship, migration, military, ancestry, etc. |
| **Target** | `EMPLOYED` (binary) |
| **Sensitive Attributes** | `SEX` (gender), `RAC1P` (race) |

---

## Architecture

```
+-----------------------------------------------------------------------+
|                     Bias Mitigation Pipeline                           |
+-----------------------------------------------------------------------+
                                                                        |
    +------------------+     +------------------+     +------------------+
    |   Raw Dataset    | --> |  Pre-processing  | --> |  Bias Mitigation |
    |  ACSEmployment   |     │  -- Balancing    |     │  -- Pre-process  |
    |  646K records    |     │  -- Re-weighing  |     │  -- In-process   |
    +------------------+     +------------------+     │  -- Post-process |
                                                       +------------------+
                                                                |
                                                                v
    +------------------+     +------------------+     +------------------+
    |   Evaluation     | <-- |   Fairness       | <-- |  Trained Model   |
    |   13 Metrics     |     │   Metrics        |     │  (Debiased)      |
    +------------------+     +------------------+     +------------------+
```

---

## Bias Mitigation Methods

### 1. Data Pre-processing
| Technique | Mechanism | Effect |
|-----------|-----------|--------|
| **Sample Re-weighting** | Adjusts instance weights to equalize group distributions | Balances label distribution across groups without data loss |
| **Down-sampling** | Removes majority-group samples to match minority size | Simple but discards information |
| **Sensitive Attribute Removal** | Drops `SEX` / `RAC1P` columns from features | Limited — correlated proxy features remain |

### 2. Train-time Processing (In-process)
| Technique | Mechanism | Effect |
|-----------|-----------|--------|
| **Adversarial Debiasing** | Adds auxiliary head to predict sensitive attribute; maximizes main loss while minimizing adversary's accuracy | Forces representations to be uninformative of protected attributes |
| **MinDiff (TensorFlow)** | Penalizes distributional difference (FNR gap) between groups during training | Directly minimizes the fairness gap metric |
| **Feature Importance Constraints** | Restricts model from relying on high-contribution proxy features | Requires reliable feature attribution scores |

### 3. Post-processing
| Technique | Mechanism | Effect |
|-----------|-----------|--------|
| **Threshold Calibration** | Adjusts decision thresholds per group to equalize error rates | Requires sensitive attribute at inference time (privacy concern) |
| **Output Distribution Matching** | Forces predicted outcomes to match training-set group proportions | Simple but may harm individual predictions |

---

## Repository Structure

```
CS340-Project/
|-- benchmark/
|   |-- benchmark.ipynb              # Baseline model — full training & evaluation pipeline
|   |-- benchmark_result/            # Cached baseline predictions and metrics
|
|-- fairness/
|   |-- bias_mitigation_methods.py   # Custom bias mitigation implementations
|   |-- fairness_project_outputs/    # Debiased model predictions and metrics
|
|-- reports/
|   |-- REPORT.md                    # Detailed project report (Markdown)
|   |-- REPORT.pdf                   # Detailed project report (PDF)
|   |-- cs340.pptx                   # Final presentation slides
|   |-- CS340 Final Project.pdf      # Project requirements and grading rubric
|   |-- 优化重点.pdf                  # Optimization focus notes
|
|-- data/
|   |-- acsemployment_2018_ca_tx.csv # ACSEmployment dataset (646,917 records)
|
|-- requirements.txt                 # Python dependencies
|-- .gitattributes
|-- README.md
```

---

## Evaluation Metrics

The project is evaluated on **13 core metrics** spanning accuracy and fairness dimensions:

| Category | Metrics |
|----------|---------|
| **Accuracy** | Overall accuracy, precision, recall, F1-score |
| **Fairness (Group)** | Demographic parity difference, equalized odds difference, FPR/FNR gap |
| **Fairness (Intersectional)** | Cross-group disparity (gender x race) |
| **Tradeoff** | Accuracy-fairness Pareto frontier |

**Grading scale**: Outperform the benchmark on ≥10 of 13 metrics for maximum score.

---

## Quick Start

```bash
git clone https://github.com/csgrace/CS340-Project.git
cd CS340-Project

# Install dependencies
pip install -r requirements.txt

# Run baseline model
cd benchmark && jupyter notebook benchmark.ipynb

# Run bias mitigation methods
cd .. && python fairness/bias_mitigation_methods.py
```

---

## Technologies

| Tool | Usage |
|------|-------|
| **Python 3.10+** | Core language |
| **TensorFlow** | Model training, MinDiff implementation |
| **Fairlearn** | Fairness metric evaluation, mitigation algorithms |
| **Pandas / NumPy** | Data processing, feature engineering |
| **Matplotlib / Seaborn** | Visualization of fairness metrics |

---

## Results

Our three-stage hybrid pipeline (**UltimateHybrid**) was evaluated against the baseline logistic regression model across 13 metrics. Final score: **Level 5 (10 / 13 metrics outperformed)**.

### Overall Performance

| Metric | Baseline | UltimateHybrid | Change |
|--------|----------|----------------|--------|
| **Binary Accuracy** | 0.7739 | **0.8178** | +4.4% |
| **Precision** | 0.7200 | **0.7714** | +5.1% |
| **Recall** | 0.8225 | **0.8514** | +2.9% |
| **F1 Score** | 0.7678 | **0.8094** | +4.2% |
| AUC | **0.8503** | 0.8312 | -1.9% |

### Fairness Gaps (Lower is Better)

| Metric | Baseline | UltimateHybrid | Reduction |
|--------|----------|----------------|-----------|
| **Equal Opportunity Gap** | 0.0956 | **0.0058** | **94%** |
| **FNR Gap** | 0.0956 | **0.0058** | **94%** |
| **Demographic Parity Gap** | 0.0874 | **0.000008** | **~100%** |
| **Disparate Impact** | 0.8449 | **0.999983** | near-ideal 1.0 |

### Key Takeaways

- Both **accuracy AND fairness improved** simultaneously — no trade-off on key metrics
- FNR gap (employed women incorrectly predicted as unemployed) nearly eliminated
- Female group accuracy rose from 0.7518 → 0.7907 (+3.9%)
- Male group accuracy rose from 0.7968 → 0.8459 (+4.9%)
- Demographic parity nearly perfect (0.5283 vs. 0.5191 selection rates)

### Comparison: Benchmark MinDiff vs Our Hybrid

| Aspect | Benchmark (MinDiff) | Our UltimateHybrid |
|--------|---------------------|--------------------|
| **Approach** | Single-stage (in-process) | Three-stage (pre + in + post) |
| **Overall Accuracy** | 0.8176 | **0.8178** |
| **FNR Gap Reduction** | 71% (0.082→0.024) | **94%** (0.0956→0.0058) |
| **Demographic Parity** | Partial | **Near-zero gap** |
| **Base Model** | Neural Network (TF) | HistGradientBoosting (sklearn) |

---

## Highlights

| Feature | Description |
|---------|-------------|
| **Multi-strategy debiasing** | Combines pre-processing (re-weighing), in-process (adversarial loss + MinDiff), and post-processing (threshold calibration) |
| **Intersectional fairness** | Evaluates and mitigates bias across compound groups (gender x race) |
| **Production-grade pipeline** | End-to-end workflow from raw CSV to fairness evaluation report |
| **13-metric benchmarking** | Rigorous comparison against baseline across accuracy and fairness dimensions |
| **ACS real-world data** | 646,917 records from U.S. Census Bureau American Community Survey |
