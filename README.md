# Vibration Trend Classification and Onset Estimation

Classifies a noisy vibration sensor log into `sustained_rise`, `step_stable`, `spike_recovery`, `no_change` or `insufficient_data`, and estimates the onset of the change.

[![make.fun bounty](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)
[![rank](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/sarivenia84-netizen/vibration-trend-classifier/rank.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)
[![reward](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/sarivenia84-netizen/vibration-trend-classifier/reward.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)

Entry for the [make.fun bounty](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08): it reads every `*.in` file in `MAKEFUN_INPUT_DIR` and writes `<stem>.out` with `{"label": ..., "onset_time": ...}`. Standard library only: floor/active separation by the largest multiplicative gap, log-domain outlier cleanup, robust level estimation, tail-regression rules and a bisection onset confirm.
