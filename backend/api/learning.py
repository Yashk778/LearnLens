
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from langgraph.types import Command

from backend.rag.vectorstore import collection
from backend.graph.workflow import workflow


router = APIRouter(prefix="/api/learn", tags=["Learning"])


class StartLearningRequest(BaseModel):
    learner_id: str
    learning_goal: str
    learning_mode: Literal["personalized", "direct"] = "personalized"
    knowledge_scope: Literal["built_in", "student_material"] = "built_in"
    source_id: str | None = None


class ResumeLearningRequest(BaseModel):
    resume_value: Any


def format_result(result: dict, session_id: str) -> dict:
    interrupts = result.get("__interrupt__", [])

    state = {
        key: value
        for key, value in result.items()
        if key != "__interrupt__"
    }

    return {
        "session_id": session_id,
        "state": jsonable_encoder(state),
        "interrupts": jsonable_encoder([
            getattr(item, "value", item)
            for item in interrupts
        ]),
        "paused": bool(interrupts),
    }


def validate_student_source(
    learner_id: str,
    source_id: str,
) -> None:
    result = collection.get(
        where={
            "$and": [
                {"knowledge_scope": "student_material"},
                {"learner_id": learner_id},
                {"source_id": source_id},
            ]
        },
        include=[],
    )

    if not result.get("ids"):
        raise HTTPException(
            status_code=404,
            detail=(
                "The selected learning material was not found "
                "for this learner."
            ),
        )


@router.post("/start")
def start_learning(request: StartLearningRequest):
    learner_id = request.learner_id.strip()
    learning_goal = request.learning_goal.strip()

    if not learner_id:
        raise HTTPException(
            status_code=400,
            detail="learner_id cannot be empty.",
        )

    if not learning_goal:
        raise HTTPException(
            status_code=400,
            detail="learning_goal cannot be empty.",
        )

    if request.knowledge_scope == "student_material":
        if not request.source_id or not request.source_id.strip():
            raise HTTPException(
                status_code=400,
                detail=(
                    "source_id is required when using student material."
                ),
            )

        source_id = request.source_id.strip()

        validate_student_source(
            learner_id=learner_id,
            source_id=source_id,
        )
    else:
        source_id = None

    session_id = str(uuid4())

    config = {
        "configurable": {
            "thread_id": session_id,
        }
    }

    initial_state = {
        "learner_id": learner_id,
        "learning_goal": learning_goal,
        "learning_mode": request.learning_mode,
        "knowledge_scope": request.knowledge_scope,
        "source_id": source_id,
        "current_topic_index": 0,
        "submitted_answers": [],
        "review_feedback": "",
        "completed": False,
    }

    try:
        result = workflow.invoke(
            initial_state,
            config=config,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to start learning session: {exc}",
        ) from exc

    return format_result(result, session_id)


@router.post("/{session_id}/resume")
def resume_learning(
    session_id: str,
    request: ResumeLearningRequest,
):
    config = {
        "configurable": {
            "thread_id": session_id,
        }
    }

    resume_value = request.resume_value

    # Validate the decision only when this is a lesson-review response.
    # Other interrupt payloads, such as quiz answers, remain unchanged.
    # if isinstance(resume_value, dict) and "decision" in resume_value:
    #     decision = resume_value.get("decision")

    #     if decision not in {"approve", "revise"}:
    #         raise HTTPException(
    #             status_code=400,
    #             detail=(
    #                 "Invalid lesson review decision. "
    #                 "Use 'approve' or 'revise'."
    #             ),
    #         )

    #     resume_value = {
    #         **resume_value,
    #         "decision": decision,
    #         "feedback": resume_value.get("feedback", ""),
    #     }

    try:
        result = workflow.invoke(
            Command(resume=resume_value),
            config=config,
        )
    except ValueError as exc:
        # Keep validation failures visible instead of silently
        # continuing with an invalid graph state.
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return format_result(result, session_id)
