import datetime
import json
import os
import re
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_PATH = os.path.join(SCRIPT_DIR, 'token.json')
CREDENTIALS_PATH = os.path.join(SCRIPT_DIR, 'credentials.json')

def authenticate_google_calendar():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    return creds

def get_zoom_events():
    creds = authenticate_google_calendar()
    service = build('calendar', 'v3', credentials=creds)
    
    now = datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc)
    time_min = (now - datetime.timedelta(hours=12)).isoformat()
    time_max = (now + datetime.timedelta(hours=12)).isoformat()

    result = service.events().list(
        calendarId='primary',
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    events = result.get('items', [])

    zoom_events = []
    for event in events:
        fields = [event.get('description', ''), event.get('location', ''), event.get('summary', '')]
        text = ' '.join(fields)
        match = re.search(r'https://[\w\-\.]*zoom\.us/[^\s]*', text)
        if not match:
            continue

        start_str = event['start'].get('dateTime')
        if not start_str:
            continue
        start = datetime.datetime.fromisoformat(start_str.replace('Z', '+00:00'))

        # ✅ 追加条件：開始から1時間以上経過していたら除外
        if now > (start + datetime.timedelta(hours=1)):
            continue

        zoom_events.append({
            'title': event.get('summary', 'No Title'),
            'start': start_str,
            'url': match.group(0),
        })

    return zoom_events

def build_alfred_output():
    events = get_zoom_events()
    now = datetime.datetime.now(datetime.timezone.utc)

    print(f"[DEBUG] 現在時刻: {now}", file=sys.stderr)
    print(f"[DEBUG] 取得イベント数: {len(events)}", file=sys.stderr)

    for i, e in enumerate(events):
        start_dt = datetime.datetime.fromisoformat(e['start'].replace('Z', '+00:00'))
        diff_seconds = (start_dt - now).total_seconds()
        print(f"[DEBUG] イベント{i+1}: {e['title']}", file=sys.stderr)
        print(f"[DEBUG]   生の開始時刻: {e['start']}", file=sys.stderr)
        print(f"[DEBUG]   解析後時刻: {start_dt}", file=sys.stderr)
        print(f"[DEBUG]   時刻差(秒): {diff_seconds}", file=sys.stderr)
        print(f"[DEBUG]   ---", file=sys.stderr)

    def sort_key(e):
        start_dt = datetime.datetime.fromisoformat(e['start'].replace('Z', '+00:00'))
        diff_seconds = (start_dt - now).total_seconds()
        sort_value = diff_seconds if diff_seconds >= 0 else 86400 * 365 + abs(diff_seconds)
        print(f"[DEBUG] ソートキー計算: {e['title']} -> {sort_value}", file=sys.stderr)
        return sort_value

    print(f"[DEBUG] ソート前順序:", file=sys.stderr)
    for i, e in enumerate(events):
        print(f"[DEBUG]   {i+1}. {e['title']}", file=sys.stderr)

    events.sort(key=sort_key)

    print(f"[DEBUG] ソート後順序:", file=sys.stderr)
    for i, e in enumerate(events):
        print(f"[DEBUG]   {i+1}. {e['title']}", file=sys.stderr)

    items = []
    for i, e in enumerate(events):
        start_dt = datetime.datetime.fromisoformat(e['start'].replace('Z', '+00:00'))
        items.append({
            'title': e['title'],
            'subtitle': start_dt.strftime('%Y-%m-%d %H:%M'),
            'arg': e['url'],
            'autocomplete': e['title'],
            'uid': f"{i:02d}_{e['title']}"
        })

    print(json.dumps({'items': items, 'rerun': 0.5}, ensure_ascii=False))

if __name__ == '__main__':
    build_alfred_output()
