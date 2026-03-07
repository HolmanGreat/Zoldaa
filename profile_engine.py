from datetime import datetime
from db import logs_collection, profiles_collection
from cycle_analysis import calculate_cycle_lengths, average_cycle_length, detect_common_symptoms, determine_learning_stage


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



def update_user_profile(user_id):

    logs = list(logs_collection.find({"user_id": user_id}))

    if not logs:
        return

    cycle_lengths = calculate_cycle_lengths(logs)

    avg_cycle = average_cycle_length(cycle_lengths)

    if avg_cycle is None:
        avg_cycle = 28

    cycle_count = len(cycle_lengths)

    learning_stage = determine_learning_stage(cycle_count)

    symptoms = detect_common_symptoms(logs)

    profile_update = {

        "cycle_stats": {
            "avg_cycle_length": avg_cycle,
            "cycle_count": cycle_count
        },

        "learning_stage": learning_stage,

        "symptom_patterns": {
            "common_symptoms": symptoms
        },

        "last_updated": datetime.utcnow()
    }

    profiles_collection.update_one(
        {"user_id": user_id},
        {"$set": profile_update}
    )
