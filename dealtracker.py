# Free Food
import requests
from datetime import datetime
from dotenv import load_dotenv
import pytz
import os

# Dodgers teamId is 119
DODGERS_ID = 119

# Constants needed for Pushover App
load_dotenv()
PUSHOVER_USER_KEY = os.getenv("PUSHOVER")
PUSHOVER_API_KEY = os.getenv("API")

# Constants needed for Brevo Email Stuff
BREVO_API_KEY = os.getenv("BREVO")
BREVO_API_URL = "https://api.brevo.com/v3/contacts"
FROM_EMAIL = os.getenv("FROM")

# Gets email contacts from Brevo
def get_email_contacts():
    headers = {
        "accept": "application/json",
        "api-key": BREVO_API_KEY
    }

    # Pagination parameters
    params = {
        "limit": 50,   # number of contacts to fetch at once
        "offset": 0    # start at first contact
    }

    response = requests.get(BREVO_API_URL, headers=headers, params=params)

    if response.status_code == 200:
        data = response.json()
        contacts = data.get("contacts", [])
        print(f"Total contacts fetched: {len(contacts)}")
        return contacts
    else:
        print("Error:", response.status_code, response.text)
# -------------------------------------------------------------

# Gets today's Dodgers game info (gamePk is the key)
def get_todays_game():
    pst = pytz.timezone("America/Los_Angeles")
    pst_now = datetime.now(pst)
    today = pst_now.strftime("%Y-%m-%d")

    url = f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId={DODGERS_ID}&date={today}"
    resp = requests.get(url).json()

    dates = resp.get("dates", [])
    if not dates:
        return None

    games = dates[0]["games"]
    return games[0] if games else None
# -------------------------------------------------------------

 # Uses Brevo to send an email
def send_email(subject, body, to_emails):
    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "api-key": BREVO_API_KEY,
        "content-type": "application/json"
    }

    for email in to_emails:
        data = {
            "sender": {"email": FROM_EMAIL},
            "to": [{"email": email}],
            "subject": subject,
            "textContent": body
        }
        r = requests.post(url, headers=headers, json=data)
        if r.status_code >= 400:
            print(f"❌ Error sending to {email}: {r.text}")
        else:
            print(f"✅ Sent email to {email}")
# -------------------------------------------------------------

# Gets live feed for a specific game.
def get_live_game_data(gamePk):
    url = f"https://statsapi.mlb.com/api/v1.1/game/{gamePk}/feed/live"
    return requests.get(url).json()
# -------------------------------------------------------------

# Sends a notification to the Pushover App
def send_pushover(title, message):
    url = "https://api.pushover.net/1/messages.json"
    payload = {
        "token": PUSHOVER_API_KEY,
        "user": PUSHOVER_USER_KEY,
        "title": title,
        "message": message
    }
    r = requests.post(url, data=payload)
    r.raise_for_status()  # raise error if something goes wrong
# -------------------------------------------------------------

# --- MAIN ---
game = get_todays_game()
if not game:
    print("No Dodgers game today.")
    send_pushover("Dodgers Game Status", "No Dodgers game today.")
else:
    gamePk = game["gamePk"]
    live_data = get_live_game_data(gamePk)

    # Extract score + inning
    status = live_data["gameData"]["status"]["detailedState"]
    home_team = live_data["gameData"]["teams"]["home"]["name"]
    away_team = live_data["gameData"]["teams"]["away"]["name"]

    linescore = live_data.get("liveData", {}).get("linescore", {})
    current_inning = linescore.get("currentInning", None)
    inning_half = linescore.get("inningState", "")

    home_score = linescore.get("teams", {}).get("home", {}).get("runs", 0)
    away_score = linescore.get("teams", {}).get("away", {}).get("runs", 0)

    score_summary = f"{away_team} {away_score} - {home_team} {home_score}"

    # If Dodgers win at home, then email gets sent out to subscribers
    if status == "Final" and home_team == "Los Angeles Dodgers" and home_score > away_score:
        subject = f"Panda Deal Tomorrow"
        body = f"The Dodgers won at home!\n{score_summary}\nPanda $6 Deal tomorrow!"
        contacts = get_email_contacts()
        to_list = []
        for e in contacts:
            to_list.append(e['email'])
        send_email(subject, body, to_list)
        send_pushover("Dodgers Game Status", f"The Dodgers won at home!\n{score_summary}\nPanda $6 Deal tomorrow!")
    else:
        print(f"{away_team} {away_score} - {home_team} {home_score}")
        if current_inning:
            print(f"Inning: {inning_half} {current_inning}")
        print(f"Status: {status}")
        send_pushover("Dodgers Game Status", f"{away_team} {away_score} - {home_team} {home_score}\nStatus: {status}\n{home_team} is the home team.")