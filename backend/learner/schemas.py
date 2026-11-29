from pydantic import BaseModel,Field
from typing import TypedDict,Literal

#DiagnosticQuestion:generated questions
#DiagnosticAnswer: the learner's answer to a question.
#DiagnosticSubmission: the learning goal and submitted answers.
#TopicMastery: estimated understanding of a topic, with supporting evidence.
#LearnerProfile: the learner's strengths and knowledge gaps.

class DiagnosticQuestion(BaseModel):

    id:int

    question: str


class DiagnosticResponse(BaseModel):

    questions:list[DiagnosticQuestion]

class DiagnosticAnswer(BaseModel):
    question_id:int
    answer:str

class DiagnosticSubmission(BaseModel):
    learning_goal:str
    answers:list[DiagnosticAnswer]


class TopicMastery(BaseModel):
    topic: str
    score: float = Field(ge=0.0, le=1.0)
    status: Literal[
        "unknown",
        "not_learned",
        "weak",
        "moderate",
        "strong",
        "mastered",
    ]
    evidence: list[str] = Field(default_factory=list)


class LearnerProfile(BaseModel):

    learning_goal: str
    topic_mastery: list[TopicMastery] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    knowledge_gaps: list[str] = Field(default_factory=list)
