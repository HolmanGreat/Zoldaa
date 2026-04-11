import pandas as pd
from datetime import datetime, timedelta

# -------------------------------
# Phase Calculation (keep reusable)
# -------------------------------
def calculate_cycle_phase(cycle_day, cycle_length):
    ovulation_day = cycle_length - 14

    if cycle_day <= 5:
        return "Menstrual 🩸"
    elif cycle_day < ovulation_day:
        return "Follicular 🌱"
    elif cycle_day == ovulation_day:
        return "Ovulation 🥚"
    else:
        return "Luteal 🌙"


# -------------------------------
# Core Insight Engine
# -------------------------------
def generate_user_insights(df, user_data):
    insights = []

    if df.empty:
        return ["Start logging daily to unlock personalized insights."]

    cycle_length = user_data.get("cycle_length", 28)
    cycle_start = user_data.get("cycle_start_date")

    if cycle_start:
        today = datetime.now()
        cycle_day = ((today - cycle_start).days % cycle_length) + 1
        phase = calculate_cycle_phase(cycle_day, cycle_length)
    else:
        cycle_day = None
        phase = None

    df = df.sort_values("date")

    recent_cutoff = df["date"].max() - timedelta(days=5)
    recent_df = df[df["date"] >= recent_cutoff]
    past_df = df[df["date"] < recent_cutoff]

    for symptom, group in df.groupby("symptom"):
        recent_avg = recent_df[recent_df["symptom"] == symptom]["score"].mean()
        past_avg = past_df[past_df["symptom"] == symptom]["score"].mean()

        if pd.isna(recent_avg):
            continue

        if not pd.isna(past_avg) and recent_avg > past_avg + 2:
            insights.append(f"{symptom} has spiked recently compared to your usual pattern.")

        if recent_avg >= 7:
            insights.append(f"{symptom} has been consistently intense over the last few days.")
        elif 4 <= recent_avg < 7:
            insights.append(f"{symptom} tends to stay at a moderate level in your recent logs.")

    # Phase interpretation
    if phase:
        if "Luteal" in phase:
            insights.append("You're in your luteal phase — symptoms may feel more intense.")
        elif "Ovulation" in phase:
            insights.append("You're around ovulation — energy and libido may be higher.")
        elif "Menstrual" in phase:
            insights.append("You're in your menstrual phase — rest is especially important.")

    # Correlation
    pivot = df.pivot_table(index="date", columns="symptom", values="score")

    if "Stress_levels" in pivot.columns and "Migraines" in pivot.columns:
        corr = pivot["Stress_levels"].corr(pivot["Migraines"])
        if corr and corr > 0.6:
            insights.append("Stress and migraines seem to rise together for you.")

    if not insights:
        insights.append("No strong patterns yet — keep logging.")

    return insights, cycle_day, phase


# -------------------------------
# Narrative Layer (LLM-ready)
# -------------------------------
def generate_narrative(pipe, insights, cycle_day, phase):

    prompt = f"""
You are a health insight assistant for a menstrual cycle tracking app.

Write a natural, empathetic 2–3 sentence summary based on the user's data.

Rules:
- Do NOT repeat labels like "Cycle day" or "Insights"
- Do NOT list items
- Do NOT echo the input structure
- Speak naturally and directly to the user

Context:
Cycle day: {cycle_day}
Phase: {phase}
Key patterns: {", ".join(insights)}

Response:
"""

    result = pipe(prompt, max_new_tokens=120, do_sample=True, temperature=0.7)
    return result[0]["generated_text"].strip()


def clean_narrative(text):
    # Remove accidental labels if model still leaks them
    text = text.replace("User cycle day:", "")
    text = text.replace("Phase:", "")
    text = text.replace("Insights:", "")
    return text.strip()
