from db import profiles_collection
from datetime import datetime


def create_default_user(user_id, cycle_length=None):

  if cycle_length is None:
    cycle_length = 28

  user_profile = {
    "user_id": user_id,
    "cycle_stats":{"avg_cycle_length": cycle_length, "cycle_count": 0},
    "learning_stage": "cold_start",
    "symptom_patterns": {"common_symptoms": []},
    "mood_patterns": {},
    "created_at": datetime.utcnow(),
    "last_updated": datetime.utcnow()

    }

  profiles.collection.insert_one(user_profile)
