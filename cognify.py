import json
import re
from typing import Optional, List

import requests
from pydantic import BaseModel, ValidationError

class Task(BaseModel):
    title: str
    deadline: Optional[str] = None
    category: Optional[str] = None
    effort: Optional[str] = None
    est_minutes: Optional[int] = None
    

def ask_ollama(prompt: str, model: str = "phi3") -> str:
    """
    Sends a prompt to Ollama using the /api/chat endpoint and returns the model output.
    """
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": False
    }

    r = requests.post(url, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]

def extract_json(text: str) -> str:
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        raise ValueError("Could not find a JSON array in the model output.")
    return match.group(0)

def brain_dump_to_tasks(brain_dump: str) -> List[Task]:
    schema_hint = """
        Return ONLY a JSON array. No extra commentary.
        Each item must be an object with:
        - title (string)
        - deadline (string in YYYY-MM-DD or null)
        - category (string or null)
        - effort ("low"|"medium"|"high"|null)
        - est_minutes (integer or null)

        Example:
        [
        {"title":"CS240 assignment", "deadline":"2026-02-23", "category":"school", "effort":"high", "est_minutes":180}
        ]
        """

    prompt = f"""
You are extracting tasks from a student's messy brain dump.
{schema_hint}

Brain dump:
{brain_dump}
"""

    raw = ask_ollama(prompt)
    # print("\n--- RAW MODEL OUTPUT ---\n")
    # print(raw)
    # print("\n--- END RAW OUTPUT ---\n")
    json_str = extract_json(raw)
    data = json.loads(json_str)

    tasks: List[Task] = []
    for item in data:
        tasks.append(Task(**item))  # validates fields using Pydantic

    return tasks

def estimate_minutes(task: Task) -> int:
    # If the model didn't give a time estimate, use a simple rule-of-thumb.
    if task.est_minutes is not None:
        return task.est_minutes

    effort = (task.effort or "").lower()
    if effort == "high":
        return 120
    if effort == "medium":
        return 60
    return 30


def priority_score(task: Task) -> float:
    """
    A simple scoring formula:
    - deadlines matter
    - high effort = higher priority (usually needs more time)
    - category can add small boosts
    """

    score = 0.0

    # Effort weight
    effort = (task.effort or "").lower()
    if effort == "high":
        score += 3
    elif effort == "medium":
        score += 2
    else:
        score += 1

    # Category boost
    category = (task.category or "").lower()
    if category in ["school", "work"]:
        score += 2
    elif category in ["health"]:
        score += 1

    # Deadline boost (very basic):
    # if there's a deadline at all, bump it
    if task.deadline:
        score += 3

    return score


def plan_tasks(tasks: List[Task]) -> List[dict]:
    planned = []
    for t in tasks:
        mins = estimate_minutes(t)
        score = priority_score(t)
        planned.append(
            {
                "title": t.title,
                "deadline": t.deadline,
                "category": t.category,
                "effort": t.effort,
                "est_minutes": mins,
                "priority": round(score, 2),
            }
        )

    planned.sort(key=lambda x: x["priority"], reverse=True)
    return planned


# -----------------------------
# 6) CLI entry point
# -----------------------------
def main():
    print("\nCognify CLI (v1) — paste your brain dump. End with an empty line.\n")

    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)

    brain_dump = "\n".join(lines).strip()
    if not brain_dump:
        print("No input received. Bye!")
        return

    try:
        tasks = brain_dump_to_tasks(brain_dump)
    except (ValueError, json.JSONDecodeError, ValidationError) as e:
        print("\n❌ Failed to parse tasks cleanly.\n")
        print("Error:", e)
        return

    planned = plan_tasks(tasks)

    print("\n✅ Your prioritized plan:\n")
    for i, t in enumerate(planned, start=1):
        print(f"{i}. {t['title']}")
        print(f"   category: {t['category']} | effort: {t['effort']} | est: {t['est_minutes']} min")
        print(f"   deadline: {t['deadline']} | priority: {t['priority']}\n")


if __name__ == "__main__":
    main()
