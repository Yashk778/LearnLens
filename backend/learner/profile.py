
from langchain_core.output_parsers import PydanticOutputParser

from backend.learner.schemas import (
    DiagnosticQuestion,
    DiagnosticAnswer,
    LearnerProfile,
)
from backend.llm.client import generate_text


parser = PydanticOutputParser(pydantic_object=LearnerProfile)


def gen_profile(
    learning_goal: str,
    questions: list[DiagnosticQuestion],
    answers: list[DiagnosticAnswer],
) -> LearnerProfile:
    """Build a learner profile from diagnostic questions and answers."""

    if not learning_goal.strip():
        raise ValueError("Learning goal cannot be empty.")

    if not questions:
        raise ValueError("Diagnostic questions cannot be empty.")

    # Validate question IDs and submitted answers.
    question_ids = {question.id for question in questions}
    answer_ids = [answer.question_id for answer in answers]

    if len(answer_ids) != len(set(answer_ids)):
        raise ValueError("Duplicate diagnostic answers found.")

    if not set(answer_ids).issubset(question_ids):
        raise ValueError("Answer contains an unknown question ID.")

    # Match every question with its submitted answer.
    answer_map = {
        answer.question_id: answer.answer.strip()
        for answer in answers
    }

    answer_context = "\n\n".join(
        f"Question: {question.question}\n"
        f"Learner's answer: "
        f"{answer_map.get(question.id) or '[UNANSWERED]'}"
        for question in questions
    )

    prompt = f"""
You are evaluating a learner for a personalized AI tutor.

Learning goal: {learning_goal}

Evaluate the learner using ONLY the diagnostic questions
and answers provided below.

{answer_context}

Create a learner profile with these rules:

- Identify distinct concepts directly relevant to the stated learning goal.
- Keep every topic strictly within the scope of the learning goal.
- Use diagnostic questions and answers to assess understanding,
  not to choose a different subject.
- Do not introduce unrelated topics because they appear in
  retrieved knowledge sources or other context.
- Preserve the learning goal's subject throughout the profile.
- Estimate understanding from the correctness and reasoning
  demonstrated in the learner's answers.
- Score each topic from 0.0 to 1.0.
- Use only these status values:
  unknown, not_learned, weak, moderate, strong.
- Use "strong" only when answers demonstrate solid understanding.
- Use "moderate" when understanding is mostly correct but incomplete.
- Use "weak" when understanding is partial or substantially incorrect.
- Use "not_learned" only when answers provide evidence of
  insufficient understanding.
- Use "unknown" when there is insufficient evidence to judge.
- Treat [UNANSWERED] questions as insufficient evidence.
  Never treat a skipped question as an incorrect answer.
- Include concise evidence from the learner's actual answers.
- List strengths and knowledge gaps supported by that evidence.
- Do not invent learner abilities or prior knowledge.

{parser.get_format_instructions()}
"""

    response = generate_text(prompt)
    profile = parser.parse(response)

    # Validate statuses and scores.

    allowed_statuses = {
    "unknown",
    "not_learned",
    "weak",
    "moderate",
    "strong",
    "mastered",
}

    for mastery in profile.topic_mastery:
        if mastery.status not in allowed_statuses:
            raise ValueError(
                f"Invalid mastery status for topic: {mastery.topic}. "
                f"Received: {mastery.status!r}. "
                f"Allowed: {sorted(allowed_statuses)}"
            )

        if not 0.0 <= mastery.score <= 1.0:
            raise ValueError(
            f"Invalid mastery score for topic: {mastery.topic}"
        )
    return profile