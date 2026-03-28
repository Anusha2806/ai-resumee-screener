import streamlit as st
import PyPDF2
import pandas as pd
import plotly.express as px
import re

# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="Resume Screening Dashboard", layout="wide")

# ---------- STYLING ----------
st.markdown("""
<style>
.main { background-color: #f8fafc; }
h1, h2, h3 { color: #1f2937; font-weight: 600; }
.block-container { padding-top: 2rem; padding-bottom: 2rem; }
div[data-testid="metric-container"] {
    background-color: white;
    padding: 15px;
    border-radius: 10px;
    border: 1px solid #e5e7eb;
}
</style>
""", unsafe_allow_html=True)

# ---------- HEADER ----------
st.markdown("## Resume Screening Dashboard")
st.caption("Evaluate and compare candidates based on job requirements")
st.markdown("---")

# ---------- INPUT ----------
col1, col2 = st.columns([2, 1])

with col1:
    job_description = st.text_area("Job Description")

with col2:
    st.markdown("### Instructions")
    st.write("1. Paste job description")
    st.write("2. Upload resumes")
    st.write("3. Review insights")

uploaded_files = st.file_uploader(
    "Upload Resumes (PDF)",
    type=["pdf"],
    accept_multiple_files=True
)

# ---------- SKILLS ----------
skills = [
    "python", "java", "sql",
    "machine learning", "communication",
    "data analysis", "excel"
]

# ---------- PROCESS ----------
if uploaded_files and job_description:

    results = []

    # Clean job description
    job_clean = re.sub(r'[^a-zA-Z0-9 ]', ' ', job_description.lower())
    job_skills = [s for s in skills if s in job_clean]

    for file in uploaded_files:
        reader = PyPDF2.PdfReader(file)
        text = ""

        for page in reader.pages:
            content = page.extract_text()
            if content:
                text += content

        # ---------- CLEAN TEXT ----------
        text_clean = re.sub(r'[^a-zA-Z0-9 ]', ' ', text.lower())

        # ---------- SKILL DETECTION ----------
        found_skills = []

        for skill in skills:
            if any(word in text_clean for word in skill.split()):
                found_skills.append(skill)

        # ---------- IMPROVED SCORING ----------
        score = 0

        for skill in job_skills:
            score += text_clean.count(skill)

        if len(job_skills) > 0:
            score = score / (len(job_skills) * 2)
        else:
            score = 0

        # ---------- SKILL GAP ----------
        missing_skills = list(set(job_skills) - set(found_skills))

        # ---------- SUMMARY ----------
        sentences = text.split(".")
        summary = ". ".join(sentences[:2]).strip() + "."

        results.append({
            "Candidate": file.name,
            "Match Score (%)": round(score * 100, 2),
            "Skills Found": ", ".join(found_skills) if found_skills else "No relevant skills detected",
            "Missing Skills": ", ".join(missing_skills) if missing_skills else "None",
            "Summary": summary
        })

    df = pd.DataFrame(results)

    # Sort by score
    df = df.sort_values(by="Match Score (%)", ascending=False)

    # ---------- DISPLAY ----------
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Candidate Ranking")
        st.dataframe(df, use_container_width=True)

    with col2:
        st.subheader("Top Candidate(s)")

        max_score = df["Match Score (%)"].max()
        top_candidates = df[df["Match Score (%)"] == max_score]

        for _, row in top_candidates.iterrows():
            st.metric("Match Score", f"{row['Match Score (%)']}%")
            st.write(row["Candidate"])

    st.markdown("---")

    # ---------- DOWNLOAD ----------
    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Report",
        data=csv,
        file_name="resume_analysis.csv",
        mime="text/csv"
    )

    # ---------- BAR CHART ----------
    st.subheader("Score Comparison")

    fig = px.bar(
        df,
        x="Candidate",
        y="Match Score (%)",
        text="Match Score (%)",
        color="Match Score (%)",
        color_continuous_scale="Blues"
    )

    fig.update_traces(marker_line_width=0)

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#e5e7eb")
    )

    st.plotly_chart(fig, use_container_width=True)

    # ---------- SKILL DISTRIBUTION ----------
    all_skills = []

    for s in df["Skills Found"]:
        if s != "No relevant skills detected":
            all_skills.extend(s.split(", "))

    if all_skills:
        skill_df = pd.DataFrame({"Skill": all_skills})

        skill_count = skill_df["Skill"].value_counts().reset_index()
        skill_count.columns = ["Skill", "Count"]

        st.subheader("Skill Distribution")

        fig2 = px.pie(
            skill_count,
            names="Skill",
            values="Count",
            hole=0.4
        )

        st.plotly_chart(fig2, use_container_width=True)

    # ---------- DETAILS ----------
    st.subheader("Candidate Details")

    for _, row in df.iterrows():
        with st.expander(row["Candidate"]):

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Match Score", f"{row['Match Score (%)']}%")
                st.write("Skills Found")
                st.success(row["Skills Found"])

            with col2:
                st.write("Missing Skills")

                if row["Missing Skills"] != "None":
                    st.warning(row["Missing Skills"])
                else:
                    st.success("No missing skills")

            st.write("Summary")
            st.info(row["Summary"])