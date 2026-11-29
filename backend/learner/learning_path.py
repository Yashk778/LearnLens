
from pydantic import BaseModel, Field

from backend.learner.schemas import LearnerProfile


class LearningPathItem(BaseModel):
    topic: str
    reason: str
    priority: int
    status: str


class LearningPath(BaseModel):
    learning_goal: str
    items: list[LearningPathItem] = Field(default_factory=list)


# # Explicit prerequisite relationships.
# # Add relationships here when they are relevant to your supported topics.
# PREREQUISITES: dict[str, list[str]] = {
#     "rag": ["embeddings", "vector databases"],
#     "vector databases": ["embeddings"],
# }

PREREQUISITES: dict[str, list[str]] = {}
STATUS_PRIORITY = {
    "unknown": 0,
    "not_learned": 1,
    "weak": 2,
    "moderate": 3,
    "strong": 4,
    "mastered": 5,
}


def generate_learning_path(
    learning_goal: str,
    profile: LearnerProfile,
) -> LearningPath:
    """
    Generate a personalized learning path using mastery status,
    mastery score, and explicitly defined prerequisites.
    """

    # 1. Validate the learning goal.
    if not isinstance(learning_goal, str) or not learning_goal.strip():
        raise ValueError("Learning goal cannot be empty.")

    if not isinstance(profile, LearnerProfile):
        raise TypeError("profile must be a LearnerProfile instance.")

    # 2. Validate topic data.
    topics = profile.topic_mastery

    if not topics:
        raise ValueError("Learner profile contains no topic mastery data.")

    topic_map = {}

    for topic in topics:
        name = topic.topic.strip()

        if not name:
            raise ValueError("Topic names cannot be empty.")

        if name.casefold() in topic_map:
            raise ValueError(f"Duplicate topic found: {name}")

        if not 0.0 <= topic.score <= 1.0:
            raise ValueError(f"Invalid mastery score for topic: {name}")

        if topic.status not in STATUS_PRIORITY:
            raise ValueError(
                f"Invalid mastery status for topic: {name}"
            )

        topic_map[name.casefold()] = topic

    # 3. Determine the priority of each topic.
    # Lower mastery scores are prioritized first.
    ordered = sorted(
        enumerate(topics),
        key=lambda pair: (
            STATUS_PRIORITY[pair[1].status],
            pair[1].score,
            pair[0],
        ),
    )

    ordered_names = [topic.topic.strip() for _, topic in ordered]

    # 4. Add explicit prerequisites before dependent topics.
    # Only prerequisites present in the learner's profile are included.
    final_order = []
    added = set()

    def add_topic(topic_name: str):
        key = topic_name.casefold()

        if key in added or key not in topic_map:
            return

        for prerequisite in PREREQUISITES.get(key, []):
            add_topic(prerequisite)

        added.add(key)
        final_order.append(topic_map[key])

    for name in ordered_names:
        add_topic(name)

    # 5. Explain why each topic is included.
    items = []

    for priority, topic in enumerate(final_order, start=1):
        status = topic.status

        if status == "unknown":
            reason = (
                "Your knowledge of this topic is unknown. "
                "Start with a short assessment or introduction."
            )
        elif status == "not_learned":
            reason = (
                "This topic has not been learned yet. "
                "Begin with the fundamentals."
            )
        elif status == "weak":
            reason = (
                "Your diagnostic indicates gaps in this topic. "
                "Review the concepts and practice them."
            )
        elif status == "moderate":
            reason = (
                "You have partial understanding. "
                "Reinforce the concepts before progressing."
            )
        elif status == "strong":
            reason = (
        "You demonstrated strong understanding. "
        "Skip detailed teaching unless review is needed."
            )
        else:  # mastered
            reason = (
        "You have demonstrated mastery of this topic. "
        "Move forward unless review is needed."
     )

        items.append(
            LearningPathItem(
                topic=topic.topic.strip(),
                reason=reason,
                priority=priority,
                status=status,
            )
        )

    return LearningPath(
        learning_goal=learning_goal.strip(),
        items=items,
    )
