import os
import uuid
from datetime import timedelta
from django.conf import settings
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.credentials import Credentials


def create_meet(req):
    if 'PYTHONANYWHERE_DOMAIN' in os.environ:
        os.environ.setdefault('https_proxy', 'http://proxy.server:3128')

    creds = Credentials.from_authorized_user_file(str(settings.BASE_DIR / 'token.json'))
    response = AuthorizedSession(creds).post(
        'https://www.googleapis.com/calendar/v3/calendars/primary/events',
        params={'conferenceDataVersion': 1, 'sendUpdates': 'all'},
        json={
            'summary': f'SkillConnect: {req.requested_skill.skill_name}',
            'start': {'dateTime': req.scheduled_at.isoformat()},
            'end': {'dateTime': (req.scheduled_at + timedelta(hours=1)).isoformat()},
            'attendees': [{'email': req.sender.email}, {'email': req.receiver.email}],
            'conferenceData': {'createRequest': {
                'requestId': uuid.uuid4().hex,
                'conferenceSolutionKey': {'type': 'hangoutsMeet'},
            }},
        },
        timeout=30,
    )
    if not response.ok:
        raise Exception(response.text)
    return response.json().get('hangoutLink', '')