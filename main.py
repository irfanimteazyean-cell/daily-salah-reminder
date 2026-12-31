import os
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Asia/Dhaka")
TODOIST_TOKEN = os.getenv("TODOIST_API_TOKEN")

if not TODOIST_TOKEN:
    raise ValueError("TODOIST_API_TOKEN is missing.")

today = datetime.now(TIMEZONE)
date_string = today.strftime("%d-%m-%Y")
today_iso = today.strftime("%Y-%m-%d")

headers = {
    "Authorization": f"Bearer {TODOIST_TOKEN}",
    "Content-Type": "application/json",
}

# Get prayer times from AlAdhan
url = f"https://api.aladhan.com/v1/timingsByCity/{date_string}"
response = requests.get(
    url,
    params={
        "city": "Dhaka",
        "country": "Bangladesh",
        "method": 1,
        "school": 1,
    },
    timeout=30,
)
response.raise_for_status()
data = response.json()

if data.get("code") != 200:
    raise RuntimeError("Could not retrieve prayer times.")

timings = data["data"]["timings"]
prayers = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

# Check existing tasks to prevent duplicates
existing_tasks = []
cursor = None

while True:
    params = {"limit": 200}
    if cursor:
        params["cursor"] = cursor

    result = requests.get(
        "https://api.todoist.com/api/v1/tasks",
        headers=headers,
        params=params,
        timeout=30,
    )
    result.raise_for_status()
    page = result.json()

    existing_tasks.extend(page.get("results", []))
    cursor = page.get("next_cursor")
    if not cursor:
        break

for prayer in prayers:
    task_name = f"{prayer} Salah ({today_iso})"

    already_exists = any(
        task.get("content") == task_name
        for task in existing_tasks
    )

    if already_exists:
        print(f"{task_name} already exists. Skipping.")
        continue

    prayer_time = timings[prayer].split(" ")[0]
    prayer_datetime = datetime.strptime(
        f"{today_iso} {prayer_time}",
        "%Y-%m-%d %H:%M",
    ).replace(tzinfo=TIMEZONE)

    # Create Todoist task
    task_response = requests.post(
        "https://api.todoist.com/api/v1/tasks",
        headers=headers,
        json={
            "content": task_name,
            "description": "Daily Salah reminder",
            "due_datetime": prayer_datetime.isoformat(),
        },
        timeout=30,
    )
    task_response.raise_for_status()
    task = task_response.json()

    # Add notification at the task's due time
    reminder_response = requests.post(
        "https://api.todoist.com/api/v1/reminders",
        headers=headers,
        json={
            "task_id": task["id"],
            "reminder_type": "relative",
            "minute_offset": 0,
            "service": "push",
        },
        timeout=30,
    )
    reminder_response.raise_for_status()
    print(f"{prayer} reminder created: {prayer_time}")

print("Daily Salah reminders completed.")
