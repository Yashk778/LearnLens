from typing import TypedDict,Literal
from pydantic import BaseModel,Field
from langchain_core.output_parsers import PydanticOutputParser
from backend.rag.retrieval import retrieve
from backend.llm.client import generate_text

# Output schemas

class PracticeQuestion(BaseModel):
    id : int =Field(ge=1)
    question : str =Field(min_length=5)

class PracticeAnswer(BaseModel):
    question_id : int =Field(ge=1)

    expected_answer: str= Field(min_length=1)
    grading_rubric:list[str]=Field(min_length=1)

class PracticeQuiz(BaseModel):

    topic:str
    questions : list[PracticeQuestion]=Field(min_length=1)
    answer_key:list[PracticeAnswer]=Field(min_length=1)


class StudentPracticeQuiz(BaseModel):

    topic:str

    questions:list[PracticeQuestion]

# Helper fns

def _get_chunk_text(chunk) ->str:

        #Support LangChain Documents and dictionary-shaped chunks
    if isinstance(chunk, dict):
        return str(chunk.get("page_content", chunk.get("text", ""))).strip()

    return str(getattr(chunk, "page_content", "")).strip()



def _validate_quiz(
    quiz: PracticeQuiz,
    num_questions: int,
) -> None:
    #Validate question IDs and answer-key alignment

    if len(quiz.questions) != num_questions:
        raise ValueError(
            f"Expected {num_questions} questions, "
            f"received {len(quiz.questions)}."
        )

    question_ids = [q.id for q in quiz.questions]
    answer_ids = [a.question_id for a in quiz.answer_key]

    expected_ids = list(range(1, num_questions + 1))

    if question_ids != expected_ids:
        raise ValueError(
            "Question IDs must be sequential, starting from 1."
        )

    if sorted(answer_ids) != expected_ids:
        raise ValueError(
            "The answer key must contain exactly one answer "
            "for each question."
        )

# Quiz generator

def gen_quiz(
    topic: str,
    learning_goal: str,
    lesson: str,
    knowledge_scope: Literal["built_in", "student_material"] = "built_in",
    learner_id: str | None = None,
    source_id: str | None = None,
    num_questions: int = 3,
    top_k: int = 5,
) -> PracticeQuiz:

    # Generate a quiz grounded in retrieved evidence and the lesson.
    # Returns the full quiz, including its answer key.

    if not topic or not topic.strip():
        raise ValueError("Topic cannot be empty.")

    if not learning_goal or not learning_goal.strip():
        raise ValueError("Learning goal cannot be empty.")

    if not lesson or not lesson.strip():
        raise ValueError("Lesson cannot be empty.")

    if knowledge_scope not in ("built_in", "student_material"):
        raise ValueError("Invalid knowledge scope.")

    if knowledge_scope == "student_material":
        if not learner_id or not learner_id.strip():
            raise ValueError(
                "learner_id is required for student-material quiz generation."
            )

        if not source_id or not source_id.strip():
            raise ValueError(
                "source_id is required for student-material quiz generation."
            )

    if num_questions < 1 or num_questions > 10:
        raise ValueError("num_questions must be between 1 and 10.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # Retrieve evidence from the selected knowledge scope.
    chunks = retrieve(
        query=f"{learning_goal}. Topic: {topic}",
        top_k=top_k,
        knowledge_scope=knowledge_scope,
        topic=None,
        learner_id=learner_id,
        source_id=source_id,
    )

    if not chunks:
        raise ValueError(
            "No evidence was retrieved. Cannot generate a grounded quiz."
        )

    context_parts = [
        _get_chunk_text(chunk)
        for chunk in chunks
        if _get_chunk_text(chunk)
    ]

    if not context_parts:
        raise ValueError(
            "Retrieved chunks contain no usable text."
        )

    context = "\n\n---\n\n".join(context_parts)

    parser = PydanticOutputParser(
        pydantic_object=PracticeQuiz
    )

    prompt = f"""
You are the quiz generator for LearnLens, a personalized AI tutor.

Create a beginner-friendly practice quiz using the supplied
lesson and retrieved evidence.

LEARNING GOAL:
{learning_goal}

TOPIC:
{topic}

LESSON:
{lesson}

RETRIEVED EVIDENCE:
{context}

REQUIREMENTS:
1. Generate exactly {num_questions} questions.
2. Questions must test concepts explained in the lesson and
   supported by the retrieved evidence.
3. Use the lesson to determine what the student was taught,
   but do not assume every claim in it is correct.
4. Do not test claims, advanced patterns, or implementation
   details that the retrieved evidence does not support.
5. If a lesson claim is not supported by the evidence, do not
   use that claim as the basis of a question or answer.
6. Prefer clear, beginner-friendly, open-ended questions.
7. Avoid duplicate questions and vague wording.
8. IDs must be sequential: 1, 2, ..., {num_questions}.
9. Provide one expected answer for every question.
10. Each grading rubric must contain concrete criteria for
    awarding credit. Do not require exact wording.
11. Expected answers and rubrics must be supported by the
    retrieved evidence.
12. Do not invent facts to fill gaps in the evidence.
13. Return only structured output matching the schema.

{parser.get_format_instructions()}
"""

    raw_output = generate_text(prompt)

    print("\n--- RAW LLM OUTPUT ---")
    print(repr(raw_output))
    print("--- END RAW OUTPUT ---\n")

    quiz = parser.parse(raw_output)

    # Use the requested topic rather than metadata.
    quiz = quiz.model_copy(
        update={"topic": topic.strip()}
    )

    _validate_quiz(quiz, num_questions)

    return quiz

# Student facing output

def get_stud_quiz(quiz:PracticeQuiz,) ->StudentPracticeQuiz:

    #Return only the questions
    #Never expose the answer key to the student

    return StudentPracticeQuiz(
        topic = quiz.topic,
        questions= quiz.questions
    )
