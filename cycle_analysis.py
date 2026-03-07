from datetime import datetime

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
  p
