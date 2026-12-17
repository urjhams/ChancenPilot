"""Route, points and next steps for the Opportunity Card. Plain rules, no LLM.

Source: §20a and §20b AufenthG and the annex to the law.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

THRESHOLD = 6
LEVELS = ["unknown", "none", "A1", "A2", "B1", "B2", "C1", "C2"]
Level = Literal["unknown", "none", "A1", "A2", "B1", "B2", "C1", "C2"]
# ISCO-08 groups of §18g Abs. 1 Satz 2 Nr. 1
SHORTAGE_GROUPS = ("132", "133", "134", "21", "221", "222", "225", "226", "23", "25")


class Profile(BaseModel):
    """Every field is required, so the model has to decide on each one. Facts the user did not give are null or "unknown"."""

    model_config = ConfigDict(extra="forbid")

    degree_id: str | None = Field(description="id of the matching degree from anabin_lookup, or null")
    age: int | None
    german_level: Level = Field(description="CEFR level of German")
    german_certificate: bool = Field(description="true only if the user says they hold a German certificate")
    english_level: Level = Field(description="CEFR level of English. Map scores, for example IELTS 5.5-6.5 to B2 and 7.0-8.0 to C1")
    english_certificate: bool = Field(description="true only if the certificate itself states the CEFR level. A mapped IELTS or TOEFL score is false")
    work_years_last_5: float | None = Field(description="years of work related to the degree and done after it was awarded, within the last 5 years")
    work_years_last_7: float | None = Field(description="years of work related to the degree and done after it was awarded, within the last 7 years")
    isco08_code: str | None = Field(description="ISCO-08 code of the occupation the degree qualifies for, for example 2411 for accountants")
    six_months_in_germany: bool = Field(description="6+ months of continuous legal stay in Germany in the last 5 years, no Schengen short stay")
    partner_applies_too: bool = Field(description="true only if a spouse or registered civil partner also qualifies, applies at the same office and moves together with the user. An unmarried partner does not count")
    partial_recognition: bool = Field(description="a German authority found the qualification partly equivalent")


def calculate(profile: Profile, institution: dict | None, degree: dict | None) -> dict:
    german, english = LEVELS.index(profile.german_level), LEVELS.index(profile.english_level)
    # Each period says something about the other one, and the user often gives only one of them.
    work_7 = max(profile.work_years_last_7 or 0, profile.work_years_last_5 or 0)
    work_5 = max(profile.work_years_last_5 or 0, work_7 - 2)
    rows = []

    def add(criterion, points, number, needs_proof=False):
        rows.append({"criterion": criterion, "points": points,
                     "legal_ref": f"§20b Abs. 1 Nr. {number}", "needs_proof": needs_proof})

    if profile.partial_recognition:
        add("partial_recognition", 4, 1, True)
    if german >= LEVELS.index("B2"):
        add("german_b2", 3, 2, not profile.german_certificate)
    elif german == LEVELS.index("B1"):
        add("german_b1", 2, 3, not profile.german_certificate)
    elif german == LEVELS.index("A2"):
        add("german_a2", 1, 4, not profile.german_certificate)
    if english >= LEVELS.index("C1"):
        add("english_c1", 1, 5, not profile.english_certificate)
    if work_7 >= 5:
        add("experience_5_in_7", 3, 6)
    elif work_5 >= 2:
        add("experience_2_in_5", 2, 7)
    if (profile.isco08_code or "").startswith(SHORTAGE_GROUPS):
        add("shortage_occupation", 1, 8)
    if profile.age is not None and profile.age <= 35:
        add("age_35_or_under", 2, 9)
    elif profile.age is not None and profile.age <= 40:
        add("age_36_to_40", 1, 10)
    if profile.six_months_in_germany:
        add("prior_stay", 1, 11)
    if profile.partner_applies_too:
        add("spouse", 1, 12)

    points = sum(row["points"] for row in rows)
    status = institution["status"] if institution else None
    has_language = german >= LEVELS.index("A1") or english >= LEVELS.index("B2")
    # A degree from an H+ or H+/- institution is our sign that it is state-recognized at home (§20a Abs. 4 Satz 3 Nr. 1).
    has_qualification = profile.partial_recognition or (degree is not None and status in ("H+", "H+/-"))

    if status == "H+" and degree and degree["university_level"] is True:
        route = "A"
    elif has_qualification and has_language and points >= THRESHOLD:
        route = "B"
    else:
        route = "none"

    return {
        "route": route, "points": points, "threshold": THRESHOLD, "breakdown": rows,
        "checks": _checks(institution, degree),
        "missing_facts": _missing_facts(profile, degree),
        "next_steps": _next_steps(route, points, german, english, has_language, has_qualification, profile.partial_recognition),
    }


def _missing_facts(profile: Profile, degree: dict | None) -> list[str]:
    missing = {
        "degree": degree is None,
        "age": profile.age is None,
        "German level": profile.german_level == "unknown",
        "English level": profile.english_level == "unknown",
        "years of work after the degree": profile.work_years_last_5 is None and profile.work_years_last_7 is None,
    }
    return [name for name, is_missing in missing.items() if is_missing]


def _next_steps(route, points, german, english, has_language, has_qualification, partial_recognition) -> list[str]:
    funds = "Prepare proof of funds: EUR 1,091 per month (2026 amount), for example in a blocked account."
    if route == "A":
        return ["Print the anabin pages of the university and the degree as proof.", funds]
    if route == "B" and partial_recognition:  # §20b Abs. 1 Satz 2: no state recognition at home needed
        return ["Include the notice of the German authority that found the qualification partly equivalent.", funds]
    if route == "B":
        return ["Order a ZAB statement that confirms the degree is state-recognized in its home country.", funds]
    steps = []
    if not has_qualification:
        steps.append("Ask the ZAB for a statement on the university and the degree.")
    if not has_language:
        steps.append("Reach German A1 or English B2. One of them is required.")
    if points < THRESHOLD:
        steps.append(f"Gain {THRESHOLD - points} more points.")
        if german < LEVELS.index("B2"):
            current = {"A2": 1, "B1": 2}.get(LEVELS[german], 0)
            steps.append("German: " + ", ".join(
                f"{level} adds {value - current}" for level, value in (("A2", 1), ("B1", 2), ("B2", 3)) if value > current) + ".")
        if english < LEVELS.index("C1"):
            steps.append("English C1 adds 1.")
    return steps


def _checks(institution: dict | None, degree: dict | None) -> list[dict]:
    checks = []
    if institution:
        checks.append({
            "key": "institution",
            "status": {"H+": "pass", "H-": "fail"}.get(institution["status"], "unclear"),
            "values": {"name": institution["name"], "status": institution["status"]},
            "citation_ids": [f"anabin:inst:{institution['id']}"],
        })
    for rating in (degree or {}).get("equivalences", []):
        equal = rating["class"] in ("Entspricht", "Gleichwertig")
        checks.append({
            "key": "degree",
            "status": "pass" if equal and rating["university_level"] else "unclear" if rating["university_level"] else "fail",
            "values": {"name": degree["name"], "rating": rating["class"], "german_degree_type": rating["german_degree_type"]},
            "citation_ids": [f"anabin:deg:{degree['id']}"],
        })
    return checks
