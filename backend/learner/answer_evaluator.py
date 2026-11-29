from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser

from backend.learner.practice_quiz import PracticeQuiz
from backend.llm.client import generate_text


# 1. DATA MODELS

# One answer submitted by the student
class StudentAnswer(BaseModel):
    question_id: int = Field(ge=1)
    answer: str


# Evaluation of one submitted answer
class QuestionEvaluation(BaseModel):
    question_id: int = Field(ge=1)
    awarded_marks: float = Field(ge=0.0, le=1.0)
    max_marks: int = Field(default=1, ge=1, le=1)
    feedback: str = Field(min_length=1)
    correct_points: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)


# Complete evaluation result
class AnswerEvaluation(BaseModel):
    evaluations: list[QuestionEvaluation] = Field(
        default_factory=list
    )
    unattempted_question_ids: list[int] = Field(
        default_factory=list
    )
    total_score: float = Field(ge=0.0)
    total_possible: float = Field(ge=0.0)
    skipped: bool = False


# Expected structure of the LLM response
class LLMResponse(BaseModel):
    evaluations: list[QuestionEvaluation]


# 2. ANSWER EVALUATOR

def evaluate_answers(
    quiz: PracticeQuiz,
    submitted_answers: list[StudentAnswer],
) -> AnswerEvaluation:
    """
    Evaluate submitted answers using the answer key and rubric.
    Each quiz question is worth exactly one mark.
    """

    # Get all question IDs from the quiz
    question_ids = {q.id for q in quiz.questions}

    if not question_ids:
        raise ValueError("The quiz contains no questions.")

    # Ensure that every question has a unique ID
    if len(question_ids) != len(quiz.questions):
        raise ValueError("The quiz contains duplicate question IDs.")

    # Create a lookup dictionary for the answer key
    answer_keys = {
        item.question_id: item for item in quiz.answer_key
    }

    # Every question must have exactly one answer key
    if (
        len(answer_keys) != len(quiz.answer_key)
        or set(answer_keys) != question_ids
    ):
        raise ValueError(
            "The answer key must contain exactly one entry "
            "for every quiz question."
        )

    # Every question needs at least one grading criterion
    for item in quiz.answer_key:
        if not item.grading_rubric:
            raise ValueError(
                f"Question {item.question_id} has no grading rubric."
            )

    # Collect IDs of questions the student answered
    submitted_ids = [
        answer.question_id for answer in submitted_answers
    ]

    # Reject duplicate submissions
    if len(submitted_ids) != len(set(submitted_ids)):
        raise ValueError("Duplicate submitted answers are not allowed.")

    # Reject answers for questions that do not exist
    invalid_ids = set(submitted_ids) - question_ids

    if invalid_ids:
        raise ValueError(
            f"Invalid question IDs: {sorted(invalid_ids)}"
        )

    # If no answers were submitted, the student skipped the quiz
    if not submitted_answers:
        return AnswerEvaluation(
            evaluations=[],
            unattempted_question_ids=sorted(question_ids),
            total_score=0,
            total_possible=0,
            skipped=True,
        )

    # Find questions using their IDs
    questions = {q.id: q for q in quiz.questions}

    # Prepare the questions, answers and rubrics for the LLM
    grading_data = []

    for submitted in submitted_answers:
        question_id = submitted.question_id
        question = questions[question_id]
        answer_key = answer_keys[question_id]

        grading_data.append({
            "question_id": question_id,
            "question": question.question,
            "student_answer": submitted.answer,
            "expected_answer": answer_key.expected_answer,
            "grading_rubric": answer_key.grading_rubric,
            "maximum_marks": 1,
        })

    # 3. GRADE ANSWERS USING THE LLM

    parser = PydanticOutputParser(
        pydantic_object=LLMResponse
    )

    prompt = f"""
You are the answer evaluator for LearnLens, an AI tutor.

Evaluate each submitted answer using its expected answer
and grading rubric.

ANSWERS TO EVALUATE:
{grading_data}
RULES:
1. Evaluate every submitted answer using its expected answer and rubric.
2. Every question is worth exactly 1 mark.
3. Award full marks when the required understanding is demonstrated.
4. Award partial marks when the answer demonstrates some, but not all,
   required understanding.
5. Award zero when the answer demonstrates no relevant understanding
   or is fundamentally incorrect.
6. Do not require exact wording or exact phrases.
7. Do not penalize an answer solely for omitting a minor detail.
8. Do not award marks for incorrect or unsupported claims.
9. List correctly understood points in correct_points.
10. List missing or incorrect points in missing_points.
11. Make feedback consistent with the awarded marks.
12. Return max_marks as exactly 1 for every question.
13. Return awarded_marks as a number between 0 and 1, inclusive.
14. Return exactly one evaluation per submitted answer.
15. Do not evaluate unanswered questions.
16. Return only structured output.

{parser.get_format_instructions()}
"""

    # Generate and parse the LLM's evaluation
    raw_output = generate_text(prompt)
    result = parser.parse(raw_output)

    # 4. VALIDATE THE LLM RESPONSE

    returned_ids = [
        item.question_id for item in result.evaluations
    ]

    # Ensure every submitted answer has exactly one evaluation
    if (
        len(returned_ids) != len(submitted_ids)
        or set(returned_ids) != set(submitted_ids)
    ):
        raise ValueError(
            "The LLM must return exactly one evaluation "
            "for every submitted answer."
        )

    # Calculate scores in Python and validate their limits
    total_score = 0
    total_possible = 0

    for evaluation in result.evaluations:
        maximum_marks = 1

        if evaluation.max_marks != maximum_marks:
            raise ValueError(
                f"Invalid maximum marks for question "
                f"{evaluation.question_id}: "
                f"expected {maximum_marks}, "
                f"received {evaluation.max_marks}."
            )

        if not 0.0 <= evaluation.awarded_marks <= 1.0:
            raise ValueError(
                f"Invalid score for question "
                f"{evaluation.question_id}: "
                f"expected 0 or 1, "
                f"received {evaluation.awarded_marks}."
            )

        total_score += evaluation.awarded_marks
        total_possible += maximum_marks

    # 5. RETURN THE FINAL EVALUATION

    # Identify questions the student did not answer
    unattempted_ids = sorted(
        question_ids - set(submitted_ids)
    )

    return AnswerEvaluation(
        evaluations=result.evaluations,
        unattempted_question_ids=unattempted_ids,
        total_score=total_score,
        total_possible=total_possible,
        skipped=False,
    )