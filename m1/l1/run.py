import anthropic, string
from collections import Counter

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from this terminal session
MODEL = "claude-haiku-5-5"
N = 10

OPEN = (
    "Contoso is migrating from Azure DevOps to GitHub. "
    "In one sentence, what is the first thing they should migrate?"
)
CONSTRAINED = (
    "Contoso is migrating from Azure DevOps to GitHub. "
    "What should they migrate first? Reply with exactly one word from this list "
    "and nothing else: Repositories, Pipelines, WorkItems, Permissions."
)


def text_of(r):
    return "".join(b.text for b in r.content if b.type == "text").strip() or "(no text)"


def run(label, prompt, max_tokens, normalize=False):
    answers, stops, t_in, t_out = [], Counter(), 0, 0
    for _ in range(N):
        r = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        a = text_of(r)
        if normalize:
            a = a.strip(string.punctuation + " ").lower()
        answers.append(a)
        stops[r.stop_reason] += 1
        t_in += r.usage.input_tokens
        t_out += r.usage.output_tokens
    d = Counter(answers)
    print(f"\n=== {label} (default sampling, {N} runs, max_tokens={max_tokens}) ===")
    print(f"distinct answers: {len(d)} / {N}")
    print(f"stop reasons: {dict(stops)}")  # end_turn = finished; max_tokens = cut off
    print(f"avg tokens in/out: {t_in / N:.0f} / {t_out / N:.0f}")
    for a, c in d.most_common(4):
        print(f"  [{c}x] {a}")


run("A. Open-ended prompt", OPEN, 1000)
run("B. Constrained to 4 choices", CONSTRAINED, 1000, normalize=True)
