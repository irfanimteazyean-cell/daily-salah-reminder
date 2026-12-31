import os
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Asia/Dhaka")
TODOIST_TOKEN = os.getenv("TODOIST_API_TOKEN")

if not TODOIST_TOKEN:
    raise ValueError("Todoist API token is missing.")

today = datetime.now(TIMEZONE)
date_string = today.strftime("%d-%m-%Y")

prayer_url = f"https://api.aladhan.com/v1/timingsByCity/{date_string}"
response = requests.get(
    prayer_url,
    params={
        "city": "Dhaka",
        "country": "Bangladesh",
        "method": 1,
        "school": 1,
    },
    timeout=20,
)
response.raise_for_status()
prayer_data = response.json()

if prayer_data.get("code") != 200:
    raise RuntimeError("Could not retrieve prayer times.")

timings = prayer_data["data"]["timings"]
prayers = {
    "Fajr": timings["Fajr"],
    "Dhuhr": timings["Dhuhr"],
    "Asr": timings["Asr"],
    "Maghrib": timings["Maghrib"],
    "Isha": timings["Isha"],
}

headers = {
    "Authorization": f"Bearer {TODOIST_TOKEN}",
    "Content-Type": "application/json",
}

for prayer, prayer_time in prayers.items():
    prayer_time = prayer_time.split(" ")[0]
    prayer_datetime = datetime.strptime(
        f"{today.strftime('%Y-%m-%d')} {prayer_time}",
        "%Y-%m-%d %H:%M",
    ).replace(tzinfo=TIMEZONE)

    task_response = requests.post(
        "https://api.todoist.com/api/v1/tasks",
        headers=headers,
        json={
            "content": f"{prayer} Salah",
            "description": "Daily prayer reminder",
            "due_datetime": prayer_datetime.isoformat(),
        },
        timeout=20,
    )
    task_response.raise_for_status()
    task = task_response.json()

    reminder_response = requests.post(
        "https://api.todoist.com/api/v1/reminders",
        headers=headers,
        json={
            "task_id": task["id"],
            "reminder_type": "relative",
            "minute_offset": 0,
            "service": "push",
        },
        timeout=20,
    )
    reminder_response.raise_for_status()
    print(f"{prayer} reminder created: {prayer_time}")

print("All five prayer reminders created successfully.")
