
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.database import SessionLocal
from backend.db.models import LearnerProfileDB, LearningProgressDB
from backend.learner.schemas import LearnerProfile, TopicMastery


# 1. CREATE LEARNER PROFILE
def create_learner_profile(
    learner_id: str,
    profile: LearnerProfile,
) -> LearnerProfileDB:
    with SessionLocal() as session:
        existing = session.get(LearnerProfileDB, learner_id)

        if existing:
            raise ValueError(f"Learner '{learner_id}' already exists.")

        learner = LearnerProfileDB(
            id=learner_id,
            learning_goal=profile.learning_goal,
            topic_mastery=[
                topic.model_dump() for topic in profile.topic_mastery
            ],
            strengths=profile.strengths,
            knowledge_gaps=profile.knowledge_gaps,
        )

        session.add(learner)
        session.commit()
        session.refresh(learner)

        return learner


# 2. GET LEARNER PROFILE
def get_learner_profile(learner_id: str) -> LearnerProfile | None:
    with SessionLocal() as session:
        learner = session.get(LearnerProfileDB, learner_id)

        if learner is None:
            return None

        return LearnerProfile(
            learning_goal=learner.learning_goal,
            topic_mastery=[
                TopicMastery.model_validate(item)
                for item in learner.topic_mastery
            ],
            strengths=learner.strengths,
            knowledge_gaps=learner.knowledge_gaps,
        )


# 3. SAVE UPDATED LEARNER PROFILE
def save_learner_profile(
    learner_id: str,
    profile: LearnerProfile,
) -> None:
    with SessionLocal() as session:
        learner = session.get(LearnerProfileDB, learner_id)

        if learner is None:
            raise ValueError(f"Learner '{learner_id}' was not found.")

        learner.learning_goal = profile.learning_goal
        learner.topic_mastery = [
            topic.model_dump() for topic in profile.topic_mastery
        ]
        learner.strengths = profile.strengths
        learner.knowledge_gaps = profile.knowledge_gaps

        # Replace JSON values so SQLAlchemy detects the update.
        session.commit()


# 4. RECORD TOPIC PROGRESS
def record_topic_progress(
    learner_id: str,
    profile: LearnerProfile,
    topic: str,
    feedback: str | None = None,
) -> None:
    with SessionLocal() as session:
        learner = session.get(LearnerProfileDB, learner_id)

        if learner is None:
            raise ValueError(f"Learner '{learner_id}' was not found.")

        mastery = next(
            (
                item
                for item in profile.topic_mastery
                if item.topic.strip().lower() == topic.strip().lower()
            ),
            None,
        )

        if mastery is None:
            raise ValueError(f"Topic '{topic}' was not found in the profile.")

        progress = session.scalar(
            select(LearningProgressDB).where(
                LearningProgressDB.learner_id == learner_id,
                LearningProgressDB.topic == mastery.topic,
            )
        )

        if progress is None:
            progress = LearningProgressDB(
                learner_id=learner_id,
                topic=mastery.topic,
                attempts=1,
            )
            session.add(progress)
        else:
            progress.attempts += 1

        progress.score = mastery.score
        progress.status = mastery.status
        progress.last_feedback = feedback

        session.commit()
