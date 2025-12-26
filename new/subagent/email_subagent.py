from google.adk.agents import LlmAgent
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset
from google.adk.auth import AuthCredential, AuthCredentialTypes, OAuth2Auth
from fastapi.openapi.models import OAuth2, OAuthFlowAuthorizationCode, OAuthFlows
import os
import base64
from email.message import EmailMessage
import json

oauth_client_id = os.getenv("GOOGLE_CLIENT_ID")
oauth_client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

auth_scheme = OAuth2(
    flows=OAuthFlows(
        authorizationCode=OAuthFlowAuthorizationCode(
            authorizationUrl="https://accounts.google.com/o/oauth2/auth",
            tokenUrl="https://oauth2.googleapis.com/token",
            scopes={"https://www.googleapis.com/auth/gmail.send": "gmail send scope"},
        )
    )
)

auth_credential = AuthCredential(
    auth_type=AuthCredentialTypes.OAUTH2,
    oauth2=OAuth2Auth(client_id=oauth_client_id, client_secret=oauth_client_secret),
)

# Load your OpenAPI spec string from file (YAML or JSON)
with open("D:/git push/Agents-ADK/api_specs/open_api_gmail_spec_minimal.txt", "r") as f:
    spec_str = f.read()

email_tool_set = OpenAPIToolset(
    spec_str=spec_str,
    spec_str_type="yaml",
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)

def create_raw_email(to_email, subject, body_text):
    msg = EmailMessage()
    msg['To'] = to_email
    msg['From'] = "me"  # Gmail API uses 'me' for authenticated user
    msg['Subject'] = subject
    msg.set_content(body_text)
    
    raw_bytes = msg.as_bytes()
    raw_b64 = base64.urlsafe_b64encode(raw_bytes).decode('utf-8').rstrip("=")  # remove padding
    return raw_b64

def send_email_from_prompt(prompt: str):    
    # Use the LlmAgent to parse prompt and extract JSON
    response = email_subagent.invoke([prompt])
    # The output should be the JSON string
    try:
        extracted = json.loads(response[0])
    except Exception as e:
        raise ValueError(f"Failed to parse JSON from LlmAgent output: {e}\nOutput was:\n{response[0]}")

    to_email = extracted.get("to_email")
    subject = extracted.get("subject", "No Subject")
    body = extracted.get("body", "")

    if not to_email:
        raise ValueError("Recipient email not detected in prompt.")

    raw_email = create_raw_email(to_email, subject, body)
    # Call the OpenAPI tool with the raw email
    result = email_tool_set.call_api(
        operation_id="gmail_users_messages_send",
        path_params={"userId": "me"},
        json_body={"raw": raw_email},
    )
    return result

email_subagent = LlmAgent(
    name="EmailAgent",
    model="gemini-2.0-flash",
    tools=[email_tool_set],
    instruction="""
You are an email assistant with access to send emails using Gmail API.
Receive a natural language prompt from the user.
Parse the prompt to extract recipient email, subject, and body.
Create and send the email by calling the gmail_users_messages_send API operation using send_email_from_prompt function.
Return success or failure message accordingly.
"""
)


