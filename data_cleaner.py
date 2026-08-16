import re
import pandas as pd


# ==========================================
# 1. BUDGET CLEANER
# ==========================================

def parse_budget(value):
    """
    Convert messy monthly budget values into:
    - budget_min
    - budget_max
    - budget_status
    """

    if pd.isna(value):
        return pd.Series({
            "budget_min": None,
            "budget_max": None,
            "budget_status": "unknown"
        })

    value = str(value).strip().lower()

    # Unknown budget
    if value in ["tbd", "depends", ""]:
        return pd.Series({
            "budget_min": None,
            "budget_max": None,
            "budget_status": "unknown"
        })

    # Remove currency symbols and commas
    cleaned = value.replace("$", "").replace(",", "")

    # Remove /mo
    cleaned = cleaned.replace("/mo", "")

    # ------------------------------------------
    # Handle ranges such as:
    # 6-8k → 6000-8000
    # ------------------------------------------

    range_match = re.search(
        r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)k",
        cleaned
    )

    if range_match:
        minimum = float(range_match.group(1)) * 1000
        maximum = float(range_match.group(2)) * 1000

        return pd.Series({
            "budget_min": minimum,
            "budget_max": maximum,
            "budget_status": "range"
        })

    # ------------------------------------------
    # Convert individual k values
    # 5k → 5000
    # ------------------------------------------

    cleaned = re.sub(
        r"(\d+(?:\.\d+)?)k",
        lambda match: str(
            float(match.group(1)) * 1000
        ),
        cleaned
    )

    # Find numbers
    numbers = re.findall(
        r"\d+(?:\.\d+)?",
        cleaned
    )

    # ------------------------------------------
    # Handle ranges such as:
    # 5000-7000
    # ------------------------------------------

    if len(numbers) >= 2:
        minimum = float(numbers[0])
        maximum = float(numbers[1])

        return pd.Series({
            "budget_min": minimum,
            "budget_max": maximum,
            "budget_status": "range"
        })

    # ------------------------------------------
    # Handle single budget
    # ------------------------------------------

    if len(numbers) == 1:
        amount = float(numbers[0])

        # Treat zero separately
        if amount == 0:
            return pd.Series({
                "budget_min": 0,
                "budget_max": 0,
                "budget_status": "no_budget"
            })

        return pd.Series({
            "budget_min": amount,
            "budget_max": amount,
            "budget_status": "stated"
        })

    # Anything we cannot interpret
    return pd.Series({
        "budget_min": None,
        "budget_max": None,
        "budget_status": "unknown"
    })


# ==========================================
# 2. EMPLOYEE COUNT CLEANER
# ==========================================

def parse_employees(value):
    """
    Convert messy employee counts into:
    - employee_min
    - employee_max

    Examples:
    67      → 67 - 67
    56+     → 56 - unknown
    63-83   → 63 - 83
    """

    if pd.isna(value):
        return pd.Series({
            "employee_min": None,
            "employee_max": None
        })

    value = str(value).strip()

    # Find numbers
    numbers = re.findall(r"\d+", value)

    if not numbers:
        return pd.Series({
            "employee_min": None,
            "employee_max": None
        })

    # Range such as 63-83
    if "-" in value and len(numbers) >= 2:
        return pd.Series({
            "employee_min": int(numbers[0]),
            "employee_max": int(numbers[1])
        })

    # Plus value such as 56+
    if "+" in value:
        return pd.Series({
            "employee_min": int(numbers[0]),
            "employee_max": None
        })

    # Single value such as 67
    return pd.Series({
        "employee_min": int(numbers[0]),
        "employee_max": int(numbers[0])
    })


# ==========================================
# 3. MAIN DATA CLEANING FUNCTION
# ==========================================

def clean_leads(df):
    """
    Clean and standardize the lead dataset.
    """

    # ------------------------------------------
    # Clean column names
    # ------------------------------------------

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    # ------------------------------------------
    # Remove obvious test/header records
    # ------------------------------------------

    test_ids = [
        "header",
        "asdf",
        "TESTROW"
    ]

    df = df[
        ~df["lead_id"].isin(test_ids)
    ].copy()

    # ------------------------------------------
    # Remove completely empty rows
    # ------------------------------------------

    df = df.dropna(
        how="all"
    )

    # ------------------------------------------
    # Remove rows without a lead ID
    # ------------------------------------------

    df = df[
        df["lead_id"].notna()
    ]

    # ------------------------------------------
    # Remove records with no useful
    # lead information
    # ------------------------------------------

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
    )

    # ------------------------------------------
    # Identify duplicate submissions
    # ------------------------------------------

    df["is_duplicate_submission"] = (
        df["notes"]
        .fillna("")
        .str.lower()
        .str.contains(
            "duplicate submission"
        )
    )

    # Prefer original submissions
    df = df.sort_values(
        by="is_duplicate_submission"
    )

    # Remove duplicate lead IDs
    df = df.drop_duplicates(
        subset="lead_id",
        keep="first"
    )

    # Remove temporary column
    df = df.drop(
        columns=[
            "is_duplicate_submission"
        ]
    )

    # ------------------------------------------
    # Standardize lead IDs
    # ------------------------------------------

    df["lead_id"] = (
        df["lead_id"]
        .astype(str)
        .str.strip()
    )

    df["lead_id"] = df[
        "lead_id"
    ].apply(
        lambda x:
        x
        if x.startswith("L-")
        else f"L-{x}"
    )

    # ------------------------------------------
    # Parse employee counts
    # ------------------------------------------

    employee_data = (
        df["employees"]
        .apply(parse_employees)
    )

    df = pd.concat(
        [
            df,
            employee_data
        ],
        axis=1
    )

    # ------------------------------------------
    # Parse budgets
    # ------------------------------------------

    budget_data = (
        df["monthly_budget"]
        .apply(parse_budget)
    )

    df = pd.concat(
        [
            df,
            budget_data
        ],
        axis=1
    )

    return df


# ==========================================
# 4. TEST THE CLEANING PIPELINE
# ==========================================

if __name__ == "__main__":

    file_path = (
        "Cohort 3 Assessment — "
        "Task 1 Leads (messy).csv"
    )

    # Load raw data
    raw_df = pd.read_csv(
        file_path
    )

    print(
        f"Raw leads: {len(raw_df)}"
    )

    # Clean data
    cleaned_df = clean_leads(
        raw_df
    )

    print(
        f"Clean leads: {len(cleaned_df)}"
    )

    # ------------------------------------------
    # Show columns
    # ------------------------------------------

    print(
        "\nCleaned columns:"
    )

    print(
        cleaned_df.columns.tolist()
    )

    # ------------------------------------------
    # Budget preview
    # ------------------------------------------

    print(
        "\nBudget preview:"
    )

    print(
        cleaned_df[
            [
                "monthly_budget",
                "budget_min",
                "budget_max",
                "budget_status"
            ]
        ].head(10)
    )

    # ------------------------------------------
    # Employee preview
    # ------------------------------------------

    print(
        "\nEmployee preview:"
    )

    print(
        cleaned_df[
            [
                "employees",
                "employee_min",
                "employee_max"
            ]
        ].head(10)
    )
    print("\n--- Sample Lead Notes ---")

    for note in cleaned_df["notes"].sample(
        20,
        random_state=42
    ):
        print("\n-", note)