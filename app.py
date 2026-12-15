
import json

import streamlit as st

from workflow import generate_study_pack


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Study Pack Generator",
    page_icon="??",
    layout="wide"
)


# ==========================================
# 2. APPLICATION HEADER
# ==========================================

st.title("?? AI Study Pack Generator")

st.markdown(
    """
    ### Your personalized AI learning companion

    Generate customized study plans, comprehensive notes,
    assessments and reviewed learning material using AI.
    """
)

st.divider()


# ==========================================
# 3. SESSION STATE
# ==========================================

if "workflow_result" not in st.session_state:
    st.session_state.workflow_result = None

if "workflow_error" not in st.session_state:
    st.session_state.workflow_error = None


# ==========================================
# 4. USER INPUT FORM
# ==========================================

st.header("1. Tell us about your learning goals")

with st.form("study_pack_form"):

    col1, col2 = st.columns(2)

    with col1:

        subject = st.text_input(
            "What do you want to learn?",
            placeholder="e.g. Python Programming"
        )

        level = st.selectbox(
            "Your current knowledge level",
            [
                "Beginner",
                "Intermediate",
                "Advanced"
            ]
        )

        learning_goal = st.text_area(
            "What is your learning goal?",
            placeholder=(
                "e.g. Learn Python for AI "
                "and machine learning development"
            )
        )

    with col2:

        duration = st.selectbox(
            "Learning duration",
            [
                "1 week",
                "2 weeks",
                "4 weeks",
                "6 weeks",
                "8 weeks",
                "12 weeks"
            ]
        )

        study_hours = st.selectbox(
            "Daily study time",
            [
                "30 minutes",
                "1 hour",
                "2 hours",
                "3 hours",
                "4 hours",
                "5 hours or more"
            ]
        )

        preference = st.selectbox(
            "Preferred learning style",
            [
                "Detailed explanations with examples",
                "Simple explanations for beginners",
                "Practical exercises and projects",
                "Theory and practical combination"
            ]
        )

    additional_instructions = st.text_area(
        "Additional instructions (optional)",
        placeholder=(
            "e.g. Include real-world examples, "
            "practice tasks and revision notes."
        )
    )

    submitted = st.form_submit_button(
        "?? Generate My Study Pack",
        use_container_width=True
    )


# ==========================================
# 5. INPUT VALIDATION
# ==========================================

if submitted:

    if not subject.strip():

        st.error("Please enter a subject.")

    elif not learning_goal.strip():

        st.error("Please describe your learning goal.")

    else:

        user_profile = {

            "subject": subject.strip(),

            "current_level": level,

            "learning_goal": learning_goal.strip(),

            "duration": duration,

            "daily_study_time": study_hours,

            "learning_preference": preference,

            "additional_instructions": (
                additional_instructions.strip()
            )
        }

        st.session_state.workflow_result = None

        st.session_state.workflow_error = None

        # ==================================
        # 6. EXECUTE AI WORKFLOW
        # ==================================

        st.header("2. AI Workflow Execution")

        with st.status(
            "Initializing AI workflow...",
            expanded=True
        ) as status:

            try:

                st.write("Stage 1: Creating personalized study plan...")

                st.write("Stage 2: Generating study material...")

                st.write("Stage 3: Assessing generated content...")

                st.write("Stage 4: Reviewing content quality...")

                st.write("Stage 5: Refining if required...")

                result = generate_study_pack(
                    user_profile
                )

                st.session_state.workflow_result = result

                status.update(
                    label="AI workflow completed!",
                    state="complete",
                    expanded=False
                )

            except Exception as error:

                st.session_state.workflow_error = str(error)

                status.update(
                    label="Workflow failed",
                    state="error",
                    expanded=True
                )


# ==========================================
# 7. ERROR DISPLAY
# ==========================================

if st.session_state.workflow_error:

    st.error(
        st.session_state.workflow_error
    )

    st.info(
        "Please check your API key, Groq quota "
        "and network connection before trying again."
    )


# ==========================================
# 8. DISPLAY RESULTS
# ==========================================

result = st.session_state.workflow_result

if result:

    st.divider()

    st.header("3. Your Personalized Study Pack")

    pack = result["study_pack"]

    plan = result["study_plan"]

    assessment = result["assessment"]

    review = result["review"]

    # ==================================
    # QUALITY METRICS
    # ==================================

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Quality Score",
            f"{result['final_quality_score']}/100"
        )

    with col2:

        st.metric(
            "Quality Review",
            "Passed" if result["quality_passed"]
            else "Needs Improvement"
        )

    with col3:

        st.metric(
            "Refinement",
            "Performed"
            if result["refinement"]
            else "Not Required"
        )

    if result["quality_passed"]:

        st.success(
            "The study pack passed the quality criteria."
        )

    else:

        st.warning(
            "The study pack did not meet all quality criteria. "
            "Please review the assessment report."
        )

    # ==================================
    # STUDY PLAN
    # ==================================

    with st.expander(
        "?? Personalized Study Plan",
        expanded=True
    ):

        st.subheader(plan.get("subject", "Study Plan"))

        st.write(plan.get("learning_goal", ""))

        st.markdown("### Learning Objectives")

        for objective in plan.get("objectives", []):

            st.markdown(f"- {objective}")

        st.markdown("### Study Modules")

        for module in plan.get("modules", []):

            st.markdown(
                f"**{module.get('title', 'Module')}**"
            )

            st.write(
                module.get("description", "")
            )

            st.write(
                "Topics: " + ", ".join(
                    module.get("topics", [])
                )
            )

            st.write(
                "Estimated hours:",
                module.get("estimated_hours", "N/A")
            )

        st.markdown("### Weekly Schedule")

        for week in plan.get("weekly_schedule", []):

            st.markdown(
                f"**Week {week.get('week', '')}: "
                f"{week.get('focus', '')}**"
            )

            for activity in week.get("activities", []):

                st.write(f"- {activity}")

    # ==================================
    # STUDY NOTES
    # ==================================

    st.subheader("?? Study Notes")

    st.markdown(f"### {pack.get('title', 'Study Pack')}")

    st.write(pack.get("overview", ""))

    for index, module in enumerate(
        pack.get("modules", []), 1
    ):

        with st.expander(
            f"Module {index}: {module.get('title', '')}",
            expanded=True
        ):

            st.markdown("#### Explanation")

            st.write(
                module.get("explanation", "")
            )

            st.markdown("#### Key Concepts")

            for concept in module.get("key_concepts", []):

                st.markdown(f"- {concept}")

            st.markdown("#### Practical Examples")

            for example in module.get("examples", []):

                st.markdown(f"- {example}")

            st.markdown("#### Exercises")

            for exercise in module.get("exercises", []):

                st.markdown(f"- {exercise}")

    # ==================================
    # MCQ ASSESSMENT
    # ==================================

    st.divider()

    st.header("4. Knowledge Assessment")

    st.subheader("Multiple Choice Questions")

    mcqs = pack.get("mcqs", [])

    if mcqs:

        with st.form("mcq_form"):

            answers = {}

            for index, question in enumerate(mcqs):

                st.markdown(
                    f"**Q{index + 1}. "
                    f"{question.get('question', '')}**"
                )

                options = question.get("options", {})

                answers[index] = st.radio(
                    "Select your answer:",
                    options=list(options.keys()),
                    format_func=lambda key, opts=options: (
                        f"{key}. {opts[key]}"
                    ),
                    key=f"mcq_{index}"
                )

            check_answers = st.form_submit_button(
                "Check My Answers"
            )

        if check_answers:

            correct = 0

            for index, question in enumerate(mcqs):

                correct_answer = (
                    question.get("correct_answer", "")
                    .strip()
                    .upper()
                )

                if answers[index] == correct_answer:

                    correct += 1

            percentage = (
                correct / len(mcqs) * 100
            )

            st.metric(
                "Your MCQ Score",
                f"{correct}/{len(mcqs)}",
                f"{percentage:.1f}%"
            )

            for index, question in enumerate(mcqs):

                correct_answer = (
                    question.get("correct_answer", "")
                    .strip()
                    .upper()
                )

                with st.expander(
                    f"Question {index + 1} Explanation"
                ):

                    if answers[index] == correct_answer:

                        st.success("Correct answer!")

                    else:

                        st.error(
                            f"Correct answer: {correct_answer}"
                        )

                    st.write(
                        question.get("explanation", "")
                    )

    # ==================================
    # SHORT QUESTIONS
    # ==================================

    st.subheader("Short Answer Questions")

    for index, question in enumerate(
        pack.get("short_questions", []), 1
    ):

        with st.expander(
            f"Q{index}. {question.get('question', '')}"
        ):

            st.write(
                "Suggested answer:"
            )

            st.write(
                question.get("answer", "")
            )

    # ==================================
    # STUDY TIPS
    # ==================================

    st.subheader("?? Study Tips")

    for tip in pack.get("study_tips", []):

        st.markdown(f"- {tip}")

    # ==================================
    # ASSESSMENT REPORT
    # ==================================

    st.divider()

    st.header("5. AI Quality Assessment")

    st.write(
        "Overall quality score:",
        assessment.get("overall_score", 0)
    )

    st.markdown("### Quality Dimensions")

    for name, score in assessment.get(
        "dimensions", {}
    ).items():

        st.write(
            f"**{name.replace('_', ' ').title()}**"
        )

        st.progress(
            max(0.0, min(float(score) / 100, 1.0))
        )

    st.markdown("### Strengths")

    for item in assessment.get("strengths", []):

        st.write(f"- {item}")

    st.markdown("### Weaknesses")

    for item in assessment.get("weaknesses", []):

        st.write(f"- {item}")

    st.markdown("### Recommendations")

    for item in assessment.get("recommendations", []):

        st.write(f"- {item}")

    # ==================================
    # REVIEW REPORT
    # ==================================

    st.header("6. Independent Review")

    st.write(
        review.get("review_summary", "")
    )

    st.markdown("### Critical Issues")

    for item in review.get("critical_issues", []):

        st.write(f"- {item}")

    st.markdown("### Minor Issues")

    for item in review.get("minor_issues", []):

        st.write(f"- {item}")

    if result["refinement"]:

        st.success(
            "The study pack was refined using AI reviewer feedback."
        )

    # ==================================
    # WORKFLOW LOG
    # ==================================

    st.divider()

    st.header("7. Workflow Execution Log")

    for log in result.get("stage_logs", []):

        st.write(
            f"**{log['stage']}** — "
            f"{log['status']}: {log['message']}"
        )

    # ==================================
    # DOWNLOAD STUDY PACK
    # ==================================

    download_data = json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    )

    st.download_button(
        label="?? Download Complete Study Pack (JSON)",
        data=download_data,
        file_name="personalized_study_pack.json",
        mime="application/json",
        use_container_width=True
    )


# ==========================================
# 9. FOOTER
# ==========================================

st.divider()

st.caption(
    "AI Study Pack Generator | Powered by Python, "
    "Streamlit and Groq."
)
