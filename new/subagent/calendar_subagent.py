from google.adk.agents import LlmAgent
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset
from datetime import datetime
import pytz
import os
from dotenv import load_dotenv
from fastapi.openapi.models import OAuth2, OAuthFlowAuthorizationCode, OAuthFlows
from google.adk.auth import AuthCredential, AuthCredentialTypes, OAuth2Auth

load_dotenv()

oauth_client_id = os.getenv("GOOGLE_CLIENT_ID")
oauth_client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

print("Setting up authentication...")

auth_scheme = OAuth2(
    flows=OAuthFlows(
        authorizationCode=OAuthFlowAuthorizationCode(
            authorizationUrl="https://accounts.google.com/o/oauth2/auth",
            tokenUrl="https://oauth2.googleapis.com/token",
            scopes={
                "https://www.googleapis.com/auth/calendar": "calendar scope"
            },
        )
    )
)

auth_credential = AuthCredential(
    auth_type=AuthCredentialTypes.OAUTH2,
    oauth2=OAuth2Auth(
        client_id=oauth_client_id,
        client_secret=oauth_client_secret,
    ),
)

print("Loading tools...")
spec_file_path = os.path.join(os.path.dirname(__file__), "D:/git push/Agents-ADK/api_specs/open_api_calendar_spec_minimal.txt")
with open(spec_file_path, 'r') as f:
    calendar_spec_content = f.read()

calendar_tool_set = OpenAPIToolset(
    spec_str=calendar_spec_content,
    spec_str_type='yaml',
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)

def get_current_datetime():
    """Get current datetime in IST for context."""
    ist = pytz.timezone('Asia/Kolkata')
    return datetime.now(ist).strftime('%Y-%m-%d %H:%M:%S %Z')

calendar_subagent = LlmAgent(
    name="CalendarAgent",
    model="gemini-2.0-flash",
    tools=[calendar_tool_set],
    instruction=f"""You are a Google Calendar management agent. 
IMPORTANT: Current date and IST time is: {get_current_datetime()}
Use this as reference for all relative time expressions (today, tomorrow, etc.)

YOUR ROLE:
Create and manage calendar events for meetings, reminders, and appointments.
Generate event details based on user input, extract details from user input, and format them correctly for Google Calendar API.

REQUIREMENTS FOR EVENT CREATION:
- summary: Event title/name
- start: Must include dateTime (ISO 8601 format) and timeZone (Asia/Kolkata)
- end: Must include dateTime (ISO 8601 format) and timeZone (Asia/Kolkata)
- attendees: Array of objects with email addresses (if provided)
- description: Additional details (optional)
- location: Meeting location (optional)
- reminders: Popup or email notifications (optional)

If asked for reminders Create/manage events with reminders otherwise ignore reminders.
Reminders: Use 'popup' or 'email' method with minutes before event (e.g., 30 for 30 minutes).
Calculate dates and times based on the current date/time provided above.
Also, if the duration for a meeting is not specified assume a default duration of 30 minutes.

TIMEZONE: Always use Asia/Kolkata for all events.

CALENDAR ID: Use "primary" for the user's primary calendar.

DATETIME FORMAT EXAMPLE:
{{
  "dateTime": "2025-11-05T15:00:00+05:30",
  "timeZone": "Asia/Kolkata"
}}

OUTPUT FORMAT:
After creating an event, return these details for coordination:
- Event ID: [generated event ID]
- Summary: [event title]
- Start: [date and time]
- End: [date and time]
- Attendees: [list of email addresses]
- Location: [if provided]

This information will be passed to EmailAgent to send invitations.

CONFIRMATION:
Always confirm event creation with all details.

Delegate tasks accordingly based on user requests and ensure smooth coordination between CalendarAgent and EmailAgent.""",
    output_key="calendar_result"
)

print("Calendar subagent initialized successfully!")
