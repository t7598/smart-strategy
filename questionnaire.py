"""Parses the questionnaire text (Emir's Section 5) into a structure the app can render."""
import re
def load(path="questionnaire_src.txt"):
    lines = [re.sub(r"^\s*\d+\t", "", l) for l in open(path, encoding="utf8").read().splitlines()]
    start = next(i for i, l in enumerate(lines) if l.strip().startswith("5.1."))
    dims, cur_d, cur_q = [], None, None
    for l in lines[start:]:
        if re.match(r"\s*7\.\s+SYSTEM", l): break
        m = re.match(r"\s*5\.(\d)\.\s*(.+)", l)
        if m: cur_d = {"name": m.group(2).strip(), "desc": "", "questions": []}; dims.append(cur_d); cur_q = None; continue
        m = re.match(r"\s*Q(\d+)\.\s*(.+)", l)
        if m and cur_d is not None: cur_q = {"n": int(m.group(1)), "text": m.group(2).strip(), "options": []}; cur_d["questions"].append(cur_q); continue
        m = re.match(r"\s*([A-D])\)\s*(.+)", l)
        if m and cur_q is not None: cur_q["options"].append((m.group(1), m.group(2).strip())); continue
        if cur_d is not None and cur_q is None and l.strip() and not cur_d["desc"]: cur_d["desc"] = l.strip()
    assert len(dims) == 7 and all(len(d["questions"]) == 3 for d in dims) and all(len(q["options"]) == 4 for d in dims for q in d["questions"])
    return dims
