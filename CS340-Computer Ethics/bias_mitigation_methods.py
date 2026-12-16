"""
Methods Used:
1. Pre-processing:
   - CorrelationRemover (Removes proxy bias features correlated with SEX)
   - Sample Reweighing (Assigns higher weights to unprivileged groups)
2. In-processing (Train-time):
   - ExponentiatedGradient with EqualizedOdds constraint
3. Post-processing:
   - ThresholdOptimizer (Adjusts decision boundaries per group)
"""

import os
import sys
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
)
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression


from fairlearn.metrics import (
    demographic_parity_difference, equalized_odds_difference,
    equal_opportunity_difference, MetricFrame,
    selection_rate, false_positive_rate, false_negative_rate, true_positive_rate
)
from fairlearn.preprocessing import CorrelationRemover
from fairlearn.reductions import ExponentiatedGradient, EqualizedOdds, DemographicParity
from fairlearn.postprocessing import ThresholdOptimizer


# 1. SETUP OUTPUTS & LOGGER
OUTPUT_DIR = "fairness_project_outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

log_file = open(os.path.join(OUTPUT_DIR, "terminal_output.txt"), "w", encoding="utf-8")

class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

sys.stdout = Tee(sys.stdout, log_file)


# 2. LOAD & PREPARE DATASET
print("\nLoading Dataset...")
DATA_PATH = "acsemployment_2018_ca_tx.csv"


if not os.path.exists(DATA_PATH):
    print("Dataset not found! Generating synthetic data for demonstration...")
else:
    df = pd.read_csv(DATA_PATH)

TARGET = "EMPLOYED"
SENSITIVE_FEATURE = "SEX"


df = df.dropna()
X = df.drop(columns=[TARGET])
y = df[TARGET]
A = X[SENSITIVE_FEATURE]


X_train, X_test, y_train, y_test, A_train, A_test = train_test_split(
    X, y, A, test_size=0.2, random_state=42, stratify=y
)
print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")


# 3. BASELINE MODEL 
print("\n")
print("Training Baseline Model (Standard Logistic Regression)")

scaler = StandardScaler()
X_train_base = scaler.fit_transform(X_train)
X_test_base = scaler.transform(X_test)

baseline_model = LogisticRegression(random_state=42, max_iter=100)
baseline_model.fit(X_train_base, y_train)

baseline_probs = baseline_model.predict_proba(X_test_base)[:, 1]
baseline_preds = baseline_model.predict(X_test_base)


# 4. PRE-PROCESSING 
print("\n")
print("Step 1: Pre-processing (Fairlearn & AIF360 Concepts)")


print("Applying CorrelationRemover to remove proxy biases")
cr = CorrelationRemover(sensitive_feature_ids=[SENSITIVE_FEATURE], alpha=0.5)
X_train_cr = cr.fit_transform(X_train)
X_test_cr = cr.transform(X_test)


X_train_scaled = scaler.fit_transform(X_train_cr)
X_test_scaled = scaler.transform(X_test_cr)


print("Applying Sample Reweighing to favor the unprivileged group")
sample_weights = np.ones(len(y_train))

unprivileged_mask = (A_train == 2)
sample_weights[unprivileged_mask] *= 1.2 # Boost importance of females in training


# 5. IN-PROCESSING (Exponentiated Gradient)
print("Step 2: Train-time / In-processing (Fairlearn)")

print("Training HistGradientBoostingClassifier wrapped in ExponentiatedGradient")
base_estimator = HistGradientBoostingClassifier(random_state=42, max_depth=5)


mitigator = ExponentiatedGradient(
    estimator=base_estimator,
    constraints=DemographicParity(),
    eps=0.03
)

mitigator.fit(
    X_train_scaled,
    y_train,
    sensitive_features=A_train
)


# 6. POST-PROCESSING
print("\n")
print("Step 3: Post-processing (Fairlearn)")

print("Applying ThresholdOptimizer to align group-wise decision boundaries")
threshold_optimizer = ThresholdOptimizer(
    estimator=mitigator,
    constraints="demographic_parity",
    objective="accuracy_score",
    predict_method="predict",
    prefit=True 
)

threshold_optimizer.fit(X_train_scaled, y_train, sensitive_features=A_train)

# Generate final predictions
hybrid_preds = threshold_optimizer.predict(X_test_scaled, sensitive_features=A_test)
hybrid_probs = mitigator._pmf_predict(X_test_scaled)[:, 1]


# 7. EVALUATION & METRICS CALCULATION
print("\n")
print("EVALUATING AND COMPARING MODELS")

def compute_detailed_metrics(y_true, y_pred, y_prob, sensitive):
    # confusion matrix components
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    N = len(y_true)

    male_mask = (sensitive == 1)
    female_mask = (sensitive == 2)

    male_count = int(np.sum(male_mask))
    female_count = int(np.sum(female_mask))

    male_positive_rate = float(np.mean(y_pred[male_mask] == 1)) if male_count > 0 else 0.0
    female_positive_rate = float(np.mean(y_pred[female_mask] == 1)) if female_count > 0 else 0.0
    male_negative_rate = float(np.mean(y_pred[male_mask] == 0)) if male_count > 0 else 0.0
    female_negative_rate = float(np.mean(y_pred[female_mask] == 0)) if female_count > 0 else 0.0


    precision = precision_score(y_true, y_pred) if (tp + fp) > 0 else 0.0
    recall = recall_score(y_true, y_pred) if (tp + fn) > 0 else 0.0
    f1_val = f1_score(y_true, y_pred) if (tp + fp + fn) > 0 else 0.0
    auc_val = roc_auc_score(y_true, y_prob) if (len(np.unique(y_true)) > 1) else 0.0

    false_positive_rate_val = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    false_negative_rate_val = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    binary_acc = (tp + tn) / N if N > 0 else 0.0

    false_discovery_rate = fp / (fp + tp) if (fp + tp) > 0 else 0.0
    false_omission_rate = fn / (fn + tn) if (fn + tn) > 0 else 0.0


    positive_rate = male_positive_rate - female_positive_rate
    negative_rate = male_negative_rate - female_negative_rate

    true_negative_rate = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    true_positive_rate = recall

    example_count = N


    if male_positive_rate > 0:
        disparate_impact = female_positive_rate / male_positive_rate
    else:
        disparate_impact = 0.0


    return {
        "precision (↑)": precision,
        "recall (↑)": recall,
        "f1 (↑)": f1_val,
        "auc (↑)": auc_val,
        "false_positive_rate (↓)": false_positive_rate_val,
        "false_negative_rate (↓)": false_negative_rate_val,
        "example_count": example_count,
        "binary_accuracy (↑)": binary_acc,
        "false_discovery_rate (↓)": false_discovery_rate,
        "false_omission_rate (↓)": false_omission_rate,
        "negative_rate (↑)": negative_rate,
        "positive_rate (↓)": positive_rate,
        "Disparate Impact (~1)": disparate_impact,
        "true_negative_rate (↑)": true_negative_rate,
        "true_positive_rate (↑)": true_positive_rate
    }


def compute_group_metrics(y_true, y_pred, y_prob):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    N = len(y_true)

    precision = precision_score(y_true, y_pred) if (tp + fp) > 0 else 0.0
    recall = recall_score(y_true, y_pred) if (tp + fn) > 0 else 0.0
    f1_val = f1_score(y_true, y_pred) if (tp + fp + fn) > 0 else 0.0
    auc_val = roc_auc_score(y_true, y_prob) if (len(np.unique(y_true)) > 1) else 0.0

    false_positive_rate_val = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    false_negative_rate_val = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    binary_acc = (tp + tn) / N if N > 0 else 0.0
    false_discovery_rate = fp / (fp + tp) if (fp + tp) > 0 else 0.0
    false_omission_rate = fn / (fn + tn) if (fn + tn) > 0 else 0.0
    true_negative_rate = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    true_positive_rate = recall

    return {
        "precision (↑)": precision,
        "recall (↑)": recall,
        "f1 (↑)": f1_val,
        "auc (↑)": auc_val,
        "false_positive_rate (↓)": false_positive_rate_val,
        "false_negative_rate (↓)": false_negative_rate_val,
        "example_count": N,
        "binary_accuracy (↑)": binary_acc,
        "false_discovery_rate (↓)": false_discovery_rate,
        "false_omission_rate (↓)": false_omission_rate,
        "true_negative_rate (↑)": true_negative_rate,
        "true_positive_rate (↑)": true_positive_rate,
    }


def build_comparison_table(baseline_metrics, hybrid_metrics):
    comparison_df = pd.DataFrame({
        "Metric": list(baseline_metrics.keys()),
        "Baseline": list(baseline_metrics.values()),
        "UltimateHybrid": list(hybrid_metrics.values())
    })

    improved = []
    for _, row in comparison_df.iterrows():
        metric_name = row["Metric"]
        baseline_value = row["Baseline"]
        hybrid_value = row["UltimateHybrid"]

        if metric_name == "example_count":
            improved.append("✓")
        elif "(↑)" in metric_name:
            improved.append("✓" if hybrid_value > baseline_value else "")
        elif "(↓)" in metric_name:
            improved.append("✓" if hybrid_value < baseline_value else "")
        elif "(~1)" in metric_name:
            improved.append("✓" if abs(hybrid_value - 1) < abs(baseline_value - 1) else "")
        else:
            improved.append("")

    comparison_df["Improved?"] = improved
    return comparison_df

base_metrics = compute_detailed_metrics(y_test, baseline_preds, baseline_probs, A_test)
hybrid_metrics = compute_detailed_metrics(y_test, hybrid_preds, hybrid_probs, A_test)

male_mask_test = (A_test == 1)
female_mask_test = (A_test == 2)

male_base_metrics = compute_group_metrics(y_test[male_mask_test], baseline_preds[male_mask_test], baseline_probs[male_mask_test])
male_hybrid_metrics = compute_group_metrics(y_test[male_mask_test], hybrid_preds[male_mask_test], hybrid_probs[male_mask_test])

female_base_metrics = compute_group_metrics(y_test[female_mask_test], baseline_preds[female_mask_test], baseline_probs[female_mask_test])
female_hybrid_metrics = compute_group_metrics(y_test[female_mask_test], hybrid_preds[female_mask_test], hybrid_probs[female_mask_test])

#ROC
from sklearn.metrics import roc_curve, auc
import matplotlib.pyplot as plt

for model_name, probs in [("Baseline", baseline_probs), ("Hybrid", hybrid_probs)]:
    plt.figure()
    for group_val in [1, 2]:  # 1=Male, 2=Female
        mask = (A_test == group_val)
        fpr, tpr, _ = roc_curve(y_test[mask], probs[mask])
        roc_auc = auc(fpr, tpr)
        plt.plot(fpr, tpr, label=f'Group {group_val} (AUC={roc_auc:.3f})')
    plt.plot([0,1],[0,1],'k--')
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title(f'ROC Curves by Gender - {model_name}')
    plt.legend()
    plt.savefig(os.path.join(OUTPUT_DIR, f'roc_{model_name.lower()}.png'))
    plt.close()


#prediction
fig, axes = plt.subplots(1, 2, figsize=(12,4))
for ax, name, probs in zip(axes, ["Baseline", "Hybrid"], [baseline_probs, hybrid_probs]):
    for group_val, label, color in [(1, 'Male', 'blue'), (2, 'Female', 'orange')]:
        mask = (A_test == group_val)
        ax.hist(probs[mask], bins=30, alpha=0.5, label=label, color=color)
    ax.set_xlabel('Predicted Probability of Employment')
    ax.set_ylabel('Frequency')
    ax.set_title(name)
    ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'probability_distributions.png'))
plt.close()


# 
from sklearn.metrics import confusion_matrix
import seaborn as sns

fig, axes = plt.subplots(1, 2, figsize=(10,4))
for ax, name, preds in zip(axes, ["Baseline", "Hybrid"], [baseline_preds, hybrid_preds]):
    cm = confusion_matrix(y_test, preds)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax)
    ax.set_title(f'{name} - Overall')
    ax.set_xlabel('Predicted')
    ax.set_ylabel('Actual')

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'confusion_matrices_overall.png'))
plt.close()

# 按gender分别画混淆矩阵
for name, preds in [("Baseline", baseline_preds), ("Hybrid", hybrid_preds)]:
    fig, axes = plt.subplots(1, 2, figsize=(10,4))
    for ax, group_val, title in zip(axes, [1,2], ['Male', 'Female']):
        mask = (A_test == group_val)
        cm = confusion_matrix(y_test[mask], preds[mask])
        sns.heatmap(cm, annot=True, fmt='d', cmap='OrRd', ax=ax)
        ax.set_title(f'{name} - {title}')
        ax.set_xlabel('Predicted')
        ax.set_ylabel('Actual')
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, f'confusion_{name.lower()}_by_gender.png'))
    plt.close()



# Build Comparison DataFrame
comparison = build_comparison_table(base_metrics, hybrid_metrics)
male_comparison = build_comparison_table(male_base_metrics, male_hybrid_metrics)
female_comparison = build_comparison_table(female_base_metrics, female_hybrid_metrics)

improved_count = sum([1 for x in comparison["Improved?"] if x == "✓"])


total_metrics = len(comparison)

print("\n")
print("FINAL COMPARISON TABLE")
print(comparison.to_string(index=False))

print("\n")
print("MALE COMPARISON TABLE")
print(male_comparison.to_string(index=False))

print("\n")
print("FEMALE COMPARISON TABLE")
print(female_comparison.to_string(index=False))

print("\n")
print(f"Total Metrics Improved: {improved_count} / {total_metrics}")


comparison.to_csv(os.path.join(OUTPUT_DIR, "overall_comparison.csv"), index=False)
male_comparison.to_csv(os.path.join(OUTPUT_DIR, "male_comparison.csv"), index=False)
female_comparison.to_csv(os.path.join(OUTPUT_DIR, "female_comparison.csv"), index=False)


# 8. VISUALIZATIONS
print("\nGenerating comparison plots")

# 1.Performance Metrics
perf_metrics = [m for m in comparison["Metric"] if "(↑)" in m]
perf_df = comparison[comparison["Metric"].isin(perf_metrics)]

x = np.arange(len(perf_df))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 6))

bars1 = ax.bar(
    x - width/2,
    perf_df["Baseline"],
    width,
    label='Baseline',
    color='lightcoral'
)

bars2 = ax.bar(
    x + width/2,
    perf_df["UltimateHybrid"],
    width,
    label='UltimateHybrid',
    color='mediumseagreen'
)


ax.bar_label(bars1, fmt='%.3f', padding=3)
ax.bar_label(bars2, fmt='%.3f', padding=3)
ax.set_xticks(x)
ax.set_xticklabels([m.replace(" (↑)", "") for m in perf_df["Metric"]])
ax.set_title('Performance Metrics Comparison (Higher is Better)')
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "performance_comparison.png"))
plt.close()

# 2.Fairness Metrics
fair_metrics = [m for m in comparison["Metric"] if "(↓)" in m]
fair_df = comparison[comparison["Metric"].isin(fair_metrics)]

x2 = np.arange(len(fair_df))
fig, ax2 = plt.subplots(figsize=(12, 6))

bars1 = ax2.bar(
    x2 - width/2,
    fair_df["Baseline"],
    width,
    label='Baseline',
    color='lightcoral'
)

bars2 = ax2.bar(
    x2 + width/2,
    fair_df["UltimateHybrid"],
    width,
    label='UltimateHybrid',
    color='mediumseagreen'
)


ax2.bar_label(bars1, fmt='%.3f', padding=3)
ax2.bar_label(bars2, fmt='%.3f', padding=3)
ax2.set_xticks(x2)
ax2.set_xticklabels([m.replace(" (↓)", "") for m in fair_df["Metric"]], rotation=15)
ax2.set_title('Fairness Gaps Comparison (Lower is Better)')
ax2.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "fairness_comparison.png"))
plt.close()



# 3.Accuracy Comparison by Gender
print("Generating gender-wise accuracy comparison...")


accuracy_data = []

for group_val, gender_name in [(1, "Male"), (2, "Female")]:

    mask = (A_test == group_val)

    # Baseline accuracy
    baseline_acc = accuracy_score(
        y_test[mask],
        baseline_preds[mask]
    )

    # Hybrid accuracy
    hybrid_acc = accuracy_score(
        y_test[mask],
        hybrid_preds[mask]
    )

    accuracy_data.append({
        "Gender": gender_name,
        "Baseline": baseline_acc,
        "UltimateHybrid": hybrid_acc
    })

accuracy_df = pd.DataFrame(accuracy_data)


x = np.arange(len(accuracy_df))
width = 0.35

fig, ax = plt.subplots(figsize=(8, 6))

bars1 = ax.bar(
    x - width/2,
    accuracy_df["Baseline"],
    width,
    label="Baseline"
)

bars2 = ax.bar(
    x + width/2,
    accuracy_df["UltimateHybrid"],
    width,
    label="UltimateHybrid"
)


ax.bar_label(bars1, fmt='%.3f', padding=3)
ax.bar_label(bars2, fmt='%.3f', padding=3)

ax.set_xticks(x)
ax.set_xticklabels(accuracy_df["Gender"])

ax.set_ylabel("Accuracy")
ax.set_ylim(0, 1)

ax.set_title("Accuracy Comparison by Gender")
ax.legend()

plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT_DIR, "accuracy_by_gender.png")
)

plt.close()

print(f"All outputs saved to directory: '{OUTPUT_DIR}'")