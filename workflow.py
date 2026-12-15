
import os
import json
import re
import time

import streamlit as st
from groq import Groq, RateLimitError


# ==========================================
# 1. CONFIGURATION
# ==========================================

MODEL_NAME = "openai/gpt-oss-20b"

QUALITY_THRESHOLD = 85

MAX_RETRIES = 5

MAX_REFINEMENTS = 1


# ==========================================
# 2. GROQ CLIENT
# ==========================================

def get_groq_client():

    api_key = os.getenv("GROQ_API_KEY")

    # First check Streamlit Cloud secrets.
    try:
        api_key = st.secrets["GROQ_API_KEY"]
    except (KeyError, FileNotFoundError):
        pass

    if not api_key:
        raise ValueError(
            "Groq API key is missing. "
            "Add GROQ_API_KEY to Streamlit secrets."
        )

    return Groq(
        api_key=api_key,
        max_retries=0,
        timeout=120
    )


# ==========================================
# 3. HELPER: COMPACT JSON
# ==========================================

def compact_json(data):

    return json.dumps(
        data,
        ensure_ascii=False,
        separators=(",", ":")
    )


# ==========================================
# 4. RATE LIMIT WAIT TIME
# ==========================================

def get_retry_delay(error, attempt):

    error_text = str(error).lower()

    # Try to read Groq's suggested waiting time.
    match = re.search(
        r"try again in\s+([\d.]+)\s*(ms|milliseconds|s|seconds)",
        error_text
    )

    if match:

        amount = float(match.group(1))
        unit = match.group(2)

        if unit in ["ms", "milliseconds"]:
            return max(1.5, amount / 1000)

        return amount + 1

    # If Groq does not provide a waiting time,
    # use exponential backoff.
    return min(5 * (2 ** attempt), 60)


# ==========================================
# 5. GENERAL AI CALL FUNCTION
# ==========================================

def call_groq(prompt, stage_name, max_tokens=3000):

    client = get_groq_client()

    last_error = None

    for attempt in range(MAX_RETRIES):

        try:

            response = client.chat.completions.create(

                model=MODEL_NAME,

                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert educational "
                            "content designer and learning "
                            "assessment specialist. "
                            "Follow the requested output format "
                            "strictly. Do not invent facts."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                temperature=0.3,

                max_tokens=max_tokens,

                response_format={
                    "type": "json_object"
                }
            )

            content = response.choices[0].message.content

            if not content:
                raise ValueError(
                    f"{stage_name}: Empty AI response."
                )

            return content

        # Handle Groq rate limits separately.
        except RateLimitError as error:

            last_error = error

            if attempt < MAX_RETRIES - 1:

                wait_time = get_retry_delay(
                    error,
                    attempt
                )

                print(
                    f"{stage_name}: Rate limit reached. "
                    f"Waiting {wait_time:.1f} seconds. "
                    f"Retry {attempt + 1}/{MAX_RETRIES - 1}."
                )

                time.sleep(wait_time)

            else:

                raise RuntimeError(
                    f"{stage_name} failed because Groq's "
                    f"rate limit persisted after "
                    f"{MAX_RETRIES} attempts. "
                    f"Please try again later. Details: {error}"
                ) from error

        except Exception as error:

            last_error = error

            error_text = str(error).lower()

            # Do not retry authentication failures.
            if any(term in error_text for term in [
                "401",
                "403",
                "invalid api key",
                "authentication"
            ]):

                raise RuntimeError(
                    f"{stage_name} failed: {error}"
                ) from error

            if attempt < MAX_RETRIES - 1:

                wait_time = 2 ** attempt

                print(
                    f"{stage_name}: Temporary error. "
                    f"Retrying in {wait_time} seconds."
                )

                time.sleep(wait_time)

    raise RuntimeError(
        f"{stage_name} failed after "
        f"{MAX_RETRIES} attempts: {last_error}"
    )


# ==========================================
# 6. JSON RESPONSE PARSER
# ==========================================

def parse_json_response(response):

    try:

        return json.loads(response)

    except json.JSONDecodeError:

        # Try extracting JSON from a Markdown code block.
        match = re.search(
            r"\{.*\}",
            response,
            re.DOTALL
        )

        if match:

            try:
                return json.loads(match.group())

            except json.JSONDecodeError:
                pass

        raise ValueError(
            "The AI returned an invalid JSON response."
        )


# ==========================================
# 7. CONTEXT CREATION
# ==========================================

def create_context(user_profile):

    return {
        "user_profile": user_profile,

        "study_plan": None,

        "study_pack": None,

        "assessment": None,

        "review": None,

        "refinement": None,

        "stage_logs": [],

        "errors": []
    }


def log_stage(context, stage, status, message):

    context["stage_logs"].append({

        "stage": stage,

        "status": status,

        "message": message

    })


# ==========================================
# 8. STAGE 1: STUDY PLANNING
# ==========================================

def run_planning_stage(context):

    profile = context["user_profile"]

    prompt = f"""
Create a personalized learning plan.

STUDENT PROFILE:
{compact_json(profile)}

TASK:
Design a study plan appropriate for this student.

Consider:
- Current knowledge level
- Learning objectives
- Available study time
- Total learning duration
- Learning preferences
- Practical applications

Divide the subject into logical modules.

Return valid JSON using this structure:

{{
    "subject": "Subject name",
    "learning_goal": "Main goal",
    "objectives": [
        "Objective 1",
        "Objective 2"
    ],
    "modules": [
        {{
            "title": "Module title",
            "description": "Description",
            "topics": [
                "Topic 1",
                "Topic 2"
            ],
            "estimated_hours": 3
        }}
    ],
    "weekly_schedule": [
        {{
            "week": 1,
            "focus": "Learning focus",
            "activities": [
                "Activity 1"
            ]
        }}
    ]
}}

Make the plan realistic and personalized.
"""

    response = call_groq(
        prompt,
        "Study Planning",
        max_tokens=2500
    )

    context["study_plan"] = parse_json_response(
        response
    )

    log_stage(
        context,
        "Study Planning",
        "Success",
        "Personalized study plan created."
    )

    return context


# ==========================================
# 9. STAGE 2: STUDY PACK GENERATION
# ==========================================

def run_generation_stage(context):

    profile = context["user_profile"]

    plan = context["study_plan"]

    prompt = f"""
Generate a comprehensive personalized study pack.

STUDENT PROFILE:
{compact_json(profile)}

APPROVED STUDY PLAN:
{compact_json(plan)}

Generate educational content that follows this plan.

CONTENT REQUIREMENTS:

1. Explain concepts according to the student's level.
2. Provide detailed but understandable explanations.
3. Include practical examples.
4. Include important definitions.
5. Include exercises.
6. Ensure content follows the learning objectives.
7. Avoid unnecessary complexity.

ASSESSMENT REQUIREMENTS:

Create exactly:
- 10 multiple-choice questions.
- 5 short-answer questions.

Each MCQ must have:
- A question.
- Four options.
- One correct answer.
- An explanation.

Return valid JSON in this structure:

{{
    "title": "Study pack title",
    "overview": "Introduction",
    "learning_objectives": [
        "Objective 1"
    ],
    "modules": [
        {{
            "title": "Module title",
            "explanation": "Detailed study notes",
            "key_concepts": [
                "Concept 1"
            ],
            "examples": [
                "Practical example"
            ],
            "exercises": [
                "Exercise 1"
            ]
        }}
    ],
    "mcqs": [
        {{
            "question": "Question",
            "options": {{
                "A": "Option A",
                "B": "Option B",
                "C": "Option C",
                "D": "Option D"
            }},
            "correct_answer": "A",
            "explanation": "Explanation"
        }}
    ],
    "short_questions": [
        {{
            "question": "Question",
            "answer": "Suggested answer"
        }}
    ],
    "study_tips": [
        "Tip 1"
    ]
}}
"""

    response = call_groq(
        prompt,
        "Study Pack Generation",
        max_tokens=5000
    )

    context["study_pack"] = parse_json_response(
        response
    )

    log_stage(
        context,
        "Study Pack Generation",
        "Success",
        "Study material and assessments generated."
    )

    return context


# ==========================================
# 10. STAGE 3: AUTOMATED ASSESSMENT
# ==========================================

def run_assessment_stage(context):

    profile = context["user_profile"]

    plan = context["study_plan"]

    pack = context["study_pack"]

    prompt = f"""
Evaluate the quality of this generated study pack.

STUDENT PROFILE:
{compact_json(profile)}

STUDY PLAN:
{compact_json(plan)}

GENERATED STUDY PACK:
{compact_json(pack)}

Evaluate these dimensions:

1. Relevance to learning goal.
2. Suitability for student level.
3. Coverage of learning objectives.
4. Explanation quality.
5. Practical examples.
6. Assessment quality.
7. Completeness.

Give each dimension a score from 0 to 100.

Calculate an overall score as the average
of the seven dimension scores.

Return valid JSON:

{{
    "overall_score": 85,
    "dimensions": {{
        "relevance": 90,
        "level_suitability": 85,
        "objective_coverage": 80,
        "explanation_quality": 90,
        "examples": 85,
        "assessment_quality": 80,
        "completeness": 85
    }},
    "strengths": [
        "Strength 1"
    ],
    "weaknesses": [
        "Weakness 1"
    ],
    "recommendations": [
        "Recommendation 1"
    ]
}}
"""

    response = call_groq(
        prompt,
        "Automated Assessment",
        max_tokens=1500
    )

    result = parse_json_response(response)

    score = float(result["overall_score"])

    if not 0 <= score <= 100:

        raise ValueError(
            "Assessment score must be between 0 and 100."
        )

    context["assessment"] = result

    log_stage(
        context,
        "Automated Assessment",
        "Success",
        f"Quality score: {score}/100"
    )

    return context


# ==========================================
# 11. STAGE 4: QUALITY REVIEW
# ==========================================

def run_review_stage(context):

    pack = context["study_pack"]

    assessment = context["assessment"]

    profile = context["user_profile"]

    prompt = f"""
Act as an independent educational quality reviewer.

STUDENT REQUIREMENTS:
{compact_json(profile)}

STUDY PACK:
{compact_json(pack)}

ASSESSMENT REPORT:
{compact_json(assessment)}

Independently review the study pack.

Check:
- Whether content matches student requirements.
- Whether the learning sequence is logical.
- Whether explanations are understandable.
- Whether examples are relevant.
- Whether questions have valid answers.
- Whether any important sections are missing.

Return JSON:

{{
    "passed": true,
    "review_summary": "Review summary",
    "critical_issues": [
        "Issue 1"
    ],
    "minor_issues": [
        "Issue 1"
    ],
    "required_improvements": [
        "Improvement 1"
    ]
}}

Set passed to false if important improvements
are required.
"""

    response = call_groq(
        prompt,
        "Quality Review",
        max_tokens=1200
    )

    result = parse_json_response(response)

    if not isinstance(result.get("passed"), bool):

        raise ValueError(
            "Reviewer must return a boolean passed value."
        )

    context["review"] = result

    log_stage(
        context,
        "Quality Review",
        "Success",
        "Independent quality review completed."
    )

    return context


# ==========================================
# 12. STAGE 5: REFINEMENT
# ==========================================

def run_refinement_stage(context):

    pack = context["study_pack"]

    assessment = context["assessment"]

    review = context["review"]

    profile = context["user_profile"]

    plan = context["study_plan"]

    prompt = f"""
Improve the existing study pack.

STUDENT PROFILE:
{compact_json(profile)}

ORIGINAL STUDY PLAN:
{compact_json(plan)}

CURRENT STUDY PACK:
{compact_json(pack)}

ASSESSMENT:
{compact_json(assessment)}

REVIEW FEEDBACK:
{compact_json(review)}

TASK:

1. Correct the identified weaknesses.
2. Improve explanations where necessary.
3. Add missing important content.
4. Improve examples and assessments.
5. Preserve the original learning objectives.
6. Maintain the student's learning level.
7. Do not remove useful content unnecessarily.

Return the COMPLETE improved study pack
using the same JSON structure as the original pack.

Do not return only a list of changes.
"""

    response = call_groq(
        prompt,
        "Study Pack Refinement",
        max_tokens=5000
    )

    context["study_pack"] = parse_json_response(
        response
    )

    context["refinement"] = {

        "performed": True,

        "reason": (
            "Quality threshold or review criteria not met."
        )

    }

    log_stage(
        context,
        "Refinement",
        "Success",
        "Study pack improved using review feedback."
    )

    return context


# ==========================================
# 13. COMPLETE WORKFLOW ORCHESTRATOR
# ==========================================

def generate_study_pack(user_profile):

    context = create_context(user_profile)

    try:

        # STAGE 1: STUDY PLANNING
        context = run_planning_stage(context)

        # STAGE 2: STUDY PACK GENERATION
        context = run_generation_stage(context)

        # STAGE 3: AUTOMATED ASSESSMENT
        context = run_assessment_stage(context)

        # STAGE 4: INDEPENDENT QUALITY REVIEW
        context = run_review_stage(context)

        score = float(
            context["assessment"]["overall_score"]
        )

        passed = context["review"]["passed"]

        # STAGE 5: CONDITIONAL REFINEMENT
        if (
            score < QUALITY_THRESHOLD
            or not passed
        ):

            for attempt in range(MAX_REFINEMENTS):

                context = run_refinement_stage(context)

                # Reassess improved study pack.
                context = run_assessment_stage(context)

                # Independently review again.
                context = run_review_stage(context)

                score = float(
                    context["assessment"]["overall_score"]
                )

                passed = context["review"]["passed"]

                if (
                    score >= QUALITY_THRESHOLD
                    and passed
                ):

                    break

        # FINAL WORKFLOW STATUS
        context["final_status"] = "Completed"

        context["final_quality_score"] = score

        context["quality_passed"] = (
            score >= QUALITY_THRESHOLD
            and context["review"]["passed"]
        )

        return context

    except Exception as error:

        context["final_status"] = "Failed"

        context["errors"].append(str(error))

        raise RuntimeError(
            f"Workflow stopped: {error}"
        ) from error
