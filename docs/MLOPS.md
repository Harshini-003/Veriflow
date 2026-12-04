# Model lifecycle

MLflow records training runs, metrics and registry artifacts. The serving process uses trusted local packaged models. Manual retraining produces a challenger release. An administrator reviews evaluation evidence before promotion and can restore the previous active release. Keep model bundles and MLflow storage persistent, access-controlled, and backed up together. Multi-replica coordination and remote registry recovery require deployment validation.
