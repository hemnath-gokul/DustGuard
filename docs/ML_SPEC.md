# Ml Spec

Status: rule scoring implemented. Isolation Forest is an offline diagnostic only. The synthetic generator and temporally disjoint address groups are in ml/evaluate.py. No labeled real-world dataset has been supplied. Deployment of learned scores is deferred.

Start with deterministic baseline, then Isolation Forest; supervised models only with credible labels. Track provenance, dataset versions, features and missing values. Use temporal and address-group-aware splits; fit preprocessing on training only. Features: output value, estimated spending cost, fan-out, repeated small outputs, activity frequency, graph indicators and verified threat matches. Clustering is probabilistic, not identity proof. Report precision/recall/F1/PR-AUC, false positives and latency on held-out data when labels permit. Separate anomaly score from probability. Version models and thresholds; synthetic evaluation is not real-world accuracy. Document limitations and fallback.
