from typing import TypedDict, Literal

from backend.learner.schemas import (
    LearnerProfile,
    DiagnosticQuestion,
    DiagnosticAnswer,
)
from backend.learner.learning_path import LearningPath
from backend.learner.teaching import TeachingResult
from backend.learner.verification import VerificationResult
from backend.learner.practice_quiz import PracticeQuiz
from backend.learner.answer_evaluator import (
    StudentAnswer,
    AnswerEvaluation,
)


class LearnLensState(TypedDict,total=False):
    #learner and learning mode
    learner_id:str
    learning_goal:str
    learning_mode:Literal["personalized", "direct"]
    knowledge_scope:Literal["built_in", "student_material"]
    source_id: str | None

 # 2. DIAGNOSTIC
    diagnostic_questions: list[DiagnosticQuestion]
    diagnostic_answers: list[DiagnosticAnswer]
    profile: LearnerProfile
    learning_path: LearningPath
    current_topic_index: int

    # 3. TEACHING AND VERIFICATION
    teaching_result: TeachingResult
    verification_result: VerificationResult
    review_decision: Literal["approve", "revise"]
    review_feedback: str

    # 4. PRACTICE AND EVALUATION
    quiz: PracticeQuiz
    submitted_answers: list[StudentAnswer]
    evaluation: AnswerEvaluation

    # 5. WORKFLOW CONTROL
    error: str
    completed: bool
