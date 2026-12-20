"""CV score report: simple, transparent rules (no AI guesswork). Four category scores, a checklist and the exact lines to fix."""
import re

ACTION = set("""built developed designed implemented led managed created improved reduced increased launched optimized optimised automated deployed
analyzed analysed delivered migrated integrated architected maintained tested wrote trained mentored coordinated negotiated achieved generated streamlined
resolved established engineered configured collaborated presented researched organized organised owned drove scaled refactored supported documented""".split())
WEAK = [("responsible for", "Start with a strong verb such as built, led or improved."), ("worked on", "Say what you did and what changed."),
        ("helped", "Say exactly what you contributed."), ("duties included", "List achievements, not duties."),
        ("various", "Replace 'various' with the specific items."), ("etc", "Avoid 'etc.'; name the specifics."),
        ("hard worker", "Show it with a result instead of claiming it."), ("team player", "Show teamwork with an example and its result."),
        ("detail-oriented", "Prove it with a result instead of claiming it."), ("references available", "Remove it; employers will ask when needed.")]
BULLET = re.compile(r"^\s*(?:[-•*▪●◦–—·]|\d+[.)])\s+")
PRONOUN = re.compile(r"\b(?:I|my|me|myself)\b")
LONG_WORDS, SHORT_WORDS = 40, 6

def content_lines(raw: str) -> list:
    lines = [BULLET.sub("", l).strip() for l in raw.splitlines()]
    lines = [l for l in lines if SHORT_WORDS <= len(l.split()) <= 90 and not l.endswith(":")]
    if len(lines) < 4:                                    # one big paragraph (for example pasted text): split into sentences
        lines = [s.strip() for s in re.split(r"(?<=[.!?;])\s+", raw) if SHORT_WORDS <= len(s.split()) <= 90]
    return lines

def _first_verb(line: str) -> bool:
    w = re.sub(r"[^a-z]", "", (line.split() or [""])[0].lower())
    return w in ACTION or (len(w) > 4 and w.endswith("ed"))

def checklist(raw: str, skills: set) -> list:
    low, words = raw.lower(), len(raw.split())
    checks = [
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", raw)), "Add a professional email address at the top."),
        ("Phone number", bool(re.search(r"\+?\d[\d\s().-]{7,}\d", raw)), "Add a phone number recruiters can call."),
        ("LinkedIn or GitHub link", bool(re.search(r"linkedin\.com|github\.com", low)), "Add your LinkedIn or GitHub profile link."),
        ("Education section", bool(re.search(r"\beducation\b|\bbachelor|\bb\.?sc\b|university|college", low)), "Add an Education section."),
        ("Experience or projects", bool(re.search(r"\bexperience\b|\bprojects?\b|\binternship", low)), "Add Experience or Projects with what you built."),
        ("Skills section", bool(re.search(r"\bskills\b|technologies|tools", low)), "Add a Skills section listing your tools."),
        ("Enough detected skills (8+)", len(skills) >= 8, "List more tools and technologies you actually used (8 or more)."),
        ("Measurable results", len(re.findall(r"\d+\s?%|\b\d{2,}\b", raw)) >= 3, "Add numbers: users, speed-ups, percentages, team size."),
        ("Good length (250 to 1000 words)", 250 <= words <= 1000, "Aim for 1 to 2 pages (about 250 to 1000 words)."),
    ]
    return [{"name": n, "ok": ok, "tip": t} for n, ok, t in checks]

def score_cv(raw: str, skills: set) -> dict:
    items = checklist(raw, skills); lines = content_lines(raw); n = len(lines)
    with_num = [l for l in lines if re.search(r"\d", l)]; acts = [l for l in lines if _first_verb(l)]
    weak_hits, flags = 0, []
    for l in lines:
        low = l.lower()
        for phrase, tip in WEAK:
            if re.search(r"\b" + re.escape(phrase) + r"\b", low):
                weak_hits += 1; flags.append({"line": l[:170], "reason": f"Weak phrase: “{phrase}”", "tip": tip}); break
    pronouns = sum(len(PRONOUN.findall(l)) for l in lines); long_lines = [l for l in lines if len(l.split()) > LONG_WORDS]
    for l in long_lines[:2]: flags.append({"line": l[:170], "reason": "Very long sentence", "tip": "Split it into two shorter bullets."})
    for l in [l for l in acts if l not in with_num][:3]:
        flags.append({"line": l[:170], "reason": "No result or number", "tip": "Add what changed: users, time saved, a percentage or a team size."})
    impact = 40 if not n else round(100 * (0.6 * min(len(with_num) / n / 0.35, 1) + 0.4 * min(len(acts) / n / 0.5, 1)))
    style = max(0, 100 - min(40, 10 * weak_hits) - min(20, 5 * pronouns) - min(24, 8 * len(long_lines)))
    struct_names = {"Email address", "Phone number", "LinkedIn or GitHub link", "Education section", "Experience or projects", "Skills section", "Good length (250 to 1000 words)"}
    structure = round(100 * sum(i["ok"] for i in items if i["name"] in struct_names) / len(struct_names))
    skill_score = round(100 * min(len(skills) / 12, 1))
    cats = [{"name": "Impact", "score": impact, "note": "Results with numbers and strong action verbs"},
            {"name": "Structure", "score": structure, "note": "Contact details, sections and length"},
            {"name": "Skills", "score": skill_score, "note": "Tools and skills we could detect"},
            {"name": "Style", "score": style, "note": "Clear, specific wording"}]
    return {"score": round(sum(c["score"] for c in cats) / 4), "items": items, "categories": cats, "flags": flags[:8], "words": len(raw.split()),
            "stats": {"lines": n, "with_numbers": len(with_num), "action_verbs": len(acts), "weak_phrases": weak_hits}}
