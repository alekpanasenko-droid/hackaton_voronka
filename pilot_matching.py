import math

from pilot_ai import PilotAI, skills_in
from pilot_catalog import CATALOG, checked_case
from pilot_config import RATING


def candidates(document):
    entries = {key: {**profile, "evidence": list(profile["evidence"])} for key, profile in CATALOG.items()}
    profile = document["profiles"].get("contractor")
    if profile:
        skill_test = document["skill_tests"].get("contractor", {})
        pet = profile.get("pet", {})
        project_text = " ".join(pet.get(field, "") for field in ("description", "tags", "areas"))
        skills = set(profile["skills"]) | set(skills_in(project_text))
        evidence = list(document["evidence"].get("contractor", []))
        if skill_test.get("passed"):
            skills.add("Тестирование")
            evidence.append(checked_case("Контрольная выборка переходов", ["Тестирование"],
                                         skill_test["summary"], "Демо-проверка навыка"))
        if pet:
            evidence.append({
                "title": "Пет-проект на GitHub", "skills": skills_in(project_text), "detail": pet["description"],
                "source": "GitHub · добавлено исполнителем", "url": pet["url"], "verified": False,
            })
        entries["contractor"] = {**profile, "skills": sorted(skills), "evidence": evidence}
    for key, profile in entries.items():
        profile["evidence"].extend(document["cases"].get(key, []))
    return entries


def evidence_rating(evidence):
    points = {"Демо-проверка навыка": RATING.skill_test, "Приёмка демо-пилота": RATING.commercial_case}
    return min(RATING.maximum, sum(
        points.get(item["source"], RATING.reviewed_case) for item in evidence if item["verified"]
    ))


def cosine(left, right):
    denominator = math.hypot(*left) * math.hypot(*right)
    return sum(a * b for a, b in zip(left, right)) / denominator if denominator else 0.0


def rank(document, required, budget, days):
    task = document["task"]["draft"]
    task_text = " ".join(value for key, value in task.items() if key != "subtask")
    subtask = task["subtask"]
    task_skills = set(skills_in(task_text))
    subtask_skills = set(skills_in(subtask))
    eligible = []
    for key, profile in candidates(document).items():
        junior = profile["level"] == "Джун"
        scope = subtask if junior else task_text
        if not scope or profile["budget"] > budget or profile["days"] > days:
            continue
        if not set(required).issubset(profile["skills"]):
            continue
        relevant_skills = set(required) | (subtask_skills if junior else task_skills)
        related = [
            item for item in profile["evidence"]
            if item["verified"] and set(item["skills"]) & relevant_skills
        ]
        if junior and not related:
            continue
        profile_text = " ".join([
            profile["role"], ", ".join(profile["skills"]), profile["approach"],
            *(f"{item['title']} {item['detail']}" for item in related),
        ])
        eligible.append((key, profile, related, profile_text))
    if not eligible:
        return [], "Подходящих кандидатов нет"
    vectors, source = PilotAI().embeddings([task_text, subtask or task_text, *(item[3] for item in eligible)])
    ranked = []
    for (key, profile, related, _), vector in zip(eligible, vectors[2:]):
        junior = profile["level"] == "Джун"
        similarity = max(0.0, min(1.0, cosine(vectors[1 if junior else 0], vector)))
        experience = evidence_rating(related) / RATING.maximum
        ranked.append({
            "candidate": key, "name": profile["name"], "level": profile["level"], "role": profile["role"],
            "budget": profile["budget"], "days": profile["days"], "approach": profile["approach"],
            "required": sorted(required), "evidence": related[:3], "junior": junior,
            "score": similarity * RATING.similarity_weight + experience * RATING.experience_weight,
        })
    ranked.sort(key=lambda result: (-result["score"], result["candidate"]))
    selected = ranked[:3]
    if subtask and len(selected) == 3:
        for junior in (True, False):
            if all(item["junior"] != junior for item in selected):
                candidate = next((item for item in ranked if item["junior"] == junior), None)
                if candidate:
                    selected[-1] = candidate
    return selected, source
