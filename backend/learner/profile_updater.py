
from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser

from backend.learner.schemas import LearnerProfile, TopicMastery
from backend.learner.answer_evaluator import AnswerEvaluation
from backend.llm.client import generate_text


# 1. PROFILE UPDATE MODELS

class TopicMasteryUpdate(BaseModel):
    topic: str
    score: float = Field(ge=0.0, le=1.0)
    status: str
    evidence: list[str] = Field(default_factory=list)


class TopicUpdate(BaseModel):
    topic_mastery: list[TopicMasteryUpdate]
    strengths: list[str] = Field(default_factory=list)
    knowledge_gaps: list[str] = Field(default_factory=list)


# 2. UPDATE LEARNER PROFILE
def update_profile(
    profile: LearnerProfile,
    topic: str,
    evaluation: AnswerEvaluation,
) -> LearnerProfile:
    """Update topic mastery using quiz scores and evaluation evidence."""

    # Do not update the profile if the quiz was skipped.
    if evaluation.skipped or not evaluation.evaluations:
        return profile

    if evaluation.total_possible <= 0:
        return profile

    topic_name = topic.strip()
    if not topic_name:
        raise ValueError("Topic cannot be empty.")

    # 1. Calculate the score from actual quiz marks.
    score = evaluation.total_score / evaluation.total_possible
    score = max(0.0, min(1.0, score))

    evaluated_question_count = len(evaluation.evaluations)

    # 2. Determine mastery status deterministically.
    # Require at least 3 evaluated questions for mastery.
    if score >= 0.85 and evaluated_question_count >= 3:
        status = "mastered"
    elif score >= 0.70:
        status = "strong"
    elif score >= 0.40:
        status = "moderate"
    else:
        status = "weak"

    # 3. Collect evidence from the evaluated answers.
    evidence = []
    for item in evaluation.evaluations:
        evidence.append(
            f"Question {item.question_id}: "
            f"{item.awarded_marks} marks. "
            f"{item.feedback}"
        )
        evidence.extend(item.correct_points)
        evidence.extend(item.missing_points)

    # 4. Find existing mastery for this topic.
    existing_mastery = next(
        (
            item
            for item in profile.topic_mastery
            if item.topic.strip().casefold()
            == topic_name.casefold()
        ),
        None,
    )

    # Keep the assessment score authoritative.
    # Preserve prior evidence and add the latest evidence.
    previous_evidence = (
        existing_mastery.evidence
        if existing_mastery is not None
        else []
    )

    combined_evidence = list(
        dict.fromkeys(previous_evidence + evidence)
    )

    new_mastery = TopicMastery(
        topic=(
            existing_mastery.topic
            if existing_mastery is not None
            else topic_name
        ),
        score=score,
        status=status,
        evidence=combined_evidence,
    )

    # 5. Replace or add the assessed topic.
    updated_topics = []
    topic_found = False

    for existing in profile.topic_mastery:
        if (
            existing.topic.strip().casefold()
            == topic_name.casefold()
        ):
            updated_topics.append(new_mastery)
            topic_found = True
        else:
            updated_topics.append(existing)

    if not topic_found:
        updated_topics.append(new_mastery)

    # 6. Refresh topic-level strengths and knowledge gaps.
    # Remove stale summaries for this topic, then add a summary based
    # on the latest assessment. Keep concept-specific gaps that do not
    # mention the topic name, since those concepts may remain unassessed.
    topic_key = topic_name.casefold()

    updated_strengths = [
        item
        for item in profile.strengths
        if topic_key not in item.casefold()
    ]
    updated_gaps = [
        item
        for item in profile.knowledge_gaps
        if topic_key not in item.casefold()
    ]

    if status in {"strong", "mastered"}:
        updated_strengths.append(
            f"Demonstrated {status} understanding of {topic_name}."
        )
    else:
        updated_gaps.append(
            f"Needs further practice with {topic_name}."
        )

    updated_strengths = list(dict.fromkeys(updated_strengths))
    updated_gaps = list(dict.fromkeys(updated_gaps))

    # 7. Return the updated profile without changing the learning goal.
    return profile.model_copy(
        update={
            "topic_mastery": updated_topics,
            "strengths": updated_strengths,
            "knowledge_gaps": updated_gaps,
        }
    )
