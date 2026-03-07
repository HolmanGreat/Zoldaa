from db import logs_collection
from datetime import datetime

# Function to get data of when last period commenced
def get_last_period_start(user_id):

    log = logs_collection.find_one(
        {
            "user_id": user_id,
            "period_start": True
        },
        sort=[("date", -1)]
    )

    if log:
        return datetime.fromisoformat(log["date"])

    return None


# Function to calculate current period cycle day
def get_cycle_day(user_id):

    last_period = get_last_period_start(user_id)

    if not last_period:
        return None

    today = datetime.utcnow()

    return (today - last_period).days + 1


# Function to estimate day of ovulation
def estimate_ovulation_day(avg_cycle_length):

    return int(avg_cycle_length - 14)


# Function to detect cycle phase
def detect_cycle_phase(cycle_day, cycle_length):

    if cycle_day is None:
        return "unknown"

    ovulation_day = estimate_ovulation_day(cycle_length)

    menstrual_end = 5
    follicular_end = ovulation_day - 1
    luteal_start = ovulation_day + 1

    if cycle_day <= menstrual_end:
        return "menstrual"

    if cycle_day <= follicular_end:
        return "follicular"

    if cycle_day == ovulation_day:
        return "ovulation"

    if cycle_day >= luteal_start:
        return "luteal"

    return "unknown"


# Function to determine current period cycle phase of user
from db import profiles_collection


def get_current_phase(user_id):

    profile = profiles_collection.find_one({"user_id": user_id})

    if profile:
        cycle_length = profile["cycle_stats"].get("avg_cycle_length", 28)
    else:
        cycle_length = 28

    cycle_day = get_cycle_day(user_id)

    phase = detect_cycle_phase(cycle_day, cycle_length)

    return phase


