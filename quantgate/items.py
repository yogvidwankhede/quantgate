"""Seeded multiple-choice items whose answers are computed, not hand-labelled."""
import datetime
import random
import sys

NAMES = ["Ana", "Ben", "Cara", "Dev", "Eli", "Fay"]


def _arithmetic(r):
    a, b, c = r.randint(3, 19), r.randint(3, 19), r.randint(2, 30)
    right = a * b + c
    wrong = r.sample([right + d for d in (-10, -2, -1, 1, 2, 10)], 3)
    return f"What is {a} times {b}, plus {c}?", [right, *wrong], right


def _ordering(r):
    a, b, c = r.sample(NAMES, 3)
    facts = [f"{a} is taller than {b}.", f"{b} is taller than {c}."]
    r.shuffle(facts)
    ask_tall = r.random() < 0.5
    q = f"{' '.join(facts)} Who is the {'tallest' if ask_tall else 'shortest'}?"
    return q, [a, b, c], a if ask_tall else c


def _dates(r):
    start = datetime.date(2026, 1, 1) + datetime.timedelta(days=r.randrange(365))
    n = r.randint(2, 40)

    def day(k):
        return (start + datetime.timedelta(days=k)).strftime("%A")

    others = r.sample([day(n + k) for k in range(1, 7)], 3)
    return f"If today is {day(0)}, what day is it in {n} days?", [day(n), *others], day(n)


def _negation(r):
    numbers = [2 * x for x in r.sample(range(6, 49), 3)]
    odd = 2 * r.randint(6, 48) + 1
    numbers.insert(r.randrange(4), odd)
    return f"Which of these numbers is not even: {', '.join(map(str, numbers))}?", numbers, odd


KINDS = {"arithmetic": _arithmetic, "ordering": _ordering, "dates": _dates, "negation": _negation}


def generate(per_category=100, seed=7):
    r = random.Random(seed)
    items = []
    for name, make in KINDS.items():
        for i in range(per_category):
            question, choices, answer = make(r)
            choices = [str(c) for c in choices]
            r.shuffle(choices)
            items.append({
                "id": f"{name}-{i:03d}",
                "category": name,
                "question": f"{question} Options: {', '.join(choices)}. Reply with the answer only.",
                "choices": choices,
                "answer": str(answer),
            })
    return items


def to_tsv(items):
    return "".join(
        "\t".join([x["id"], x["category"], x["question"], "|".join(x["choices"]), x["answer"]]) + "\n"
        for x in items
    )


if __name__ == "__main__":
    sys.stdout.write(to_tsv(generate()))
