from db import logs_collection
from cycle_phase_detection import get_current_phase
from profile_engine import update_user_profile
from datetime import datetime


def save_daily_log(user_id, data):

    phase = get_current_phase(user_id)

    log = {

        "user_id": user_id,
        "date": datetime.utcnow().isoformat(),

        "mood": data.get("mood"),
        "energy": data.get("energy"),
        "sleep": data.get("sleep"),
        "stress": data.get("stress"),

        "symptoms": data.get("symptoms", []),

        "period_start": data.get("period_start", False),

        "cycle_phase": phase
    }

    logs_collection.insert_one(log)

    update_user_profile(user_id)
