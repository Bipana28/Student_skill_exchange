import uuid
from datetime import timedelta
from django.conf import settings
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

def create_meet(req):
    creds = Credentials.from_authorized_user_file(str(settings.BASE_DIR / 'token.json'))
    service = build('calendar', 'v3', credentials=creds)
    event = service.events().insert(
        calendarId='primary', conferenceDataVersion=1, sendUpdates='all',
        body={
            'summary': f'SkillConnect: {req.requested_skill.skill_name}',
            'start': {'dateTime': req.scheduled_at.isoformat()},
            'end': {'dateTime': (req.scheduled_at + timedelta(hours=1)).isoformat()},
            'attendees': [{'email': req.sender.email}, {'email': req.receiver.email}],
            'conferenceData': {'createRequest': {
                'requestId': uuid.uuid4().hex,
                'conferenceSolutionKey': {'type': 'hangoutsMeet'},
            }},
        },
    ).execute()
    return event.get('hangoutLink', '')