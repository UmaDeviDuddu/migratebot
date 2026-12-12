Synthetic data: 200 rows -> data\churn.csv | churn rate 26% | train 150, test 50
Logistic regression trained in 310 ms on 150 rows. No data left this machine.
  LLM, full rows (names + emails sent): 10/50
  LLM, full rows (names + emails sent): 20/50
  LLM, full rows (names + emails sent): 30/50
  LLM, full rows (names + emails sent): 40/50
  LLM, full rows (names + emails sent): 50/50
  LLM, minimized (no PII sent): 10/50
  LLM, minimized (no PII sent): 20/50
  LLM, minimized (no PII sent): 30/50
  LLM, minimized (no PII sent): 40/50
  LLM, minimized (no PII sent): 50/50

Approach                                   Acc  Prec   Rec  ms/pred   $ (50)  $ per 1M PII sent  Echo
Baseline: always predict 0                 74%    0%    0%      0.0   0.0000         0        0     -
Logistic regression (local)                80%   67%   46%      0.0   0.0000         0        0     -
LLM, full rows (names + emails sent)       64%   38%   62%   2141.1   0.0203       407     2100   36%
LLM, minimized (no PII sent)               64%   35%   46%   1909.7   0.0153       306        0    0%

PII sent = name/email values that left the laptop (the 20 example customers are re-sent on every call).
Echo = share of LLM replies that repeated the customer's name or email back.
