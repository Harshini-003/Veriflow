# Machine learning pipeline

Veriflow includes Logistic Regression, Random Forest, XGBoost and Isolation Forest. Synthetic generation is versioned in source and seeded. The application can train on supported schema inputs supplied by an operator. No licensed external financial dataset is bundled.

Preprocessing applies numeric imputation/scaling and categorical encoding. Supervised candidate CV fits preprocessing and SMOTE within each training fold. A held-out test partition is kept for evaluation; model ranking uses validation evidence. Random synthetic splits have limited external validity. Commercial or temporal testing requires independently licensed data and grouped or time-based partitions.
