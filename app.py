

import streamlit as st
import pandas as pd

from data_cleaner import clean_leads
from scorer import score_lead





import streamlit as st
import pandas as pd

from data_cleaner import clean_leads
from scorer import score_lead


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Lead Triage System",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown(
    """
    <style>

    .stApp {
        background-color: #F5F7FB;
    }

    .main {
        padding-top: 1rem;
    }

    /* KPI cards */
    .kpi-card {
        background: #FFFFFF;
        padding: 1.25rem;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        min-height: 125px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }

    .kpi-label {
        font-size: 0.78rem;
        font-weight: 650;
        color: #64748B;
        margin-bottom: 0.45rem;
    }

    .kpi-value {
        font-size: 2rem;
        font-weight: 750;
        color: #172033;
    }

    .kpi-description {
        font-size: 0.75rem;
        color: #94A3B8;
        margin-top: 0.3rem;
    }

    /* Section headings */
    .section-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #172033;
        margin-top: 1.7rem;
        margin-bottom: 0.8rem;
    }

    /* Hide Streamlit menu/footer */
    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# HEADER
# =========================================================

st.title("🎯 Lead Triage System")

st.caption(
    "Automatically clean, qualify, score and prioritise inbound leads."
)


# =========================================================
# MAIN UPLOAD AREA
# =========================================================

st.subheader("📂 Upload your lead export")

st.write(
    "Upload a CSV file and the system will automatically "
    "clean, analyse, score and prioritise your leads."
)

uploaded_file = st.file_uploader(
    "Choose a CSV file",
    type=["csv"],
    help="Upload your lead export in CSV format."
)


# =========================================================
# EMPTY STATE
# =========================================================

if uploaded_file is None:

    st.info(
        "Upload a lead CSV above to begin the qualification process."
    )

    st.markdown(
        """
        ### How it works

        **1. Clean**  
        Remove duplicates, test records and invalid rows.

        **2. Standardise**  
        Normalise budgets and employee counts.

        **3. Analyse**  
        Detect intent, urgency, budget and decision signals.

        **4. Score**  
        Generate a qualification score from 0–100.

        **5. Prioritise**  
        Recommend **Contact Now**, **Nurture**, or **Disqualify**.
        """
    )

    st.stop()


# =========================================================
# LOAD DATA
# =========================================================

try:

    raw_df = pd.read_csv(uploaded_file)

except Exception as e:

    st.error(f"Unable to read the CSV: {e}")

    st.stop()


# =========================================================
# PROCESS DATA
# =========================================================

with st.spinner("Cleaning and qualifying leads..."):

    cleaned_df = clean_leads(raw_df)

    scores = cleaned_df.apply(
        score_lead,
        axis=1
    )

    df = pd.concat(
        [cleaned_df, scores],
        axis=1
    )

    df = df.sort_values(
        by="lead_score",
        ascending=False
    )


# =========================================================
# SUCCESS MESSAGE
# =========================================================

st.success(
    f"Successfully processed {len(raw_df)} leads → "
    f"{len(df)} usable leads."
)


# =========================================================
# KPI CALCULATIONS
# =========================================================

total_leads = len(df)

contact_now = len(
    df[df["recommendation"] == "Contact Now"]
)

nurture = len(
    df[df["recommendation"] == "Nurture"]
)

disqualified = len(
    df[df["recommendation"] == "Disqualify"]
)


# =========================================================
# OVERVIEW
# =========================================================

st.markdown(
    '<div class="section-title">Overview</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4 = st.columns(4)


with col1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">TOTAL LEADS</div>
            <div class="kpi-value">{total_leads}</div>
            <div class="kpi-description">
                Usable leads after cleaning
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


with col2:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">🔥 CONTACT NOW</div>
            <div class="kpi-value">{contact_now}</div>
            <div class="kpi-description">
                Highest-priority opportunities
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


with col3:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">🟡 NURTURE</div>
            <div class="kpi-value">{nurture}</div>
            <div class="kpi-description">
                Potential future opportunities
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


with col4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">🔴 DISQUALIFIED</div>
            <div class="kpi-value">{disqualified}</div>
            <div class="kpi-description">
                Low-fit or unsuitable leads
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# LEAD PIPELINE
# =========================================================

st.markdown(
    '<div class="section-title">Lead Pipeline</div>',
    unsafe_allow_html=True
)


# =========================================================
# FILTERS
# =========================================================

filter_col1, filter_col2, filter_col3 = st.columns(
    [1, 1.5, 1]
)


with filter_col1:

    recommendation_filter = st.selectbox(
        "Recommendation",
        [
            "All",
            "Contact Now",
            "Nurture",
            "Disqualify"
        ]
    )


with filter_col2:

    search = st.text_input(
        "Search leads",
        placeholder="Search by name or company..."
    )


with filter_col3:

    min_score = st.slider(
        "Minimum score",
        min_value=0,
        max_value=100,
        value=0
    )


# =========================================================
# APPLY FILTERS
# =========================================================

filtered_df = df.copy()


if recommendation_filter != "All":

    filtered_df = filtered_df[
        filtered_df["recommendation"] == recommendation_filter
    ]


if search:

    search_value = search.lower()

    name_match = (
        filtered_df["name"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.contains(search_value, na=False)
    )

    company_match = (
        filtered_df["company"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.contains(search_value, na=False)
    )

    filtered_df = filtered_df[
        name_match | company_match
    ]


filtered_df = filtered_df[
    filtered_df["lead_score"] >= min_score
]


st.caption(
    f"Showing {len(filtered_df)} of {len(df)} leads"
)


# =========================================================
# LEAD TABLE
# =========================================================

display_columns = [
    "lead_id",
    "name",
    "company",
    "title",
    "lead_score",
    "recommendation",
    "monthly_budget"
]


st.dataframe(
    filtered_df[display_columns],
    use_container_width=True,
    hide_index=True,
    column_config={

        "lead_id": st.column_config.TextColumn(
            "Lead ID"
        ),

        "name": st.column_config.TextColumn(
            "Name"
        ),

        "company": st.column_config.TextColumn(
            "Company"
        ),

        "title": st.column_config.TextColumn(
            "Title"
        ),

        "lead_score": st.column_config.ProgressColumn(
            "Score",
            min_value=0,
            max_value=100,
            format="%d"
        ),

        "recommendation": st.column_config.TextColumn(
            "Recommendation"
        ),

        "monthly_budget": st.column_config.TextColumn(
            "Budget"
        )
    }
)


# =========================================================
# LEAD DETAILS
# =========================================================

st.markdown(
    '<div class="section-title">Lead Details</div>',
    unsafe_allow_html=True
)


if len(filtered_df) > 0:

    selected_lead_id = st.selectbox(
        "Select a lead to inspect",
        filtered_df["lead_id"].tolist()
    )

    selected = filtered_df[
        filtered_df["lead_id"] == selected_lead_id
    ].iloc[0]

    detail_col1, detail_col2 = st.columns([1, 2])


    with detail_col1:

        st.metric(
            "Lead Score",
            int(selected["lead_score"])
        )

        st.write("**Recommendation**")

        recommendation = selected["recommendation"]


        if recommendation == "Contact Now":

            st.success("🔥 Contact Now")


        elif recommendation == "Nurture":

            st.warning("🟡 Nurture")


        else:

            st.error("🔴 Disqualify")


        st.write(
            f"**Company:** {selected['company']}"
        )

        st.write(
            f"**Title:** {selected['title']}"
        )

        st.write(
            f"**Budget:** {selected['monthly_budget']}"
        )
        employee_min = selected["employee_min"]
        employee_max = selected["employee_max"]

        if pd.isna(employee_min):
            employee_display = "Unknown"
        elif pd.isna(employee_max):
            employee_display = f"{int(employee_min)}+"
        elif employee_min == employee_max:
            employee_display = str(int(employee_min))
        else:
            employee_display = (
                f"{int(employee_min)}–{int(employee_max)}"
            )

        st.write(
            f"**Employees:** {employee_display}"
        )
        


    with detail_col2:

        st.write(
            "**Why was this recommendation made?**"
        )

        reasons = str(
            selected["qualification_reasons"]
        )


        if reasons:

            for reason in reasons.split("; "):

                st.write(
                    f"✓ {reason}"
                )


        st.write("**Conversation Notes**")

        st.info(
            str(selected["notes"])
        )


else:

    st.warning(
        "No leads match the selected filters."
    )


# =========================================================
# EXPORT
# =========================================================

st.markdown(
    '<div class="section-title">Export Results</div>',
    unsafe_allow_html=True
)

download_df = filtered_df.copy()

csv = download_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="⬇️ Download Filtered Leads",
    data=csv,
    file_name="qualified_leads.csv",
    mime="text/csv"
)


# =========================================================
# METHODOLOGY
# =========================================================

with st.expander(
    "ℹ️ How the qualification system works"
):

    st.write(
        """
        ### Qualification Framework

        Each lead is evaluated using information from the
        lead record and previous conversation notes.

        **Intent & Urgency**
        - Automation need
        - Near-term timeline
        - Active comparison of solutions

        **Commercial Readiness**
        - Stated budget
        - Budget approval
        - Price sensitivity

        **Decision Authority**
        - Explicit decision-making authority
        - Seniority of the lead's role

        **Customer Fit**
        - Relevant business/use case
        - Company size
        - Role fit

        ### Recommendations

        🔥 **Contact Now**

        High-priority opportunities showing strong buying
        intent, commercial readiness and/or decision authority.

        🟡 **Nurture**

        Potential opportunities that may need more information,
        timing or internal alignment before direct outreach.

        🔴 **Disqualify**

        Leads that show strong signs of being unsuitable,
        non-buying, test records or otherwise poor-fit prospects.
        """
    )


# =========================================================
# FOOTER
# =========================================================

st.markdown(
    """
    <div style="
        text-align:center;
        color:#94A3B8;
        font-size:0.75rem;
        padding:2rem 0 1rem 0;
    ">
        Lead Triage System • AI Automation Assessment
    </div>
    """,
    unsafe_allow_html=True
)
