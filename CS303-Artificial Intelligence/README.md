# Artificial Intelligence (CS303)

[![SUSTech](https://img.shields.io/badge/SUSTech-CS303-8B5CF6?style=flat-square)](#) [![Language](https://img.shields.io/badge/Python-Notebooks-blue?style=flat-square&logo=python)](https://www.python.org/) [![Course](https://img.shields.io/badge/Course-Artificial%20Intelligence-purple?style=flat-square)](#) [![Status](https://img.shields.io/badge/Status-Completed-success?style=flat-square)](#)

> **CS303 Artificial Intelligence — Complete Course Repository**
>
> This repository contains the full collection of lecture materials, lab exercises, and course projects for SUSTech CS303 Artificial Intelligence. Covering foundational topics from classical search algorithms and logic to modern machine learning and neural networks.

---

## Problem Statement

This course repository covers two major applied AI projects implementing core techniques from the lecture series:

- **Project 1** — Build a strong Othello (Reversi) game agent using adversarial search with advanced evaluation heuristics
- **Project 2** — Solve a real-world binary classification task (Adult Census Income prediction) using a comprehensive ML pipeline

---

## Projects

### Project 1 — Othello/Reversi AI ♟️

Implement an intelligent Othello-playing agent that combines multiple AI techniques to compete effectively in tournament play.

#### Methods

| Method | Description |
|--------|-------------|
| **Alpha–Beta Pruning** | Iterative deepening with configurable time-per-move cap (~5s) |
| **MCTS-style Rollouts** | UCB-based exploration with epsilon-greedy rollout policy |
| **Heuristic Evaluation** | Positional weight matrix, mobility count, frontier disk count, parity |
| **Dynamic Strategy** | Corner prioritization, X/C-square penalties, flip-weight tuning |
| **Move Ordering & Caching** | Significantly prunes search tree; early-stop in rollouts for efficiency |

```
+-----------------------------------------------------------+
|                  Othello AI Agent Architecture            |
+-----------------------------------------------------------+
|  +-----------+    +------------------+    +----------------+|
|  | Game      | -> | Search Engine    | -> | Move           ||
|  | Board     |    | -- Alpha-Beta    |    | Selection      ||
|  | State     |    | -- Iterative     |    +----------------+|
|  +-----------+    | Deepening        |          |           |
|                   +------------------+          v           |
|                   +------------------+    +----------------+|
|                   | Heuristic Eval   | -> | Opponent       ||
|                   | -- Position      |    | Modeling       ||
|                   | -- Mobility      |    +----------------+|
|                   +------------------+                     |
|                   +------------------+                     |
|                   | UCB Rollout      |                     |
|                   | -- Exploration   |                     |
|                   +------------------+                     |
+-----------------------------------------------------------+
```

**Folder**: [project/project1/](https://github.com/csgrace/Artificial_Intelligence/tree/main/project/project1)

---

### Project 2 — Adult Census Income Prediction 📊

Binary classification on the Adult Census Income dataset (">50K" vs "<=50K") with a comprehensive ML pipeline.

#### Pipeline

| Stage | Details |
|-------|---------|
| **Data Processing** | Column normalization, missing value imputation, one-hot encoding, scaling |

**Models**: Logistic Regression · SVM · Random Forest · Gradient Boosting · HistGradientBoosting · KNN · Decision Tree · MLP · XGBoost

| **Evaluation** | Accuracy · Precision · Recall · F1 · ROC-AUC · Confusion Matrix |
| **Reproducibility** | Fixed train/validation/test splits · parallel jobs · seed control |

```
+---------------------------------------------------------------+
|                        ML Pipeline                            |
+---------------------------------------------------------------+
|  +----------------+    +------------------+    +----------------+|
|  | traindata.csv  | -> | Feature          | -> | 9 ML Models    ||
|  | trainlabel.txt |    | Engineering      |    | Training       ||
|  +----------------+    +------------------+    +----------------+|
|                              |                          v     |
|                              v                   +----------------+|
|  +----------------+    +------------------+    | Evaluation     ||
|  | testdata.csv   | -> | Predictions      | -> | 6+ Metrics     ||
|  +----------------+    | Output           |    +----------------+|
|                        +------------------+                     |
+---------------------------------------------------------------+
```

**Folder**: [project/project2/](https://github.com/csgrace/Artificial_Intelligence/tree/main/project/project2)

**Detailed Guide**: [project2/code/readme.md](https://github.com/csgrace/Artificial_Intelligence/blob/main/project/project2/12311043_%E9%AD%8F%E5%AE%87%E6%B8%85/code/readme.md)

---

## Quick Start

```bash
git clone https://github.com/csgrace/Artificial_Intelligence.git
cd Artificial_Intelligence

# Run Project 1 (Othello AI)
cd project/project1
# See game.py for search switches and configuration

# Run Project 2 (Income Prediction)
cd ../project2
python project2.py
# Requires: traindata.csv, trainlabel.txt, testdata.csv in same directory
```

---

## Technologies

| Tool | Usage |
|------|-------|
| **Python 3** | Core language for all projects and labs |
| **NumPy / Pandas** | Data processing, feature engineering |
| **Scikit-learn** | ML models (SVM, RF, KNN, Decision Tree, etc.) |
| **XGBoost** | Gradient boosting classifier |
| **Matplotlib** | Visualization of results and model comparisons |
| **Jupyter Notebook** | Lab exercises and practice |

---

## Repository Structure

```
Artificial_Intelligence/
|-- lecture/           # Lecture PDFs (14 sessions)
|   |-- Lec0_Course Information.pdf ~ Lec14_Ensemble & Clustering.pdf
|-- lab/               # Lab exercises (lab1 ~ lab13/14)
|   |-- lab1/ ~ lab14/
|-- project/           # Course projects
|   |-- project1/      # Othello/Reversi AI agent
|   |-- project2/      # Adult Census Income prediction
|-- AI_Rewiew/         # Review and study materials
|   |-- AI Review .pdf / Logic and Bayesian Questions .pdf /
|-- AI_roadmap.pdf     # Study roadmap
|-- cs303.pdf          # Course syllabus
|-- README.md
```

---

## Labs Overview

| Lab Range | Topics Covered |
|-----------|----------------|
| **Lab 1** | Python fundamentals and programming practice |
| **Lab 2–4** | Search algorithms (uninformed, informed, A*) |
| **Lab 5–6** | Adversarial search and game playing |
| **Lab 7** | Constraint Satisfaction Problems |
| **Lab 8** | Logic and knowledge representation |
| **Lab 9–10** | Machine learning basics, logistic regression |
| **Lab 11–12** | SVM, neural networks, perceptron |
| **Lab 13–14** | Decision trees, ensemble methods, clustering |

**Total**: 14 lab sessions with hands-on exercises ([lab/](https://github.com/csgrace/Artificial_Intelligence/tree/main/lab)) | Core AI algorithms · optimization techniques · ML workflows |

---

## Course Topics Covered

| Module | Topics |
|--------|--------|
| **Foundations** | Intelligent agents, search strategies, game playing |
| **Logic & Knowledge** | Propositional logic, first-order logic, inference |
| **Machine Learning** | Regression, SVM, neural networks, decision trees |
| **Advanced ML** | Ensemble methods, clustering, unsupervised learning |
| **Application** | Real-world classification, game AI, optimization |

---

## Highlights

| Feature | Description |
|---------|-------------|
| **Adversarial Search** | Alpha-Beta pruning with iterative deepening for competitive Othello play |
| **Heuristic Engineering** | Multi-factor evaluation: positional weights, mobility, frontier, parity |
| **ML Pipeline** | End-to-end: data processing → 9 models → 6+ metrics evaluation |
| **Comprehensive Coverage** | From classical search to modern ML — 14 lecture modules + 14 labs |
| **Practical Focus** | Real-world dataset (Adult Census) and competitive game agent (Othello) |
| **Reproducible Research** | Fixed splits, seed control, parallel execution, saved predictions |
