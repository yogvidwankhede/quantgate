"""Seeded multiple-choice items whose answers are computed, never hand-labelled."""
import datetime
import random

NAMES = ["Ana", "Ben", "Cara", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kim", "Lev"]
WORDS = ["banana", "bookkeeper", "committee", "mississippi", "parallel", "assessment", "pineapple",
         "referee", "coffee", "balloon", "tennessee", "possession", "cinnamon", "giraffe",
         "syllabus", "rhythm", "occurrence", "millennium", "strawberry", "engineering"]
SORT_WORDS = ["plant", "plank", "plate", "place", "plaza", "stone", "store", "storm", "story",
              "stork", "crane", "crate", "crash", "crave", "crawl", "brick", "bride", "brief"]


def _near(r, right, steps=(1, 2, 10)):
    """Three distinct wrong numbers close to the right one."""
    pool = sorted({right + s * sign for s in steps for sign in (-1, 1)} - {right})
    return r.sample(pool, 3)


def arithmetic(r):
    a, b, c = r.randint(3, 19), r.randint(3, 19), r.randint(2, 30)
    right = a * b + c
    return f"What is {a} times {b}, plus {c}?", [right, *_near(r, right)], right


def arithmetic_chain(r):
    a, b, c, d = r.randint(2, 15), r.randint(2, 15), r.randint(2, 5), r.randint(1, 9)
    right = (a + b) * c - d
    return (f"Add {a} and {b}, multiply the result by {c}, then subtract {d}. What is the result?",
            [right, *_near(r, right, (1, c, 10, 100))], right)


def word_problem(r):
    boxes, per, sold = r.randint(4, 15), r.randint(6, 24), r.randint(5, 40)
    sold = min(sold, boxes * per - 1)
    right = boxes * per - sold
    return (f"A shop receives {boxes} boxes with {per} pens in each box and sells {sold} pens. "
            "How many pens are left?", [right, *_near(r, right, (1, per, 10))], right)


def ordering(r):
    people = r.sample(NAMES, 5)  # tallest first
    facts = [f"{a} is taller than {b}." for a, b in zip(people, people[1:])]
    r.shuffle(facts)
    k = r.randrange(5)
    rank = ["tallest", "second tallest", "third tallest", "fourth tallest", "shortest"][k]
    others = r.sample([p for p in people if p != people[k]], 3)
    return f"{' '.join(facts)} Who is the {rank}?", [people[k], *others], people[k]


def dates(r):
    start = datetime.date(2026, 1, 1) + datetime.timedelta(days=r.randrange(365))
    n = r.randint(1, 12)

    def day(k):
        return (start + datetime.timedelta(days=k)).strftime("%A")

    others = r.sample([day(n + k) for k in range(1, 7)], 3)
    return f"If today is {day(0)}, what day is it in {n} days?", [day(n), *others], day(n)


def divisibility(r):
    k = r.choice([3, 4, 6, 7, 8, 9])
    good = [k * x for x in r.sample(range(4, 30), 3)]
    odd_one = k * r.randint(4, 29) + r.randint(1, k - 1)
    return (f"Exactly one of these numbers is not a multiple of {k}. Which one?",
            [*good, odd_one], odd_one)


def code_trace(r):
    start, lo, hi, add = r.randint(0, 9), r.randint(1, 4), r.randint(6, 10), r.randint(1, 5)
    skip = r.choice([2, 3])
    right = start
    for i in range(lo, hi):
        right += add if i % skip == 0 else i
    code = f"for i in range({lo}, {hi}): x += {add} if i % {skip} == 0 else i"
    return (f"In Python, x starts at {start} and then this runs: {code} Afterwards, what is x?",
            [right, *_near(r, right, (1, add + 1, lo, hi))], right)


def state_tracking(r):
    cups = ["red", "blue", "green", "white"]
    where = start = r.choice(cups)
    swaps = []
    for _ in range(r.randint(1, 3)):
        a, b = r.sample(cups, 2)
        swaps.append(f"the {a} and {b} cups are swapped")
        where = b if where == a else a if where == b else where
    return (f"A coin is under the {start} cup. Then " + ", then ".join(swaps) +
            ". Which cup is the coin under now?", list(cups), where)


def letter_count(r):
    word = r.choice(WORDS)
    letter = r.choice(sorted({c for c in word if word.count(c) > 1}))
    right = word.count(letter)
    pool = [x for x in range(0, 7) if x != right]
    return (f"How many times does the letter '{letter}' appear in the word '{word}'?",
            [right, *r.sample(pool, 3)], right)


def table_lookup(r):
    people = r.sample(NAMES, 4)
    while True:
        rows = [(p, r.randint(10, 60), r.randint(10, 60)) for p in people]
        totals = [a + b for _, a, b in rows]
        if len(set(totals)) == 4:
            break
    table = "; ".join(f"{p}: {a} in March, {b} in April" for p, a, b in rows)
    best = r.random() < 0.5
    pick = (max if best else min)(range(4), key=totals.__getitem__)
    return (f"Sales by person. {table}. Who sold the {'most' if best else 'least'} over both months?",
            list(people), people[pick])


def boolean_logic(r):
    values = {v: r.random() < 0.5 for v in "PQR"}
    op1, op2 = r.choice(["and", "or"]), r.choice(["and", "or"])
    neg = r.choice("PQR")
    term = {v: (f"not {v}" if v == neg else v) for v in "PQR"}
    x = {v: (not values[v]) if v == neg else values[v] for v in "PQR"}
    inner = (x["P"] and x["Q"]) if op1 == "and" else (x["P"] or x["Q"])
    right = (inner and x["R"]) if op2 == "and" else (inner or x["R"])
    facts = ", ".join(f"{v} is {'true' if values[v] else 'false'}" for v in "PQR")
    return (f"{facts}. Is the statement ({term['P']} {op1} {term['Q']}) {op2} {term['R']} true or false?",
            ["true", "false"], "true" if right else "false")


def alphabetical(r):
    words = r.sample(SORT_WORDS, 4)
    k = r.randrange(4)
    pos = ["first", "second", "third", "last"][k]
    return (f"Sort these words alphabetically: {', '.join(words)}. Which word comes {pos}?",
            list(words), sorted(words)[k])


KINDS = {f.__name__: f for f in (
    arithmetic, arithmetic_chain, word_problem, ordering, dates, divisibility,
    code_trace, state_tracking, letter_count, table_lookup, boolean_logic, alphabetical)}

# The paraphrase control asks the same question with a different closing instruction.
INSTRUCTIONS = {
    "default": "Reply with the answer only.",
    "paraphrase": "Respond with just the answer.",
}


def generate(per_category=250, seed=2026, instruction="default"):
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
                "question": f"{question} Options: {', '.join(choices)}. {INSTRUCTIONS[instruction]}",
                "choices": choices,
                "answer": str(answer),
            })
    return items


def to_tsv(items):
    return "".join(
        "\t".join([x["id"], x["category"], x["question"], "|".join(x["choices"]), x["answer"]]) + "\n"
        for x in items
    )
