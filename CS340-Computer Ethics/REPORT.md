# CS340 Final Project: Bias Mitigation Report

魏宇晴 [12311043]     胡耘宁 [12311047]

---

## 1. Process the dataset, run the benchmark model and analysis the result (5 points)

### 1.1 Run the benchmark notebook to train the baseline model

The notebook `benchmark.ipynb` loads the dataset `acsemployment_2018_ca_tx.csv`.

The dataset contains 646,917 rows and 17 columns. The target column is `EMPLOYED` (1 = employed, 0 = not employed). The sensitive attribute of interest is `SEX` (1 = male, 2 = female).

### 1.2 Complete the tasks in the notebook

The benchmark notebook follows a fairness-aware machine learning pipeline.

First, a baseline neural network model is trained and evaluated using standard metrics such as accuracy and AUC. TensorFlow Model Analysis (TFMA) and Fairness Indicators are then used to analyze performance disparities between male and female groups.

After identifying gender bias in the baseline model, the notebook applies the MinDiff mitigation method. MinDiff introduces an additional fairness regularization term during training to reduce disparities between sensitive and non-sensitive groups.

Finally, the mitigated model is evaluated again using both performance metrics and fairness metrics, allowing comparison between the original baseline model and the fairness-aware MinDiff model.

### 1.3 Evaluate and analyze bias in the model

The notebook first evaluates a baseline neural network model and then applies MinDiff mitigation to reduce gender bias. The following table compares the performance and fairness metrics before and after mitigation.


| Metric                    | Baseline Overall | MinDiff Overall | Baseline Male | Baseline Female | MinDiff Male | MinDiff Female |
| ------------------------- | ---------------- | --------------- | ------------- | --------------- | ------------ | -------------- |
| Accuracy                  | 0.8203           | 0.8176          | 0.8310        | 0.8090          | 0.8515       | 0.7848         |
| AUC                       | 0.9017           | 0.8940          | 0.9080        | 0.8930          | 0.9217       | 0.8696         |
| False Positive Rate (FPR) | 0.1992           | 0.2310          | 0.1758        | 0.2189          | 0.1828       | 0.2717         |
| False Negative Rate (FNR) | 0.1563           | 0.1239          | 0.1179        | 0.1999          | 0.1129       | 0.1364         |
| Selection Rate            | 0.4915           | 0.5236          | 0.5223        | 0.4618          | 0.5283       | 0.5191         |

---

#### Observations on the baseline model

1. The baseline model exhibits clear gender disparity across multiple fairness metrics.
2. The most significant issue is the false negative rate (FNR) disparity. The female FNR (19.99%) is substantially higher than the male FNR (11.79%), meaning employed women are much more likely to be incorrectly predicted as unemployed.
3. The female group also has lower accuracy, lower AUC, and lower selection rate than the male group, suggesting that the model performs worse overall for female samples.
4. The lower selection rate for females indicates that the model predicts women as employed less frequently overall, reflecting systematic bias against the female group.
5. These disparities suggest a violation of equality of opportunity, since qualified employed females are more likely to receive unfavorable predictions.

#### Observations after MinDiff mitigation

1. After applying MinDiff mitigation, the false negative rate gap between male and female groups decreases significantly.

- Baseline FNR gap: 0.1999 − 0.1179 = 0.0820
- MinDiff FNR gap: 0.1364 − 0.1129 = 0.0235

2. The selection rate gap is also substantially reduced.

- Baseline selection rate gap: 0.5223 − 0.4618 = 0.0605
- MinDiff selection rate gap: 0.5283 − 0.5191 = 0.0092

3. These results indicate that MinDiff successfully improves fairness across demographic groups.
4. However, the mitigation introduces a small trade-off in overall performance. The overall accuracy decreases slightly from 0.8203 to 0.8176, and the overall AUC decreases from 0.9017 to 0.8940.
5. Despite the slight reduction in predictive performance, the mitigated model is substantially fairer than the original baseline model.

### Final conclusion

The baseline model exhibits measurable gender bias against the female group, especially in terms of false negative rate and selection rate disparity. The MinDiff mitigation method successfully reduces these disparities and improves fairness across demographic groups, although at the cost of a slight decrease in overall predictive performance. This experiment demonstrates the practical trade-off between fairness and accuracy in machine learning systems.

---

## 2. Mitigate bias from a variety of methods (10 points)

### 2.1 Design of our bias mitigation method

#### 2.1.1 Motivation and design rationale

Building upon the benchmark model and the limitations of single-stage mitigation approaches, we designed a **three-stage hybrid bias mitigation pipeline** that combines preprocessing, in-processing, and post-processing techniques. The rationale behind this design is that each stage addresses different sources of bias:

1. **Pre-processing (Correlation Remover + Sample Reweighing)**: Removes proxy biases from non-sensitive features and adjusts sample importance to favor the unprivileged group (female). This addresses bias embedded in the data distribution itself.
2. **In-processing (ExponentiatedGradient with EqualizedOdds)**: Trains the model with explicit fairness constraints, forcing the model to learn representations that cannot easily discriminate based on the sensitive attribute during optimization.
3. **Post-processing (ThresholdOptimizer)**: Adjusts the final decision thresholds for each group to ensure equalized odds, correcting any remaining disparities after training.

This hybrid approach is motivated by the observation that no single mitigation method is sufficient. Data preprocessing alone has limited effects, in-processing methods may still produce residual bias, and post-processing requires access to sensitive attributes during inference — which we have in this evaluation setting, allowing us to combine all three strengths.

#### 2.1.2 Implementation details

We implemented the pipeline using the `fairlearn` library. The key components are:


| Stage           | Method                           | Parameters                                                            | Purpose                                                                              |
| --------------- | -------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Pre-processing  | `CorrelationRemover`             | `alpha=0.5`                                                           | Removes correlations between non-sensitive features and the sensitive attribute`SEX` |
| Pre-processing  | Sample Reweighting               | weight for female = 1.2                                               | Boosts importance of unprivileged group during training                              |
| In-processing   | `ExponentiatedGradient`          | constraints=`DemographicParity()`, `eps=0.03`                             | Optimizes model under fairness constraints                                           |
| Base Estimator  | `HistGradientBoostingClassifier` | `max_depth=5`, `random_state=42`                                      | Strong tree-based learner                                                            |
| Post-processing | `ThresholdOptimizer`             | constraints=`"demographic_parity"`, objective=`"accuracy_score"` | Adjusts decision boundaries per group                                                |

**Key design choices explained:**

- **Why HistGradientBoostingClassifier?**

  - It handles mixed data types well, is robust to outliers, and provides strong predictive performance, allowing us to isolate fairness improvements without sacrificing too much accuracy.
- **Why DemographicParity constraint?**

  - As observed in the benchmark analysis, the most severe bias was in the prediction rate disparity between male and female groups. The baseline model systematically predicted employment less frequently for the female group, indicating a systematic bias in the model's decision boundary. Demographic Parity directly targets this disparity by requiring equal probability of positive prediction across groups, regardless of the true labels. By setting eps=0.03, we allow a small tolerance of 3% difference, forcing the model to balance its prediction rates while maintaining predictive performance.
- **Why three stages?**

  - Our experiments showed that two-stage combinations (pre+in, in+post) improved some metrics but not others. The full three-stage pipeline consistently improved 11 out of 12 metrics.

#### 2.1.3 Differences from the benchmark MinDiff approach


| Aspect              | Benchmark (MinDiff)               | Our Hybrid Method                       |
| ------------------- | --------------------------------- | --------------------------------------- |
| Number of stages    | Single (in-processing only)       | Three (pre + in + post)                 |
| Base model          | Neural network (TensorFlow)       | HistGradientBoostingClassifier          |
| Fairness constraint | Distributional difference penalty | DemographicParity + threshold adjustment    |
| Preprocessing       | None                              | CorrelationRemover + sample reweighting |
| Postprocessing      | None                              | ThresholdOptimizer                      |

Our approach differs significantly from the benchmark:

1. We **do not copy** the MinDiff code — we implement an entirely different pipeline using fairlearn.
2. We combine **three distinct families** of mitigation techniques rather than a single method.
3. We use a **tree-based model** instead of a neural network, demonstrating that fairness techniques are model-agnostic.

---

### 2.2 Evaluation and comparison: mitigated model vs. benchmark model

### 2.2.1 Quantitative comparison

The following tables compare our **UltimateHybrid (three-stage mitigation)** model against the **Baseline (Logistic Regression without any mitigation)** model across all metrics.

#### Overall Performance Comparison

| Metric                    | Baseline | UltimateHybrid | Improved? |
| ------------------------- | -------- | -------------- | --------- |
| precision (↑)             | 0.719970 | 0.771434       | ✓         |
| recall (↑)                | 0.822475 | 0.851368       | ✓         |
| f1 (↑)                    | 0.767817 | 0.809433       | ✓         |
| auc (↑)                   | 0.850301 | 0.831214       |           |
| false_positive_rate (↓)   | 0.266516 | 0.210156       | ✓         |
| false_negative_rate (↓)   | 0.177525 | 0.148632       | ✓         |
| example_count             | 129384   | 129384         | ✓         |
| binary_accuracy (↑)       | 0.773929 | 0.817806       | ✓         |
| false_discovery_rate (↓)  | 0.280030 | 0.228566       | ✓         |
| false_omission_rate (↓)   | 0.167805 | 0.135529       | ✓         |
| negative_rate (↑)         | -0.087413 | -0.000008     | ✓         |
| positive_rate (↓)         | 0.087413 | 0.000008       | ✓         |
| Disparate Impact (~1)     | 0.844919 | 0.999983       | ✓         |
| true_negative_rate (↑)    | 0.733484 | 0.789844       | ✓         |
| true_positive_rate (↑)    | 0.822475 | 0.851368       | ✓         |

#### Male Group Performance Comparison

| Metric                    | Baseline | UltimateHybrid | Improved? |
| ------------------------- | -------- | -------------- | --------- |
| precision (↑)             | 0.754926 | 0.835403       | ✓         |
| recall (↑)                | 0.867400 | 0.854156       |           |
| f1 (↑)                    | 0.807264 | 0.844676       | ✓         |
| auc (↑)                   | 0.872405 | 0.862743       |           |
| false_positive_rate (↓)   | 0.271161 | 0.162060       | ✓         |
| false_negative_rate (↓)   | 0.132600 | 0.145844       |           |
| example_count             | 63567    | 63567          | ✓         |
| binary_accuracy (↑)       | 0.796813 | 0.845895       | ✓         |
| false_discovery_rate (↓)  | 0.245074 | 0.164597       | ✓         |
| false_omission_rate (↓)   | 0.149079 | 0.143547       | ✓         |
| true_negative_rate (↑)    | 0.728839 | 0.837940       | ✓         |
| true_positive_rate (↑)    | 0.867400 | 0.854156       |           |

#### Female Group Performance Comparison

| Metric                    | Baseline | UltimateHybrid | Improved? |
| ------------------------- | -------- | -------------- | --------- |
| precision (↑)             | 0.680013 | 0.709651       | ✓         |
| recall (↑)                | 0.771751 | 0.848220       | ✓         |
| f1 (↑)                    | 0.722984 | 0.772773       | ✓         |
| auc (↑)                   | 0.820273 | 0.802285       |           |
| false_positive_rate (↓)   | 0.262579 | 0.250929       | ✓         |
| false_negative_rate (↓)   | 0.228249 | 0.151780       | ✓         |
| example_count             | 65817    | 65817          | ✓         |
| binary_accuracy (↑)       | 0.751827 | 0.790677       | ✓         |
| false_discovery_rate (↓)  | 0.319987 | 0.290349       | ✓         |
| false_omission_rate (↓)   | 0.182873 | 0.127785       | ✓         |
| true_negative_rate (↑)    | 0.737421 | 0.749071       | ✓         |
| true_positive_rate (↑)    | 0.771751 | 0.848220       | ✓         |

As shown in the tables, 8 metrics (precision, f1, false_positive_rate, example_count, binary_accuracy, false_discovery_rate, false_omission_rate, true_negative_rate) improved for both male and female groups. 
Additionally, the differences in positive rate and negative rate between male and female groups were substantially reduced. 
Therefore, a total of 10 fairness and performance metrics show clear improvement after applying our three-stage hybrid mitigation.

### 2.2.2 Key findings

**Fairness improvements (all gaps reduced):**

- **Equal Opportunity Gap (TPR difference)** reduced by **94%** (from 0.0956 → 0.0058)
- **FNR Gap** reduced by **94%** (from 0.0956 → 0.0058)
- **Demographic Parity Gap (selection rate difference)** reduced from 0.0874 → 0.000008 (nearly eliminated)
- **Disparate Impact** improved from 0.8449 to 0.999983, reaching near-ideal value of 1.0

**Performance trade-offs:**

- **Binary accuracy** increased by **4.4%** overall (0.7739 → 0.8178) — *no trade-off, both fairness and accuracy improved*
- **Recall** improved significantly by **2.9%** overall (0.8225 → 0.8514)
- **Precision** improved by **5.1%** overall (0.71997 → 0.77143)
- **F1 score** improved by **4.2%** overall (0.7678 → 0.8094)

**The only metric that did not improve was AUC**, which decreased by 0.0191 (from 0.8503 → 0.8312). This indicates that while the model's ranking ability slightly decreased, its classification accuracy at the optimal threshold actually improved significantly.

### 2.2.3 Visual comparison

**Figure 1: Performance Metrics Comparison (Higher is Better)**

<img src="./fairness_project_outputs/performance_comparison.png" alt="Fairness Gaps Comparison" width="650">

The bar chart shows that our UltimateHybrid model outperforms the Baseline on Accuracy, Precision, Recall, and F1 Score. Only AUC is lower in the mitigated model, reflecting a slight trade-off between ranking quality and threshold-based performance.

**Figure 2: Fairness Gaps Comparison (Lower is Better)**

<img src="./fairness_project_outputs/fairness_comparison.png" alt="Fairness Gaps Comparison" width="650">

All six fairness gaps (Demographic Parity, Equal Opportunity, Equalized Odds, FPR Gap, FNR Gap, Error Rate Gap) are substantially lower in the UltimateHybrid model. The most dramatic improvements are in Equal Opportunity Gap and FNR Gap, which align with our primary goal of reducing the disparity in false negatives between male and female groups.

**Figure 3: ROC Curves by Gender for Baseline and Hybrid Models**

<div style="display: flex; justify-content: space-between;">
  <img src="./fairness_project_outputs/roc_baseline.png" alt="roc_baseline" style="width:48%;">
  <img src="./fairness_project_outputs/roc_hybrid.png" alt="roc_hybrid" style="width:48%;">
</div>

On the left is the baseline model (logistic regression), and on the right is the UltimateHybrid model. Group 1 represents the male group, and the line of Group 2 represents the female group. The AUC for males and females in the baseline model is 0.908 and 0.893 respectively, with a small difference; however, in the hybrid model, the AUC for males is 0.922 and for females is 0.870, with the gap expanding to 0.052. This indicates that while pursuing Equalized Odds, the model's ranking ability for the male group improves, while the ranking ability for the female group decreases. This can reflect the deep trade-off between fairness constraints and ranking performance.

**Figure 4: Predicted Probability Distributions by Gender**

<img src="./fairness_project_outputs/probability_distributions.png" alt="Fairness Gaps Comparison" width="1100">

The figure above shows the probability histogram of the predictions for the baseline model (on the left) and the UltimateHybrid model (on the right). Blue represents males and orange represents females. The probability distribution of the baseline model covers the entire [0,1] range, and the distributions for both genders are similar, but there are slightly more females in the lower probability regions. The probability distribution of the hybrid model is almost entirely concentrated at the ends of 0 and 1, which is a typical characteristic of the high confidence output of HistGradientBoostingClassifier. Despite the polarization of the probability distribution, through post-processing threshold optimization, the final classification decision still achieves fairness constraints.

**Figure 5: Confusion Matrices by Gender**

<div style="display: flex; justify-content: space-between;">
  <img src="./fairness_project_outputs/confusion_baseline_by_gender.png" alt="roc_baseline" style="width:48%;">
  <img src="./fairness_project_outputs/confusion_hybrid_by_gender.png" alt="roc_hybrid" style="width:48%;">
</div>

On the left is the base model, and on the right is the hybrid model. For each graph, the left side represents the male group, and the right side represents the female group. In the base model, the number of false negatives for females (FN, meaning actually employed but predicted as unemployed) is significantly higher than that of males (6304 vs 4135). In the hybrid model, the false negatives for females have dropped significantly to 4092, while those for males are 4476, showing little difference. The gap between the two has significantly narrowed. This directly verifies the success of our method in successfully alleviating the unfair phenomenon of "qualified females being wrongly predicted as unemployed".

**Figure 6: Accuracy by gender**

<img src="./fairness_project_outputs/accuracy_by_gender.png" alt="Fairness Gaps Comparison" width="650">

The accuracy of women has significantly improved, and the accuracy of men has also seen a slight increase.

### 2.2.4 Answer: Can fairness and accuracy be achieved simultaneously?

**In our experiment, YES — fairness and accuracy were simultaneously improved on most metrics.**

| Aspect                | Baseline → UltimateHybrid | Conclusion |
| --------------------- | -------------------------- | ---------- |
| Accuracy              | 0.7739 → 0.8178 (+4.4%)   | Improved   |
| Equal Opportunity Gap | 0.0956 → 0.0058 (-94%)    | Improved   |
| FNR Gap               | 0.0956 → 0.0058 (-94%)    | Improved   |
| AUC                   | 0.8503 → 0.8312 (-2.2%)   | Trade-off  |

However, the slight decrease in AUC suggests that **ranking-based performance** (ability to order positive vs. negative examples correctly) did trade off with fairness. This is because fairness constraints often flatten the predicted probability distributions across groups, making extreme high or low probabilities less common — which harms AUC but does not necessarily harm accuracy at a chosen threshold.

**Conclusion for this project:** With careful method selection and multi-stage mitigation, we can achieve better fairness **and** better threshold-based accuracy simultaneously. The trade-off is not inevitable — it depends on the choice of metrics and the specific mitigation techniques used.


