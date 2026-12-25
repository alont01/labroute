from pathlib import Path

LABELS = ["CWE-79", "CWE-89", "CWE-862", "OTHER"]
LEVELS = ["easy", "medium", "hard"]


def corpus():
    cases = []
    for group in Path(__file__).with_name("scenarios.txt").read_text().split("# ")[1:]:
        label, *lines = group.strip().splitlines()
        if label not in LABELS or len(lines) != 18:
            raise ValueError(label)
        for i, line in enumerate(lines):
            split, difficulty = (("train", i // 3) if i < 9 else
                                 ("dev", i - 9) if i < 12 else ("test", (i - 12) // 2))
            forms = [line]
            if split == "train":
                forms += ["Reviewer notes. " + line, "During staging review we recorded this finding. " + line,
                          line + " This was documented in the final review."]
            for text in forms:
                cases.append(dict(family=f"{label}-{i+1}", split=split, level=LEVELS[difficulty],
                                  label=label, text=text))
    return cases
