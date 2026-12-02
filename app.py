
import streamlit as st
import pymupdf
import json
import re
import html
from google import genai

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="TalentIQ | AI Resume Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. CUSTOM DESIGN / CSS
# ==================================================

# ==================================================
# 2. CUSTOM DESIGN / CSS
# ==================================================

st.markdown("""
<style>

/* Main application background */
.stApp {
    background-color: #f4f6fc !important;
    color: #1e293b !important;
}

/* Main content area */
section[data-testid="stMain"] {
    background-color: #f4f6fc !important;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}

/* Force readable text throughout main area */
.stApp,
.stApp p,
.stApp span,
.stApp label,
.stApp li,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stMarkdown,
[data-testid="stMarkdownContainer"] {
    color: #1e293b;
}

/* Main headings */
.hero-title {
    font-size: 38px;
    font-weight: 800;
    color: #172554 !important;
    letter-spacing: -1px;
}

.hero-subtitle {
    color: #64748b !important;
    font-size: 16px;
    margin-bottom: 25px;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #172554 !important;
}

section[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

/* Cards */
.custom-card {
    background-color: #ffffff !important;
    border: 1px solid #dbe3f0;
    border-radius: 16px;
    padding: 22px;
    margin-bottom: 15px;
    box-shadow: 0 3px 12px rgba(15,23,42,0.05);
}

.card-label {
    color: #64748b !important;
    font-size: 13px;
    font-weight: 600;
    text-transform: uppercase;
}

.card-value {
    color: #172554 !important;
    font-size: 28px;
    font-weight: 800;
}

/* Section headings */
.section-heading {
    font-size: 23px;
    font-weight: 750;
    color: #172554 !important;
    margin-top: 15px;
    margin-bottom: 15px;
}

/* Input labels */
.stTextArea label,
.stFileUploader label,
.stTextInput label {
    color: #1e293b !important;
    font-weight: 600;
}

/* Text area */
.stTextArea textarea {
    background-color: #ffffff !important;
    color: #1e293b !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 12px !important;
}

.stTextArea textarea::placeholder {
    color: #94a3b8 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background-color: #ffffff !important;
    border-radius: 12px;
    color: #1e293b !important;
}

/* Buttons */
.stButton > button {
    background-color: #4f46e5 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px;
    font-weight: 650;
    min-height: 45px;
}

.stButton > button p {
    color: #ffffff !important;
}

.stButton > button:hover {
    background-color: #4338ca !important;
}

/* Download button */
.stDownloadButton > button {
    background-color: #172554 !important;
    color: #ffffff !important;
    border-radius: 10px;
}

.stDownloadButton > button p {
    color: #ffffff !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #334155 !important;
    font-weight: 650;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #4f46e5 !important;
}

/* Metrics */
[data-testid="stMetricValue"] {
    color: #172554 !important;
}

[data-testid="stMetricLabel"] {
    color: #64748b !important;
}

/* Footer */
.footer {
    text-align: center;
    color: #64748b !important;
    font-size: 12px;
    padding: 25px 0;
}

</style>
""", unsafe_allow_html=True)



# ==================================================
# 3. SESSION STATE
# ==================================================

if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

if "resume_name" not in st.session_state:
    st.session_state.resume_name = None


# ==================================================
# 4. GEMINI CONNECTION
# ==================================================

try:
    api_key = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

except Exception:
    st.error(
        "Gemini API key not configured. "
        "Check your .streamlit/secrets.toml file."
    )
    st.stop()


# ==================================================
# 5. SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("# ✨ TalentIQ")

    st.caption("AI-powered career assistant")

    st.divider()

    st.markdown("### NAVIGATION")

    page = st.radio(
        "Choose a section",
        [
            "🏠 Home",
            "📊 Resume Analysis",
            "ℹ️ About Project"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### HOW IT WORKS")

    st.markdown("""
    **01** Upload your resume

    **02** Add a job description

    **03** Let AI analyze your profile

    **04** Review your results
    """)

    st.divider()

    st.caption("Powered by Google Gemini AI")

    st.caption("Built with Python + Streamlit")


# ==================================================
# 6. PDF TEXT EXTRACTION
# ==================================================

def extract_resume_text(uploaded_file):

    pdf_bytes = uploaded_file.getvalue()

    document = pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    text_parts = []

    for page in document:
        text_parts.append(page.get_text())

    page_count = len(document)

    document.close()

    return "\n".join(text_parts).strip(), page_count


# ==================================================
# 7. CLEAN JSON RESPONSE
# ==================================================

def clean_json_response(response_text):

    response_text = response_text.strip()

    response_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text,
        flags=re.IGNORECASE
    )

    start = response_text.find("{")
    end = response_text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Invalid AI response.")

    return json.loads(response_text[start:end + 1])


# ==================================================
# 8. GEMINI AI ANALYSIS
# ==================================================

def analyze_resume(resume_text, job_description):

    resume_text = resume_text[:12000]
    job_description = job_description[:6000]

    prompt = f"""
You are an expert technical recruiter.

Compare this resume against the job description.

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}

Return ONLY valid JSON.

Use this structure:

{{
    "match_score": 75,
    "summary": "Brief candidate analysis.",
    "matching_skills": ["Python", "SQL"],
    "missing_skills": ["Docker", "AWS"],
    "strengths": ["Good programming foundation"],
    "improvements": ["Add practical projects"],
    "rewritten_bullet_points": [
        "Developed a Python application..."
    ]
}}

Rules:
1. Score must be an integer between 0 and 100.
2. Use only evidence from the resume.
3. Never invent qualifications.
4. Keep the summary concise.
5. Maximum 5 items per list.
6. Missing skills mean not found in the resume,
   not necessarily that the candidate lacks them.
7. Return valid JSON only.
"""

    stream = client.interactions.create(
        model="gemini-3.8-flash",
        input=prompt,
        stream=True
    )

    response_text = ""

    status = st.status(
        "Connecting to Gemini AI...",
        expanded=True
    )

    progress = st.empty()

    try:

        for event in stream:

            if event.event_type == "step.delta":

                if getattr(event.delta, "type", None) == "text":

                    chunk = event.delta.text

                    if chunk:

                        response_text += chunk

                        progress.caption(
                            f"Generating analysis... "
                            f"{len(response_text)} characters received"
                        )

                        status.update(
                            label="AI is analyzing your resume...",
                            state="running"
                        )

        if not response_text.strip():
            raise ValueError("Empty response from Gemini.")

        status.update(
            label="Analysis completed!",
            state="complete",
            expanded=False
        )

        progress.empty()

        return clean_json_response(response_text)

    except Exception as e:

        status.update(
            label="Analysis failed",
            state="error"
        )

        raise RuntimeError(str(e)) from e


# ==================================================
# 9. REUSABLE DISPLAY FUNCTIONS
# ==================================================

def show_skill_card(skill, color):

    safe_skill = html.escape(str(skill))

    st.markdown(
        f"""
        <div style="
            background:{color};
            padding:10px 14px;
            border-radius:9px;
            margin-bottom:9px;
            color:#263449;
            font-weight:600;
            border:1px solid #e5e7eb;
        ">
            {safe_skill}
        </div>
        """,
        unsafe_allow_html=True
    )


def show_result_card(title, content):

    st.markdown(
        f"""
        <div class="custom-card">
            <div class="card-label">{html.escape(str(title))}</div>
            <div style="
                color:#334155;
                font-size:15px;
                margin-top:12px;
                line-height:1.7;
            ">
                {html.escape(str(content))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# 10. HOME PAGE
# ==================================================

if page == "🏠 Home":

    st.markdown(
        '<div class="hero-title">Your Career, '
        'Powered by AI. ✨</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="hero-subtitle">'
        'Discover how well your resume matches your dream job. '
        'Get intelligent feedback and improve your chances.'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        show_result_card(
            "01 | Upload",
            "Upload your existing resume in PDF format."
        )

    with col2:
        show_result_card(
            "02 | Analyze",
            "Compare your skills and experience with job requirements."
        )

    with col3:
        show_result_card(
            "03 | Improve",
            "Get personalized recommendations to improve your resume."
        )

    st.markdown(
        '<div class="section-heading">Why use TalentIQ?</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **🎯 Smart Resume Matching**

        Understand how closely your resume aligns with a job role.

        **🧠 Skill Gap Identification**

        Discover important skills not found in your resume.
        """)

    with col2:
        st.markdown("""
        **📈 Personalized Recommendations**

        Receive suggestions to strengthen your profile.

        **✨ Resume Enhancement**

        Generate improved versions of your resume bullet points.
        """)

    st.info(
        "Ready to get started? Select Resume Analysis "
        "from the sidebar."
    )


# ==================================================
# 11. RESUME ANALYSIS PAGE
# ==================================================

elif page == "📊 Resume Analysis":

    st.markdown(
        '<div class="hero-title">Resume Analysis</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="hero-subtitle">'
        'Upload your resume and enter the job description '
        'to receive your personalized AI report.'
        '</div>',
        unsafe_allow_html=True
    )

    # Upload and job description

    col1, col2 = st.columns([1, 1.2])

    with col1:

        st.markdown("### 📄 Your Resume")

        uploaded_file = st.file_uploader(
            "Upload a PDF resume",
            type=["pdf"],
            help="Maximum file size: 5 MB"
        )

        if uploaded_file:

            st.markdown(
                f"""
                <div class="custom-card">
                    <b>📎 {html.escape(uploaded_file.name)}</b>
                    <br><br>
                    <span style="color:#64748b;">
                    {uploaded_file.size / 1024:.1f} KB
                    </span>
                    <br>
                    <span style="color:#16a34a;">
                    ✓ File selected
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

    with col2:

        st.markdown("### 💼 Job Description")

        job_description = st.text_area(
            "Paste the job description",
            height=220,
            placeholder=(
                "Paste the complete job description here...\n\n"
                "Example:\n"
                "We are looking for a Python Developer Intern "
                "with knowledge of Python, SQL, Git and APIs."
            )
        )

        st.caption(
            f"{len(job_description)} characters entered"
        )

    st.markdown("")

    st.markdown(
        """
        <div style="
            background:#eef2ff;
            border:1px solid #c7d2fe;
            padding:13px;
            border-radius:10px;
            color:#3730a3;
            font-size:13px;
        ">
        🔒 <b>Privacy notice:</b> Your uploaded resume is sent
        to the AI service for analysis. Avoid uploading
        sensitive personal information.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("")

    analyze_button = st.button(
        "🚀 Analyze My Resume",
        type="primary",
        use_container_width=True
    )

    if analyze_button:

        if uploaded_file is None:

            st.warning("Please upload your resume.")

        elif not job_description.strip():

            st.warning("Please enter a job description.")

        elif uploaded_file.size > 5 * 1024 * 1024:

            st.warning("Please upload a PDF smaller than 5 MB.")

        else:

            try:

                with st.spinner("Extracting resume information..."):

                    resume_text, page_count = extract_resume_text(
                        uploaded_file
                    )

                if len(resume_text) < 50:

                    st.error(
                        "Unable to extract enough text. "
                        "Please upload a text-based PDF."
                    )

                else:

                    result = analyze_resume(
                        resume_text,
                        job_description
                    )

                    score = int(result["match_score"])

                    if not 0 <= score <= 100:
                        raise ValueError("Invalid match score.")

                    st.session_state.analysis_result = result
                    st.session_state.resume_name = uploaded_file.name
                    st.session_state.resume_pages = page_count

                    st.success(
                        "Your resume has been analyzed successfully!"
                    )

            except Exception as e:

                st.error("Unable to complete resume analysis.")

                with st.expander("View technical error"):
                    st.code(str(e))

    # ==================================================
    # 12. DISPLAY ANALYSIS RESULTS
    # ==================================================

    result = st.session_state.analysis_result

    if result is not None:

        st.divider()

        st.markdown(
            '<div class="section-heading">'
            '📊 Your Analysis Dashboard'
            '</div>',
            unsafe_allow_html=True
        )

        st.caption(
            f"Resume: {st.session_state.resume_name} "
            f"| Pages: {st.session_state.resume_pages}"
        )

        score = int(result["match_score"])

        # Score section

        col1, col2 = st.columns([1, 2])

        with col1:

            st.markdown(
                """
                <div class="custom-card">
                    <div class="card-label">
                        RESUME MATCH SCORE
                    </div>
                """,
                unsafe_allow_html=True
            )

            st.markdown(
                f"""
                <div style="
                    font-size:55px;
                    font-weight:850;
                    color:#4f46e5;
                    text-align:center;
                    padding:10px;
                ">
                    {score}%
                </div>
                """,
                unsafe_allow_html=True
            )

            st.progress(score / 100)

            st.markdown("</div>", unsafe_allow_html=True)

            if score >= 75:
                st.success("Strong alignment with this role.")

            elif score >= 50:
                st.warning("Some areas need improvement.")

            else:
                st.info("Consider strengthening your profile.")

        with col2:

            show_result_card(
                "AI EXECUTIVE SUMMARY",
                result["summary"]
            )

            st.caption(
                "This score is an AI-generated estimate, "
                "not an actual ATS evaluation."
            )

        st.divider()

        # Tabs

        tab1, tab2, tab3, tab4 = st.tabs([
            "🧠 Skills",
            "💪 Strengths",
            "📈 Improvements",
            "✨ Resume Rewrite"
        ])

        # Skills tab

        with tab1:

            st.markdown("### Skills comparison")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown("#### ✅ Matching Skills")

                for skill in result["matching_skills"]:
                    show_skill_card(skill, "#dcfce7")

                if not result["matching_skills"]:
                    st.info("No matching skills identified.")

            with col2:

                st.markdown("#### ⚠️ Missing Skills")

                for skill in result["missing_skills"]:
                    show_skill_card(skill, "#fef3c7")

                if not result["missing_skills"]:
                    st.success("No missing skills identified.")

        # Strengths tab

        with tab2:

            st.markdown("### Your key strengths")

            for item in result["strengths"]:

                st.success("✓ " + str(item))

        # Improvements tab

        with tab3:

            st.markdown("### Recommended improvements")

            for index, item in enumerate(
                result["improvements"], start=1
            ):

                st.markdown(f"**{index}.** {item}")

        # Resume rewrite tab

        with tab4:

            st.markdown("### Improved resume bullet points")

            st.caption(
                "Review these suggestions and use only "
                "statements that accurately reflect your experience."
            )

            for point in result["rewritten_bullet_points"]:

                st.info(point)

        # Download report

        st.divider()

        st.markdown("### 📥 Download Your Report")

        report = json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )

        st.download_button(
            "⬇️ Download Analysis Report (JSON)",
            data=report,
            file_name="TalentIQ_Resume_Report.json",
            mime="application/json",
            use_container_width=True
        )

        if st.button(
            "🔄 Start a New Analysis",
            use_container_width=True
        ):

            st.session_state.analysis_result = None
            st.session_state.resume_name = None

            st.rerun()


# ==================================================
# 13. ABOUT PAGE
# ==================================================

elif page == "ℹ️ About Project":

    st.markdown(
        '<div class="hero-title">About TalentIQ</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="hero-subtitle">'
        'An AI-powered resume intelligence application.'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown("""
    ### 🎯 Project Objective

    TalentIQ helps job seekers understand how well their
    resumes match specific job descriptions.

    ### ⚙️ Technologies Used

    - **Python:** Main programming language
    - **Streamlit:** Interactive frontend
    - **Google Gemini API:** AI-based resume analysis
    - **PyMuPDF:** PDF text extraction

    ### 🚀 Core Features

    - Resume PDF upload
    - AI-powered resume analysis
    - Job compatibility estimation
    - Matching and missing skill identification
    - Resume improvement recommendations
    - Rewritten resume bullet points
    - Downloadable analysis report

    ### 👨‍💻 Developed As

    A student software development project demonstrating
    Large Language Model integration and web application
    development.
    """)


# ==================================================
# 14. FOOTER
# ==================================================

st.markdown(
    """
    <div class="footer">
        TALENTIQ © 2026 | Built with Python & Google Gemini AI
        <br>
        Your career journey, made smarter.
    </div>
    """,
    unsafe_allow_html=True
)
