import pandas as pd

from data_cleaner import clean_leads


# Load the raw dataset
file_path = "Cohort 3 Assessment — Task 1 Leads (messy).csv"

raw_df = pd.read_csv(file_path)

# Clean the dataset
df = clean_leads(raw_df)


# ------------------------------------------
# Phrases we want to investigate
# ------------------------------------------

signals = {
    "budget_ready": [
        "budget approved",
        "budget is approved",
        "budget confirmed",
        "have budget",
        "budget ready",
        "allocated budget"
    ],

    "budget_uncertain": [
        "budget not locked",
        "budget isn't locked",
        "not sure about budget",
        "depends on pricing",
        "depends on the price",
        "need to discuss budget"
    ],

    "high_intent": [
        "ready to start",
        "ready to move forward",
        "want to get started",
        "want to move forward",
        "looking to hire",
        "need a solution",
        "want it implemented"
    ],

    "urgency": [
        "urgent",
        "urgently",
        "asap",
        "immediately",
        "this week",
        "this month",
        "next week",
        "before next month",
        "priority"
    ],

    "researching": [
        "researching",
        "just researching",
        "looking into",
        "exploring",
        "curious about"
    ],

    "comparing": [
        "comparing",
        "comparing a few options",
        "looking at options",
        "evaluating options"
    ],

    "decision_authority": [
        "i make the call",
        "decision is mine",
        "i decide",
        "i'm the decision maker",
        "my decision"
    ],

    "price_sensitive": [
        "price sensitive",
        "can't afford",
        "cannot afford",
        "can't really pay",
        "limited budget",
        "too expensive"
    ],

    "disqualify": [
        "not looking to buy",
        "looking for a job",
        "looking for employment",
        "student project",
        "university project",
        "just learning",
        "qa test",
        "test entry"
    ]
}
# ------------------------------------------
# Count signals
# ------------------------------------------

notes = (
    df["notes"]
    .fillna("")
    .str.lower()
)


print("\n--- INTENT SIGNAL ANALYSIS ---")

for category, phrases in signals.items():

    count = 0

    for phrase in phrases:
        count += notes.str.contains(
            phrase,
            regex=False
        ).sum()

    print(
        f"{category:<20} {count}"
    )