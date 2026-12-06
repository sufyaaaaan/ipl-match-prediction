# Baseline vs revised Random Forest (Lab 4, Part K)

Same dataset, target, preprocessing, seed (42) and match-grouped 80/20 split for every row.

| Metric | Baseline RF (100 trees, depth 10, leaf 20) | Revised RF (300 trees, depth 8, leaf 50) | Difference (revised - baseline) |
|--------|------:|------:|------:|
| Accuracy | 0.6438 | 0.6426 | -0.0012 |
| Precision | 0.6347 | 0.6356 | +0.0009 |
| Recall | 0.6403 | 0.6310 | -0.0093 |
| F1-score | 0.6375 | 0.6333 | -0.0042 |
| ROC-AUC | 0.7021 | 0.7037 | +0.0016 |

A third configuration (200 trees, depth 16, leaf 50) was also tried: accuracy 0.6425, ROC-AUC 0.7020,
so it was rejected (see `output/experiment_log.csv`, experiment `tune-b`).

**Conclusion.** The revised configuration is a slightly more regularised forest with a marginally higher
ROC-AUC, but accuracy, recall and F1 are slightly lower. The differences (about 0.1-0.9 percentage
points) are small and are not evidence that the model is generally better. It was kept because ROC-AUC
on held-out matches is the selection metric and the forest is more regularised. XGBoost was unchanged
(accuracy 0.5984, ROC-AUC 0.6424), so Random Forest remains the selected model.
