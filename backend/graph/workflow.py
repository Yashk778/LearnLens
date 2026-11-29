from langgraph.graph import StateGraph,START,END
from typing import TypedDict,Annotated
from backend.graph.state import LearnLensState
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
from pathlib import Path
from .nodes import (
    gen_diagnostic_node,
    collect_diagnostic_answers_node,
    build_profile_node,
    build_default_profile_node,
    gen_learning_path_node,
    teach_topic_node,
    verify_lesson_node,
    human_review_node,
    lesson_checkpoint_node,
    gen_quiz_node,
    collect_quiz_answers_node,
    evaluate_answers_node,
    update_profile_node,
    review_results_node,
    advance_to_topic_node,
)
from dotenv import load_dotenv

load_dotenv()


def choose_learning_mode(state:LearnLensState) -> str:
    if state.get("learning_mode") == 'personalized':
        return "personalized"

    return "direct"

def route_after_review(state:LearnLensState) ->str:
    # decide to approve or revise the lesson

    if state.get("review_decision") == "approve":
        return "approve"

    return "revise"


def route_after_learning_path(state):
    if state.get("completed"):
        return "end"
    return "teach"


def route_after_topic(state:LearnLensState) ->str:
    # check wehther learning path is complete

    if state.get("completed"):
        return "end"

    return "next_topic"

graph = StateGraph(LearnLensState)

# Add nodes
graph.add_node('gen_diagnostic_node',gen_diagnostic_node)
graph.add_node("collect_diagnostic_answers_node",collect_diagnostic_answers_node)
graph.add_node('build_profile_node',build_profile_node)
graph.add_node('build_default_profile_node',build_default_profile_node)
graph.add_edge("build_default_profile_node", "gen_learning_path_node")
graph.add_node('gen_learning_path_node',gen_learning_path_node)
graph.add_node('teach_topic_node',teach_topic_node)
graph.add_node('verify_lesson_node',verify_lesson_node)
graph.add_node("human_review_node", human_review_node)
graph.add_node('lesson_checkpoint_node', lesson_checkpoint_node)
graph.add_node('gen_quiz_node',gen_quiz_node)
graph.add_node("collect_quiz_answers_node", collect_quiz_answers_node)
graph.add_node('evaluate_answers_node',evaluate_answers_node)
graph.add_node('update_profile_node',update_profile_node)
graph.add_node('review_results_node',review_results_node)
graph.add_node('advance_to_topic_node',advance_to_topic_node)

# Add adges

graph.add_conditional_edges(
    START,
    choose_learning_mode,
    {
        "personalized":"gen_diagnostic_node",
        "direct":"build_default_profile_node"
    },
)

graph.add_edge("gen_diagnostic_node","collect_diagnostic_answers_node")

graph.add_edge("collect_diagnostic_answers_node","build_profile_node")
graph.add_edge("build_profile_node","gen_learning_path_node")

graph.add_conditional_edges(
    "gen_learning_path_node",
    route_after_learning_path,
    {
        "teach": "teach_topic_node",
        "end": END,
    },
)

graph.add_edge("teach_topic_node","verify_lesson_node")
graph.add_edge("verify_lesson_node","human_review_node")

graph.add_conditional_edges(
    'human_review_node',
    route_after_review,
    {'approve':'lesson_checkpoint_node','revise':'teach_topic_node'}
)
graph.add_edge("lesson_checkpoint_node", "gen_quiz_node")
graph.add_edge("gen_quiz_node","collect_quiz_answers_node")
graph.add_edge("collect_quiz_answers_node","evaluate_answers_node")
graph.add_edge("evaluate_answers_node","update_profile_node")
graph.add_edge("update_profile_node","review_results_node")
graph.add_edge("review_results_node","advance_to_topic_node")

graph.add_conditional_edges(
    'advance_to_topic_node',
    route_after_topic,
    {
        "next_topic": "teach_topic_node",
        "end": END,

    }
)

# Configure SQLite checkpointing
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_PATH = PROJECT_ROOT / "learnlens_checkpoints.sqlite"

connection = sqlite3.connect(
    str(CHECKPOINT_PATH),
    check_same_thread=False,
)

checkpointer = SqliteSaver(connection)
checkpointer.setup()

workflow = graph.compile(checkpointer=checkpointer)
