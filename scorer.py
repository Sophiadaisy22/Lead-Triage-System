import pandas as pd

from data_cleaner import clean_leads


# ==========================================
# SCORING CONFIGURATION
# ==========================================

TITLE_SCORES = {
    "ceo": 10,
    "founder": 10,
    "owner": 10,
    "coo": 10,
    "managing director": 10,
    "managing partner": 10,
    "vp ops": 8,
    "vp growth": 8,
    "head of ops": 8,
    "head of growth": 8,
    "head of revops": 8,
    "director of ops": 8,
    "cto": 8,
    "partner": 7,
}

LOW_FIT_TITLES = {
    "student",
    "freelancer",
    "developer",
    "recruiter",
}


# ==========================================
# HELPER FUNCTION
# ==========================================

def contains_any(text, phrases):
    """
    Check whether text contains any phrase.
    """

    text = str(text).lower()

    return any(
        phrase in text
        for phrase in phrases
    )


# ==========================================
# LEAD SCORING
# ==========================================

def score_lead(row):
    """
    Score a single lead from 0–100.

    The score considers:
    - Intent and urgency
    - Commercial readiness
    - Decision authority
    - Customer fit
    - Disqualification signals
    """

    notes = str(row["notes"]).lower()
    title = str(row["title"]).lower()

    score = 0
    reasons = []

    hard_disqualify = False

    # ==========================================
    # SIGNAL DEFINITIONS
    # ==========================================

    urgency_phrases = [
        "urgent",
        "urgently",
        "asap",
        "immediately",
        "this week",
        "this month",
        "next week",
        "before next month",
        "priority",
        "decision this month",
        "decision in about a month",
        "ready to pilot",
        "keen to move fast",
        "wants to move in",
        "want to start",
        "wants to start",
    ]

    automation_phrases = [
        "want it automated",
        "want this automated",
        "automating",
        "automate",
        "automation",
        "automated",
    ]

    comparison_phrases = [
        "comparing",
        "comparing a few options",
        "looking at options",
        "evaluating options",
    ]

    budget_ready_phrases = [
        "budget approved",
        "budget is approved",
        "budget confirmed",
        "have budget",
        "budget ready",
        "allocated budget",
    ]

    price_sensitive_phrases = [
        "price sensitive",
        "can't afford",
        "cannot afford",
        "can't really pay",
        "limited budget",
        "too expensive",
        "tiny budget",
    ]

    decision_phrases = [
        "i make the call",
        "decision is mine",
        "i decide",
        "i'm the decision maker",
        "im the decision maker",
        "my decision",
    ]

    disqualify_phrases = [
        "not looking to buy",
        "looking for a job",
        "looking for employment",
        "student project",
        "university project",
        "qa test",
        "test entry",
        "test test",
    ]

    # ==========================================
    # 1. HARD DISQUALIFICATION
    # ==========================================

    if contains_any(
        notes,
        disqualify_phrases
    ):
        hard_disqualify = True

        reasons.append(
            "Strong disqualification signal"
        )

    # ==========================================
    # 2. INTENT & URGENCY — 30 POINTS
    # ==========================================

    intent_score = 0

    # Urgency / timeline
    if contains_any(
        notes,
        urgency_phrases
    ):
        intent_score += 15

        reasons.append(
            "Urgent or near-term timeline"
        )

    # Clear automation need
    if contains_any(
        notes,
        automation_phrases
    ):
        intent_score += 10

        reasons.append(
            "Clear automation need"
        )

    # Comparing solutions
    if contains_any(
        notes,
        comparison_phrases
    ):
        intent_score += 5

        reasons.append(
            "Comparing solutions"
        )

    intent_score = min(
        intent_score,
        30
    )

    score += intent_score

    # ==========================================
    # 3. COMMERCIAL READINESS — 30 POINTS
    # ==========================================

    commercial_score = 0

    budget_status = row["budget_status"]

    # Stated budget
    if budget_status == "stated":

        if (
            pd.notna(row["budget_min"])
            and row["budget_min"] >= 5000
        ):
            commercial_score += 10

            reasons.append(
                "Stated budget of $5k+"
            )

        elif (
            pd.notna(row["budget_min"])
            and row["budget_min"] > 0
        ):
            commercial_score += 5

            reasons.append(
                "Has a stated budget"
            )

    # Budget range
    elif budget_status == "range":

        if (
            pd.notna(row["budget_max"])
            and row["budget_max"] >= 5000
        ):
            commercial_score += 10

            reasons.append(
                "Budget range reaches $5k+"
            )

    # No budget
    elif budget_status == "no_budget":

        commercial_score -= 15

        reasons.append(
            "No budget stated"
        )

    # Budget approved in notes
    if contains_any(
        notes,
        budget_ready_phrases
    ):
        commercial_score += 20

        reasons.append(
            "Budget approved/confirmed"
        )

    # Price sensitivity
    if contains_any(
        notes,
        price_sensitive_phrases
    ):
        commercial_score -= 5

        reasons.append(
            "Price sensitivity"
        )

    commercial_score = max(
        0,
        min(
            commercial_score,
            30
        )
    )

    score += commercial_score

    # ==========================================
    # 4. DECISION AUTHORITY — 20 POINTS
    # ==========================================

    authority_score = 0

    # Explicit decision authority
    if contains_any(
        notes,
        decision_phrases
    ):
        authority_score = 20

        reasons.append(
            "Explicit decision authority"
        )

    else:

        # Senior title as secondary authority signal
        for title_name, title_points in TITLE_SCORES.items():

            if title_name in title:

                authority_score = title_points

                reasons.append(
                    "Senior decision-making title: "
                    + str(row["title"])
                )

                break

    authority_score = min(
        authority_score,
        20
    )

    score += authority_score

    # ==========================================
    # 5. CUSTOMER FIT — 20 POINTS
    # ==========================================

    fit_score = 0

    company = str(
        row["company"]
    ).lower()

    fit_phrases = [
        "agency",
        "marketing",
        "sales",
        "operations",
        "lead",
        "crm",
        "revenue",
        "growth",
        "prospect",
        "inbound",
    ]

    combined_text = (
        notes
        + " "
        + company
    )

    if contains_any(
        combined_text,
        fit_phrases
    ):
        fit_score += 10

        reasons.append(
            "Relevant business/automation use case"
        )

    # Company size
    employee_min = row["employee_min"]

    if pd.notna(employee_min):

        if employee_min >= 20:

            fit_score += 10

            reasons.append(
                "Established company size"
            )

        elif employee_min >= 10:

            fit_score += 7

        elif employee_min >= 5:

            fit_score += 4

    # Lower-fit titles
    if contains_any(
        title,
        LOW_FIT_TITLES
    ):

        fit_score -= 5

        reasons.append(
            "Lower customer-fit role"
        )

    fit_score = max(
        0,
        min(
            fit_score,
            20
        )
    )

    score += fit_score

    # ==========================================
    # FINAL SCORE
    # ==========================================

    score = max(
        0,
        min(
            round(score),
            100
        )
    )

    # ==========================================
    # NURTURE EXCEPTION
    # ==========================================

    nurture_exception = False

    has_automation_need = contains_any(
        notes,
        automation_phrases
    )

    has_timeline = contains_any(
        notes,
        urgency_phrases
    )

    has_senior_role = any(
        title_name in title
        for title_name in TITLE_SCORES
    )

    # A legitimate automation prospect with
    # a meaningful timeline or senior role should
    # not automatically be discarded simply
    # because budget information is missing.
    if (
        score < 30
        and not hard_disqualify
        and has_automation_need
        and (
            has_timeline
            or has_senior_role
        )
    ):

        nurture_exception = True

    # ==========================================
    # RECOMMENDATION
    # ==========================================

    if hard_disqualify:

        recommendation = "Disqualify"

        score = 0

    elif score >= 70:

        recommendation = "Contact Now"

    elif score >= 30:

        recommendation = "Nurture"

    elif nurture_exception:

        recommendation = "Nurture"

    else:

        recommendation = "Disqualify"

    # ==========================================
    # RETURN RESULT
    # ==========================================

    return pd.Series({
        "lead_score": score,
        "recommendation": recommendation,
        "qualification_reasons": "; ".join(
            reasons
        ),
    })


# ==========================================
# RUN SCORING
# ==========================================

if __name__ == "__main__":

    file_path = (
        "Cohort 3 Assessment — "
        "Task 1 Leads (messy).csv"
    )

    # ------------------------------------------
    # Load raw data
    # ------------------------------------------

    raw_df = pd.read_csv(
        file_path
    )

    print(
        f"Raw leads: {len(raw_df)}"
    )

    # ------------------------------------------
    # Clean data
    # ------------------------------------------

    df = clean_leads(
        raw_df
    )

    print(
        f"Clean leads: {len(df)}"
    )

    # ------------------------------------------
    # Score every lead
    # ------------------------------------------

    scores = df.apply(
        score_lead,
        axis=1
    )

    df = pd.concat(
        [
            df,
            scores
        ],
        axis=1
    )

    # ------------------------------------------
    # Sort by score
    # ------------------------------------------

    df = df.sort_values(
        by="lead_score",
        ascending=False
    )

    # ==========================================
    # RECOMMENDATION SUMMARY
    # ==========================================

    print(
        "\n--- RECOMMENDATION SUMMARY ---"
    )

    print(
        df[
            "recommendation"
        ].value_counts()
    )

    # ==========================================
    # SCORE SUMMARY
    # ==========================================

    print(
        "\n--- SCORE SUMMARY ---"
    )

    print(
        df[
            "lead_score"
        ].describe()
    )

    # ==========================================
    # TOP 20 LEADS
    # ==========================================

    print(
        "\n--- TOP 20 LEADS ---"
    )

    print(
        df[
            [
                "lead_id",
                "name",
                "company",
                "title",
                "lead_score",
                "recommendation",
            ]
        ]
        .head(20)
        .to_string(
            index=False
        )
    )

    # ==========================================
    # TOP 10 CONTACT-NOW LEADS
    # ==========================================

    print(
        "\n--- TOP CONTACT-NOW LEADS ---"
    )

    contact_now = df[
        df["recommendation"]
        == "Contact Now"
    ].head(10)

    for _, lead in contact_now.iterrows():

        print(
            "\n"
            + "=" * 70
        )

        print(
            f"Lead: {lead['lead_id']}"
        )

        print(
            f"Company: {lead['company']}"
        )

        print(
            f"Title: {lead['title']}"
        )

        print(
            f"Score: {lead['lead_score']}"
        )

        print(
            f"Budget: {lead['monthly_budget']}"
        )

        print(
            f"Employees: {lead['employees']}"
        )

        print(
            f"Notes: {lead['notes']}"
        )

        print(
            f"Reasons: "
            f"{lead['qualification_reasons']}"
        )

    # ==========================================
    # SAMPLE NURTURE LEADS
    # ==========================================

    print(
        "\n--- SAMPLE NURTURE LEADS ---"
    )

    nurture_leads = df[
        df["recommendation"]
        == "Nurture"
    ].head(10)

    for _, lead in nurture_leads.iterrows():

        print(
            "\n"
            + "=" * 70
        )

        print(
            f"Lead: {lead['lead_id']}"
        )

        print(
            f"Company: {lead['company']}"
        )

        print(
            f"Title: {lead['title']}"
        )

        print(
            f"Score: {lead['lead_score']}"
        )

        print(
            f"Recommendation: "
            f"{lead['recommendation']}"
        )

        print(
            f"Budget: {lead['monthly_budget']}"
        )

        print(
            f"Employees: {lead['employees']}"
        )

        print(
            f"Notes: {lead['notes']}"
        )

        print(
            f"Reasons: "
            f"{lead['qualification_reasons']}"
        )

    # ==========================================
    # SAMPLE DISQUALIFIED LEADS
    # ==========================================

    print(
        "\n--- SAMPLE DISQUALIFIED LEADS ---"
    )

    disqualified_leads = df[
        df["recommendation"]
        == "Disqualify"
    ].head(10)

    for _, lead in disqualified_leads.iterrows():

        print(
            "\n"
            + "=" * 70
        )

        print(
            f"Lead: {lead['lead_id']}"
        )

        print(
            f"Company: {lead['company']}"
        )

        print(
            f"Title: {lead['title']}"
        )

        print(
            f"Score: {lead['lead_score']}"
        )

        print(
            f"Recommendation: "
            f"{lead['recommendation']}"
        )

        print(
            f"Budget: {lead['monthly_budget']}"
        )

        print(
            f"Employees: {lead['employees']}"
        )

        print(
            f"Notes: {lead['notes']}"
        )

        print(
            f"Reasons: "
            f"{lead['qualification_reasons']}"
        )

    # ==========================================
    # SAVE RESULTS
    # ==========================================

    output_file = "qualified_leads.csv"

    df.to_csv(
        output_file,
        index=False
    )

    print(
        f"\nResults saved to: "
        f"{output_file}"
    )