from collections import Counter
from datetime import datetime


# Function to calculate cycle lengths 
def calculate_cycle_lengths(logs):
  cycle_starts= []

  for log in logs:
    if log.get("period starts") is True:
      cycle_starts.append(log["date"])

  cycle_lengths = []

  for i in range(1, len(cycle_starts)):
    d1 = datetime.fromisoformat(cycle_starts[i-1])
    d2 = datetime.fromisoformat(cycle_starts[i])

    length = (d2 - d1).days
    cycle_lengths.append(length)
    
  return cycle_lengths


# Function to determine cycle length average
def average_cycle_length(cycle_lengths):

    if not cycle_lengths:
        return None

    return round(sum(cycle_lengths) / len(cycle_lengths))


# Function to determine common symptoms
def detect_common_symptoms(logs):

    symptoms = []

    for log in logs:
        symptoms.extend(log.get("symptoms", []))

    counts = Counter(symptoms)

    return [s for s, c in counts.items() if c >= 5]


# Function to help system determine its learning stage of user from user profile
def determine_learning_stage(cycle_count):

    if cycle_count == 0:
        return "cold_start"

    if cycle_count < 3:
        return "learning"

    return "personalized"
