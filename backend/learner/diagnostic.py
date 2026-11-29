from backend.rag.retrieval import retrieve
from backend.learner.schemas import DiagnosticQuestion, DiagnosticResponse
from backend.llm.client import generate_text
from langchain_core.output_parsers import PydanticOutputParser


parser = PydanticOutputParser(
    pydantic_object=DiagnosticResponse
)


def gen_diagnostic_qsn(
    learning_goal: str,
    use_student_material: bool = False,
    topic: str | None = None,
    learner_id: str | None = None,
    source_id: str | None = None,
) -> list[DiagnosticQuestion]:

    if not learning_goal.strip():
        raise ValueError("Learning goal cannot be empty.")

    knowledge_scope = (
        "student_material"
        if use_student_material
        else "built_in"
    )

    if knowledge_scope == "student_material":
        if not learner_id:
            raise ValueError(
                "learner_id is required for student-material diagnostics."
            )

        if not source_id:
            raise ValueError(
                "source_id is required for student-material diagnostics."
            )

    chunks = retrieve(
        query=learning_goal,
        top_k=5,
        knowledge_scope=knowledge_scope,
        topic=topic if knowledge_scope == "built_in" else None,
        learner_id=learner_id if knowledge_scope == "student_material" else None,
        source_id=source_id if knowledge_scope == "student_material" else None,
    )

    if not chunks:
        raise ValueError(
            f"No relevant content found in {knowledge_scope}."
        )

    context = "\n\n".join(
        chunk["text"] for chunk in chunks
    )

    prompt = f"""
You are creating a diagnostic assessment for a personalized AI tutor.

Learning goal: {learning_goal}

Use ONLY the learning content provided below.
Keep all questions strictly within the subject and topics
specified by the learning goal.
Do not introduce unrelated subjects or unsupported concepts.

Learning content:
{context}

Generate exactly 5 diagnostic questions.

Requirements:
- Assume the learner may be a complete beginner.
- Questions 1-3 must test fundamental understanding.
- Questions 4-5 must test simple real-world application.
- Use clear, simple language.
- Test understanding, not memorization.
- Do not include answers or explanations.
- Give each question a unique ID from 1 to 5.
- Return valid structured output only.

{parser.get_format_instructions()}
"""

    response = generate_text(prompt)
    parsed_response = parser.parse(response)

    if len(parsed_response.questions) != 5:
        raise ValueError("Expected exactly 5 diagnostic questions.")

    expected_ids = [1, 2, 3, 4, 5]
    actual_ids = [q.id for q in parsed_response.questions]

    if actual_ids != expected_ids:
        raise ValueError("Question IDs must be 1 through 5.")

    return parsed_response.questions