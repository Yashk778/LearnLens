
from backend.learner.schemas import LearnerProfile, TopicMastery, DiagnosticAnswer
from backend.learner.diagnostic import gen_diagnostic_qsn
from .state import LearnLensState
from backend.learner.profile import gen_profile
from backend.learner.learning_path import generate_learning_path
from backend.learner.teaching import teach_topic
from backend.learner.verification import verify_lesson
from backend.learner.practice_quiz import gen_quiz, get_stud_quiz
from backend.learner.answer_evaluator import evaluate_answers
from backend.learner.profile_updater import update_profile
from langgraph.types import interrupt
from backend.db.operations import (
    create_learner_profile,
    get_learner_profile,
    save_learner_profile,
    record_topic_progress,
)
from backend.learner.answer_evaluator import StudentAnswer



def gen_diagnostic_node(state: dict) -> dict:
    questions = gen_diagnostic_qsn(
        learning_goal=state["learning_goal"],
        use_student_material=(
            state.get("knowledge_scope", "built_in")
            == "student_material"
        ),
        learner_id=state["learner_id"],
        source_id=state.get("source_id"),
    )

    return {"diagnostic_questions": questions}


def collect_diagnostic_answers_node(state: dict) -> dict:
    # collect diagnostic answers from student

    answers = interrupt({
        "type": "diagnostic",
        "learning_goal": state["learning_goal"],
        "questions": [
            question.model_dump()
            for question in state["diagnostic_questions"]
        ],
    })

    return {
        "diagnostic_answers": [
            DiagnosticAnswer.model_validate(answer)
            for answer in answers
        ]
    }


def build_profile_node(state: dict) -> dict:
    learner_id = state["learner_id"]
    learning_goal = state["learning_goal"].strip()

    # Always build a fresh profile from this session's
    # diagnostic answers in personalized learning mode.
    profile = gen_profile(
        learning_goal=learning_goal,
        questions=state["diagnostic_questions"],
        answers=state["diagnostic_answers"],
    )

    existing_profile = get_learner_profile(learner_id)

    if existing_profile is None:
        create_learner_profile(learner_id, profile)
    else:
        save_learner_profile(learner_id, profile)

    return {"profile": profile}


def build_default_profile_node(state: dict) -> dict:
    learner_id = state["learner_id"]
    learning_goal = state["learning_goal"].strip()

    existing_profile = get_learner_profile(learner_id)

    # Reuse the profile only for the same learning goal.
    if (
        existing_profile is not None
        and existing_profile.learning_goal.strip().casefold()
        == learning_goal.casefold()
    ):
        return {"profile": existing_profile}

    # Direct mode starts with a clean profile for a new goal.
    profile = LearnerProfile(
        learning_goal=learning_goal,
        topic_mastery=[
            TopicMastery(
                topic=learning_goal,
                score=0.0,
                status="unknown",
                evidence="No diagnostic assessment was completed.",
            )
        ],
        strengths=[],
        knowledge_gaps=[learning_goal],
    )

    if existing_profile is None:
        create_learner_profile(learner_id, profile)
    else:
        save_learner_profile(learner_id, profile)

    return {"profile": profile}



def gen_learning_path_node(state: dict) -> dict:
    # Generate learning path from profile
    learning_path = generate_learning_path(
        learning_goal=state["learning_goal"],
        profile=state["profile"],
    )

    if not learning_path.items:
        raise ValueError("The generated learning path is empty.")

    # Debug: inspect diagnostic-derived mastery and topic ordering
    print("\n--- LEARNLENS PERSONALIZATION DEBUG ---")
    print("Learning goal:", state["learning_goal"])

    print("\nDiagnostic-derived profile:")
    for topic in state["profile"].topic_mastery:
        print(
            f"Topic: {topic.topic} | "
            f"Status: {topic.status} | "
            f"Score: {topic.score}"
        )

    print("\nGenerated learning path:")
    for item in learning_path.items:
        print(
            f"Priority: {item.priority} | "
            f"Topic: {item.topic} | "
            f"Status: {item.status} | "
            f"Reason: {item.reason}"
        )

    print("---------------------------------------\n")

    # Find the first topic that needs learning or review.
    # Skip topics already marked strong or mastered.
    next_index = next(
        (
            i
            for i, item in enumerate(learning_path.items)
            if item.status not in ("strong", "mastered")
        ),
        len(learning_path.items),
    )

    # Finish if every topic is already strong or mastered.
    completed = next_index >= len(learning_path.items)

    return {
        "learning_path": learning_path,
        "current_topic_index": next_index,
        "completed": completed,
    }


def teach_topic_node(state: dict) -> dict:
    # generate a lesson for given topic

    learning_path = state["learning_path"]
    index = state["current_topic_index"]

    if index >= len(learning_path.items):
        return {"completed": True}

    topic_item = learning_path.items[index]
    print(
    f"[TEACHING DEBUG] Index: {index} | "
    f"Selected topic: {topic_item.topic}"
)

    teaching_result = teach_topic(
    topic=topic_item.topic,
    learning_goal=state["learning_goal"],
    knowledge_scope=state.get("knowledge_scope", "built_in"),
    learner_id=state["learner_id"],
    source_id=state.get("source_id"),
)

    return {
        "teaching_result": teaching_result,
        "verification_result": None,
        "review_decision": None,
        "review_feedback": "",
        "quiz": None,
        "submitted_answers": [],
        "evaluation": None,
    }


def verify_lesson_node(state: dict) -> dict:
    # verify lesson grounding before student studies it

    result = verify_lesson(
    teaching_result=state["teaching_result"],
    learning_goal=state["learning_goal"],
    knowledge_scope=state.get("knowledge_scope", "built_in"),
    learner_id=state["learner_id"],
    source_id=state.get("source_id"),
)

    return {"verification_result": result}


def human_review_node(state: dict) -> dict:
    # pause for human review if lesson needs it

    verification_result = state["verification_result"]

    if not verification_result.needs_human_review:
        return {
            "review_decision": "approve",
            "review_feedback": "",
        }

    decision = interrupt({
        "type": "lesson_review",
        "topic": verification_result.topic,
        "lesson": verification_result.lesson,
        "sources": [
        source.model_dump() if hasattr(source, "model_dump") else source
        for source in verification_result.sources
        ],
        "unsupported_claims": verification_result.unsupported_claims,
        "missing_information": verification_result.missing_information,
        "verification_reason": verification_result.verification_reason,
        "options": ["approve", "revise"],
    })


    if isinstance(decision, str):
        review_decision = decision
        feedback = ""
    elif isinstance(decision, dict):
        review_decision = decision.get("decision", "revise")
        feedback = decision.get("feedback", "")
    else:
        raise ValueError(
            f"Invalid lesson review response: expected a string or dictionary, "
            f"got {type(decision).__name__}: {decision}"
        )

    if review_decision not in {"approve", "revise"}:
        raise ValueError(
            "Review decision must be 'approve' or 'revise'."
        )

    return {
        "review_decision": review_decision,
        "review_feedback": feedback,
    }


def lesson_checkpoint_node(state: dict) -> dict:
    teaching_result = state["teaching_result"]
    verification_result = state["verification_result"]

    decision = interrupt({
        "type": "lesson_checkpoint",
        "topic": teaching_result.topic,
        "lesson": verification_result.lesson,
        "sources": [
            source.model_dump()
            if hasattr(source, "model_dump")
            else source
            for source in verification_result.sources
        ],
        "message": (
            "Study this lesson at your own pace. "
            "When you are ready, continue to quick practice."
        ),
        "options": ["continue"],
    })

    if isinstance(decision, dict):
        action = decision.get("action", "continue")
    elif isinstance(decision, str):
        action = decision
    else:
        raise ValueError(
            "Invalid lesson checkpoint response. "
            "Expected a string or dictionary."
        )

    if action != "continue":
        raise ValueError(
            "Lesson checkpoint action must be 'continue'."
        )

    return {
        "lesson_checkpointed": True,
    }


def gen_quiz_node(state: dict) -> dict:
    # generate a practice quiz after lesson approval

    teaching_result = state["teaching_result"]
    verification_result = state["verification_result"]

    # use verified lesson when available
    lesson = verification_result.lesson

    quiz = gen_quiz(
        topic=teaching_result.topic,
        learning_goal=state["learning_goal"],
        lesson=lesson,
        knowledge_scope=state.get("knowledge_scope", "built_in"),
        learner_id=state["learner_id"],
        source_id=state.get("source_id"),
        num_questions=3,
    )

    return {
        "quiz": quiz,
        "submitted_answers": [],
    }

def collect_quiz_answers_node(state: LearnLensState):
    answers = interrupt({
        "type": "practice_quiz",
        "topic": state["teaching_result"].topic,
        "questions": state["quiz"].questions,
    })

    return {
        "submitted_answers": [
            StudentAnswer.model_validate(answer)
            for answer in answers
        ]
    }



def evaluate_answers_node(state: dict) -> dict:
    # evaluate submitted answers

    evaluation = evaluate_answers(
        quiz=state["quiz"],
        submitted_answers=state.get("submitted_answers", []),
    )

    return {"evaluation": evaluation}



def update_profile_node(state: dict) -> dict:
    # Update mastery using the latest practice results
    learner_id = state["learner_id"]
    topic = state["teaching_result"].topic

    profile = update_profile(
        profile=state["profile"],
        topic=topic,
        evaluation=state["evaluation"],
    )

    # Save the updated learner profile
    save_learner_profile(learner_id, profile)

    # Record progress only when the learner attempted the quiz
    if not state["evaluation"].skipped:
        feedback = "\n".join(
            item.feedback
            for item in state["evaluation"].evaluations
        )

        record_topic_progress(
            learner_id=learner_id,
            profile=profile,
            topic=topic,
            feedback=feedback,
        )

    return {"profile": profile}

def review_results_node(state: dict) -> dict:
    evaluation = state["evaluation"]

    decision = interrupt({
        "type": "evaluation_review",
        "topic": state["teaching_result"].topic,
        "evaluation": evaluation.model_dump(),
    })

    return {"evaluation_reviewed": True}


def advance_to_topic_node(state: dict) -> dict:
    """
    Update topic statuses from the learner profile, then decide whether
    to revisit the current topic, move forward, or complete the journey.
    """

    learning_path = state["learning_path"]
    profile = state["profile"]

    # Match profile mastery records to learning-path topics.
    mastery_by_topic = {
        mastery.topic.strip().casefold(): mastery
        for mastery in profile.topic_mastery
    }

    updated_items = []

    for item in learning_path.items:
        mastery = mastery_by_topic.get(item.topic.strip().casefold())

        if mastery is None:
            updated_items.append(item)
            continue

        reasons = {
            "unknown": (
                "Your understanding has not been established yet. "
                "Study this topic and complete its practice quiz."
            ),
            "not_learned": (
                "This topic has not been learned yet. "
                "Begin with the fundamentals."
            ),
            "weak": (
                "Your practice shows that this topic needs "
                "more reinforcement before moving on."
            ),
            "moderate": (
                "You understand the core idea, but some areas "
                "still need reinforcement."
            ),
            "strong": (
                "You demonstrated strong understanding. "
                "Continue to the next topic."
            ),
            "mastered": (
                "You demonstrated mastery of this topic."
            ),
        }

        updated_items.append(
            item.model_copy(
                update={
                    "status": mastery.status,
                    "reason": reasons.get(mastery.status, item.reason),
                }
            )
        )

    learning_path = learning_path.model_copy(
        update={"items": updated_items}
    )

    items = learning_path.items
    current_index = state["current_topic_index"]

    # An empty learning path is complete; invalid indices are errors,
    # not evidence that the learner finished every topic.
    if not items:
        raise ValueError("Cannot advance through an empty learning path.")

    if not isinstance(current_index, int) or not (
        0 <= current_index < len(items)
    ):
        raise ValueError(
            f"Invalid current_topic_index: {current_index}. "
            f"Learning path contains {len(items)} topics."
        )

    current_status = items[current_index].status

    # Retry topics that have not been assessed or need more practice.
    if current_status in {"unknown", "not_learned", "weak"}:
        next_index = current_index
    else:
        # Moderate, strong, and mastered topics move forward.
        next_index = current_index + 1

        # Skip topics already strong or mastered.
        while (
            next_index < len(items)
            and items[next_index].status in {"strong", "mastered"}
        ):
            next_index += 1

    completed = next_index >= len(items)

    return {
        "learning_path": learning_path,
        "current_topic_index": next_index,
        "completed": completed,
        "teaching_result": None,
        "verification_result": None,
        "review_decision": None,
        "review_feedback": "",
        "quiz": None,
        "submitted_answers": [],
        "evaluation": None,
    }
