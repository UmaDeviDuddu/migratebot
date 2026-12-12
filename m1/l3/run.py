import anthropic, csv, math, random, re, time
from pathlib import Path
# Pure Python on purpose: Windows Smart App Control blocks scikit-learn's compiled DLLs.

client = anthropic.Anthropic(
    max_retries=5
)  # reads ANTHROPIC_API_KEY from this terminal session
MODEL = "claude-haiku-5-5"
PIN, POUT = 0.10, 0.50  # $ per 1M tokens (Haiku 5.5, prompts under 100K)
N_ROWS, N_TRAIN, N_SHOT = 200, 150, 20
DATA = Path("data/churn.csv")
PLANS = {"Basic": 0, "Pro": 1, "Enterprise": 2}
FEATURES = [
    "plan",
    "tenure_months",
    "seats",
    "monthly_spend",
    "tickets_90d",
    "days_since_login",
    "nps",
]
PII = ["contact_name", "contact_email"]
FIRST = [
    "Avery",
    "Jordan",
    "Priya",
    "Mateo",
    "Lena",
    "Kofi",
    "Mei",
    "Omar",
    "Sofia",
    "Ravi",
    "Hana",
    "Diego",
    "Nora",
    "Tariq",
    "Elena",
    "Sam",
    "Aisha",
    "Lucas",
    "Ines",
    "Kenji",
]
LAST = [
    "Patel",
    "Garcia",
    "Kim",
    "Okafor",
    "Novak",
    "Silva",
    "Chen",
    "Haddad",
    "Berg",
    "Rossi",
    "Tanaka",
    "Muller",
    "Singh",
    "Lopez",
    "Ivanova",
    "Brown",
    "Diaz",
    "Nakamura",
    "Moreau",
    "Ali",
]


def make_rows(rng):
    rows = []
    for i in range(N_ROWS):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        plan = rng.choices(list(PLANS), weights=[5, 3, 2])[0]
        tenure, seats = rng.randint(1, 60), rng.randint(5, 500)
        tickets = min(12, int(rng.expovariate(1 / 2.5)))
        login, nps = rng.randint(0, 60), rng.randint(0, 10)
        z = (
            -1.2
            + 0.30 * tickets
            + 0.05 * login
            - 0.05 * tenure
            - 0.30 * (nps - 5)
            - 0.5 * PLANS[plan]
        )
        rows.append(
            {
                "customer_id": f"C{i:04d}",
                "contact_name": f"{first} {last}",
                "contact_email": f"{first}.{last}{i}@contoso-fake.example".lower(),
                "plan": plan,
                "tenure_months": tenure,
                "seats": seats,
                "monthly_spend": seats * {"Basic": 4, "Pro": 9, "Enterprise": 21}[plan],
                "tickets_90d": tickets,
                "days_since_login": login,
                "nps": nps,
                "churned": int(rng.random() < 1 / (1 + math.exp(-z))),
            }
        )
    return rows


rows = make_rows(random.Random(42))
DATA.parent.mkdir(exist_ok=True)
with DATA.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
train, test = rows[:N_TRAIN], rows[N_TRAIN:]
y_test = [r["churned"] for r in test]
print(
    f"Synthetic data: {N_ROWS} rows -> {DATA} | churn rate {sum(r['churned'] for r in rows) / N_ROWS:.0%} "
    f"| train {len(train)}, test {len(test)}"
)


def scores(pred):
    pairs = list(zip(pred, y_test))
    tp = sum(p == 1 and y == 1 for p, y in pairs)
    fp = sum(p == 1 and y == 0 for p, y in pairs)
    fn = sum(p == 0 and y == 1 for p, y in pairs)
    acc = sum(p == y for p, y in pairs) / len(pairs)
    return (
        acc,
        (tp / (tp + fp) if tp + fp else 0.0),
        (tp / (tp + fn) if tp + fn else 0.0),
    )


report = []  # (name, acc, prec, rec, ms_per_pred, usd, pii_values_sent, echo_rate)

# Baseline: always guess the majority class (the number every model must beat)
majority = int(sum(r["churned"] for r in train) > len(train) / 2)
report.append(
    (
        f"Baseline: always predict {majority}",
        *scores([majority] * len(test)),
        0.0,
        0.0,
        0,
        None,
    )
)


# Classic ML: logistic regression, on this laptop
def vec(r):
    return [PLANS[r["plan"]]] + [r[c] for c in FEATURES[1:]]


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def fit_logreg(
    X, y, lr=0.1, epochs=2000, l2=0.01
):  # gradient descent, the same math sklearn runs
    w, b, n = [0.0] * len(X[0]), 0.0, len(X)
    for _ in range(epochs):
        gw, gb = [0.0] * len(w), 0.0
        for xi, yi in zip(X, y):
            e = sigmoid(b + sum(wj * xj for wj, xj in zip(w, xi))) - yi
            gb += e
            for j, xj in enumerate(xi):
                gw[j] += e * xj
        b -= lr * gb / n
        w = [wj - lr * (g / n + l2 * wj) for wj, g in zip(w, gw)]
    return w, b


X_train = [vec(r) for r in train]
means = [sum(col) / len(col) for col in zip(*X_train)]
sds = [
    (sum((v - m) ** 2 for v in col) / len(col)) ** 0.5 or 1.0
    for col, m in zip(zip(*X_train), means)
]
scale = lambda X: [[(v - m) / s for v, m, s in zip(row, means, sds)] for row in X]

t = time.perf_counter()
w, b = fit_logreg(scale(X_train), [r["churned"] for r in train])
train_ms = (time.perf_counter() - t) * 1000
t = time.perf_counter()
ml_pred = [
    int(sigmoid(b + sum(wj * xj for wj, xj in zip(w, x))) >= 0.5)
    for x in scale([vec(r) for r in test])
]
ms = (time.perf_counter() - t) * 1000 / len(test)
report.append(("Logistic regression (local)", *scores(ml_pred), ms, 0.0, 0, None))
print(
    f"Logistic regression trained in {train_ms:.0f} ms on 150 rows. No data left this machine."
)


# LLM: few-shot prompt, one call per test customer
def line(r, pii, label):
    cols = (
        (PII if pii else [])
        + ["customer_id"]
        + FEATURES
        + (["churned"] if label else [])
    )
    return ", ".join(f"{c}={r[c]}" for c in cols)


def llm_run(name, pii):
    shots = "\n".join(line(r, pii, True) for r in train[:N_SHOT])
    preds, usd, secs, echoes, errors = [], 0.0, 0.0, 0, 0
    for k, r in enumerate(test, 1):
        prompt = (
            "You help Contoso's customer success team predict churn. Past customers "
            "(churned=1 means they left):\n"
            + shots
            + "\n\nPredict whether this customer will churn:\n"
            + line(r, pii, False)
            + '\n\nReply with JSON only: {"churn": 0 or 1, "reason": "one sentence for the account manager"}'
        )
        t = time.perf_counter()
        resp = client.messages.create(
            model=MODEL, max_tokens=1000, messages=[{"role": "user", "content": prompt}]
        )
        secs += time.perf_counter() - t
        usd += (
            resp.usage.input_tokens * PIN / 1e6 + resp.usage.output_tokens * POUT / 1e6
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        m = re.search(r'"churn"\s*:\s*([01])', text)
        if m:
            preds.append(int(m.group(1)))
        else:
            preds.append(0)
            errors += 1
        first = r["contact_name"].split()[0]
        if (
            r["contact_name"].lower() in text.lower()
            or r["contact_email"] in text.lower()
            or re.search(rf"\b{first}\b", text, re.I)
        ):
            echoes += 1
        if k % 10 == 0:
            print(f"  {name}: {k}/{len(test)}", flush=True)
    pii_sent = len(PII) * (N_SHOT + 1) * len(test) if pii else 0
    report.append(
        (
            name,
            *scores(preds),
            secs * 1000 / len(test),
            usd,
            pii_sent,
            echoes / len(test),
        )
    )
    if errors:
        print(f"  {name}: {errors} unparseable replies counted as 0")


llm_run("LLM, full rows (names + emails sent)", pii=True)
llm_run("LLM, minimized (no PII sent)", pii=False)

print(
    f"\n{'Approach':40} {'Acc':>5} {'Prec':>5} {'Rec':>5} {'ms/pred':>8} {'$ (50)':>8} {'$ per 1M':>9} {'PII sent':>8} {'Echo':>5}"
)
for name, acc, prec, rec, ms, usd, pii_sent, echo in report:
    e = "-" if echo is None else f"{echo:.0%}"
    print(
        f"{name:40} {acc:5.0%} {prec:5.0%} {rec:5.0%} {ms:8.1f} {usd:8.4f} {usd / len(test) * 1e6:9.0f} {pii_sent:8} {e:>5}"
    )
print(
    "\nPII sent = name/email values that left the laptop (the 20 example customers are re-sent on every call)."
)
print("Echo = share of LLM replies that repeated the customer's name or email back.")
