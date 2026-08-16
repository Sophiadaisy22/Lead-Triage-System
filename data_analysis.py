import pandas as pd


# -----------------------------
# 1. Load data
# -----------------------------

file_path = "Cohort 3 Assessment — Task 1 Leads (messy).csv"

df = pd.read_csv(file_path)

print(f"Raw leads: {len(df)}")


# -----------------------------
# 2. Clean column names
# -----------------------------

df.columns = (
    df.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
)


# -----------------------------
# 3. Remove obvious test rows
# -----------------------------

test_ids = ["header", "asdf", "TESTROW"]

df = df[~df["lead_id"].isin(test_ids)]


# -----------------------------
# 4. Remove completely empty rows
# -----------------------------

df = df.dropna(how="all")


# -----------------------------
# 5. Remove rows without a lead ID
# -----------------------------

df = df[df["lead_id"].notna()]


# -----------------------------
# 6. Remove leads with no
#    usable information
# -----------------------------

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


# -----------------------------
# 7. Remove duplicate submissions
# -----------------------------

# Prefer original submissions over rows marked as duplicates

df["is_duplicate_submission"] = (
    df["notes"]
    .fillna("")
    .str.lower()
    .str.contains("duplicate submission")
)

df = df.sort_values(
    by="is_duplicate_submission"
)

df = df.drop_duplicates(
    subset="lead_id",
    keep="first"
)

df = df.drop(
    columns=["is_duplicate_submission"]
)


# -----------------------------
# 8. Standardize lead IDs
# -----------------------------

df["lead_id"] = (
    df["lead_id"]
    .astype(str)
    .str.strip()
)

df["lead_id"] = df["lead_id"].apply(
    lambda x: x if x.startswith("L-") else f"L-{x}"
)


# -----------------------------
# 9. Show results
# -----------------------------

print(f"Clean leads: {len(df)}")

print("\nRemaining missing values:")
print(df.isna().sum())

print("\nFirst 5 cleaned leads:")
print(df.head())

print("\n--- All Budget Formats ---")

print(
    df["monthly_budget"]
    .dropna()
    .value_counts()
    .to_string()
)