


import re
import pandas as pd


def parse_budget(value):
    if pd.isna(value):
        return pd.Series({"budget_min": None, "budget_max": None, "budget_status": "unknown"})

    value = str(value).strip().lower()

    if value in ["tbd", "depends", ""]:
        return pd.Series({"budget_min": None, "budget_max": None, "budget_status": "unknown"})

    cleaned = value.replace("$", "").replace(",", "").replace("/mo", "")

    match = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)k\b", cleaned)
    if match:
        return pd.Series({
            "budget_min": float(match.group(1)) * 1000,
            "budget_max": float(match.group(2)) * 1000,
            "budget_status": "range"
        })

    cleaned = re.sub(
        r"(\d+(?:\.\d+)?)k\b",
        lambda m: str(float(m.group(1)) * 1000),
        cleaned
    )

    numbers = re.findall(r"\d+(?:\.\d+)?", cleaned)

    if len(numbers) >= 2:
        return pd.Series({
            "budget_min": float(numbers[0]),
            "budget_max": float(numbers[1]),
            "budget_status": "range"
        })

    if len(numbers) == 1:
        amount = float(numbers[0])
        return pd.Series({
            "budget_min": amount,
            "budget_max": amount,
            "budget_status": "stated"
        })

    return pd.Series({"budget_min": None, "budget_max": None, "budget_status": "unknown"})


def parse_employee_value(value):
    """Parse the structured employee field into a min/max range."""

    if pd.isna(value):
        return pd.Series({"employee_min": None, "employee_max": None})

    text = str(value).strip().lower()

    range_match = re.search(r"(\d+)\s*(?:-|–|—|to)\s*(\d+)", text)

    if range_match:
        return pd.Series({
            "employee_min": int(range_match.group(1)),
            "employee_max": int(range_match.group(2))
        })

    numbers = re.findall(r"\d+", text)

    if not numbers:
        return pd.Series({"employee_min": None, "employee_max": None})

    minimum = int(numbers[0])

    return pd.Series({
        "employee_min": minimum,
        "employee_max": None if "+" in text else minimum
    })


def extract_employees_from_notes(notes):
    """
    Extract explicit company/team size from conversation notes.

    Examples:
        "15 people" -> 15
        "50 employees" -> 50
        "30-50 people" -> 30-50
        "team of 20" -> 20
        "20-person team" -> 20
    """

    if pd.isna(notes):
        return pd.Series({
            "note_employee_min": None,
            "note_employee_max": None
        })

    text = str(notes).strip().lower()

    # Ranges such as "30-50 people" or "20 to 40 employees"
    range_patterns = [
        r"(\d+)\s*(?:-|–|—|to)\s*(\d+)\s*(?:people|employees|staff|persons?)",
        r"(\d+)\s*(?:-|–|—|to)\s*(\d+)\s*-?person"
    ]

    for pattern in range_patterns:
        match = re.search(pattern, text)
        if match:
            return pd.Series({
                "note_employee_min": int(match.group(1)),
                "note_employee_max": int(match.group(2))
            })

    # Exact counts such as "15 people", "52 employees"
    exact_patterns = [
        r"(\d+)\s*\+?\s*(?:people|employees|staff|persons?)",
        r"(\d+)\s*-?person\s+(?:team|company|business)"
    ]

    for pattern in exact_patterns:
        match = re.search(pattern, text)
        if match:
            number = int(match.group(1))
            phrase = text[match.start():match.end() + 1]

            return pd.Series({
                "note_employee_min": number,
                "note_employee_max": None if "+" in phrase else number
            })

    # "team of 20"
    team_match = re.search(
        r"(?:team|staff|workforce)\s+of\s+(\d+)\s*\+?",
        text
    )

    if team_match:
        number = int(team_match.group(1))
        phrase = text[team_match.start():team_match.end() + 1]

        return pd.Series({
            "note_employee_min": number,
            "note_employee_max": None if "+" in phrase else number
        })

    return pd.Series({
        "note_employee_min": None,
        "note_employee_max": None
    })


def resolve_employee_data(row):
    """
    Prefer an explicit employee count from the conversation note.
    If the note contains no employee information, keep the
    structured CSV value.
    """

    structured_min = row["employee_min"]
    structured_max = row["employee_max"]
    note_min = row["note_employee_min"]
    note_max = row["note_employee_max"]

    if pd.isna(note_min):
        return pd.Series({
            "employee_min": structured_min,
            "employee_max": structured_max,
            "employee_source": "structured_data",
            "employee_conflict": False
        })

    conflict = False

    if pd.notna(structured_min) and structured_min != note_min:
        conflict = True

    if (
        pd.notna(structured_max)
        and pd.notna(note_max)
        and structured_max != note_max
    ):
        conflict = True

    return pd.Series({
        "employee_min": note_min,
        "employee_max": note_max,
        "employee_source": "conversation_note",
        "employee_conflict": conflict
    })


def clean_leads(df):
    """Clean and standardise the lead dataset."""

    df = df.copy()

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )

    # Remove obvious test/header records.
    test_ids = ["header", "asdf", "testrow"]

    df["lead_id"] = df["lead_id"].astype("string").str.strip()

    df = df[
        ~df["lead_id"].str.lower().isin(test_ids)
    ].copy()

    # Remove completely empty rows and rows without an ID.
    df = df.dropna(how="all")
    df = df[df["lead_id"].notna()].copy()

    # Remove rows containing no useful lead information.
    information_columns = [
        "name",
        "email",
        "company",
        "website",
        "title",
        "notes"
    ]

    df = df.dropna(
        subset=information_columns,
        how="all"
    ).copy()

    # Prefer original submissions over rows marked as duplicates.
    df["is_duplicate_submission"] = (
        df["notes"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.contains("duplicate submission", na=False)
    )

    df = df.sort_values("is_duplicate_submission")
    df = df.drop_duplicates(
        subset="lead_id",
        keep="first"
    ).copy()

    df = df.drop(columns=["is_duplicate_submission"])

    # Standardise IDs.
    df["lead_id"] = df["lead_id"].astype(str).str.strip()

    df["lead_id"] = df["lead_id"].apply(
        lambda x: x if x.startswith("L-") else f"L-{x}"
    )

    # -----------------------------------------------------
    # Employee data from structured field
    # -----------------------------------------------------

    structured = df["employees"].apply(parse_employee_value)
    df = pd.concat([df, structured], axis=1)

    # -----------------------------------------------------
    # Employee data from conversation notes
    # -----------------------------------------------------

    note_data = df["notes"].apply(extract_employees_from_notes)
    df = pd.concat([df, note_data], axis=1)

    # -----------------------------------------------------
    # Resolve conflicts
    # -----------------------------------------------------

    resolved = df.apply(resolve_employee_data, axis=1)

    df = df.drop(columns=["employee_min", "employee_max"])
    df = pd.concat([df, resolved], axis=1)

    # -----------------------------------------------------
    # Budget data
    # -----------------------------------------------------

    budget_data = df["monthly_budget"].apply(parse_budget)
    df = pd.concat([df, budget_data], axis=1)

    return df


if __name__ == "__main__":

    print("--- NOTE EMPLOYEE TESTS ---")

    tests = [
        "We're a PPC agency, 15 people.",
        "We're a GTM agency, 52 people.",
        "We're an influencer marketing agency, 26 people.",
        "We're an agency with 30-50 employees.",
        "We have a team of 20 people.",
        "We have 56+ staff."
    ]

    for note in tests:
        print(note)
        print(extract_employees_from_notes(note).to_dict())
        print()