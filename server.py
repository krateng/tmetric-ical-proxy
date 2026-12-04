# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "fastapi>=0.165.1",
#     "ical>=14.3.1",
#     "pydantic>=2.14.4",
#     "pyyaml>=6.0.4",
#     "requests>=2.34.2",
#     "uvicorn>=0.55.0",
# ]
# ///
import requests
import yaml
from pprint import pprint
from pydantic import BaseModel, TypeAdapter
from ical.calendar import Calendar
from ical.event import Event
from ical.calendar_stream import IcsCalendarStream
from enum import Enum
from datetime import date, datetime, time, timedelta
from fastapi import FastAPI, Response, HTTPException
import uvicorn
import os

TMETRIC_TOKEN: str = os.environ["TMETRIC_TOKEN"]
SERVER_TOKEN: str = os.environ["OWN_TOKEN"]

class TMetricWorkspace(BaseModel):
    id: int
    name: str
    role: str

class TMetricCurrentUser(BaseModel):
    id: int
    name: str
    activeAccountId: int
    accounts: list[TMetricWorkspace]
    
class TMetricPolicy(BaseModel):
    name: str

class TMetricStatus(str, Enum):
    APPROVED = 'Approved'
    
    
class TMetricTimeOff(BaseModel):
    startDate: str
    endDate: str
    hours: float
    policy: TMetricPolicy
    status: TMetricStatus
    workdays: int
    
    
    
def get_user(token: str) -> TMetricCurrentUser:
    response = requests.get("https://app.tmetric.com/api/v3/user",
        headers={
            "Authorization": f"Bearer {token}"
        }
    ).json()
    return TMetricCurrentUser.model_validate(response)


def get_timeoff(workspace_id: int, user_id: int, token: str) -> list[TMetricTimeOff]:

    response = requests.get(
        f"https://app.tmetric.com/api/v3/accounts/{workspace_id}/timeoff/requests",
        headers={
            "Authorization": f"Bearer {token}"
        }
    ).json()
    timeoff_list_adapter = TypeAdapter(list[TMetricTimeOff])
    return timeoff_list_adapter.validate_python(response)

def date_transform(tmetric_in: str) -> str:
    (y, m, d) = tmetric_in.split("-")
    return date(int(y), int(m), int(d))

def generate_event(timeoff: TMetricTimeOff, workspace_name: str) -> Event:
    name = f"{workspace_name}: {timeoff.policy.name}"
    start = date_transform(timeoff.startDate)
    # ical end date is exclusive
    end = date_transform(timeoff.endDate) + timedelta(days=1)
    if timeoff.startDate == timeoff.endDate:
        event = Event(summary=name, start=start)
    else:
        event = Event(summary=name, start=start, end=end)
    
    return event

def full_chain(token: str) -> str:
    user_info = get_user(token)
    activeWorkspace = [a for a in user_info.accounts if a.id == user_info.activeAccountId][0]
    timeoffs = get_timeoff(activeWorkspace.id, user_info.id, token)
    approved_timeoffs = [t for t in timeoffs if t.status == TMetricStatus.APPROVED]
    
    cal = Calendar()
    for timeoff in timeoffs:
        cal.events.append(generate_event(timeoff, activeWorkspace.name))
        
    return cal

def to_crlf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\n", "\r\n")
    
def token_from_config():
    with open("config.yaml") as file:
        data = yaml.safe_load(file)
        token = data["token"]
    
    return token  
    
def test():
    token = token_from_config()
    cal = full_chain(token)

    with open("calendar.ics", "w") as file:
        file.write(IcsCalendarStream.calendar_to_ics(cal))
    
app = FastAPI()

@app.api_route("/timeoff.ics", methods=["GET", "HEAD"])
def get_calendar(token: str) -> Response:
    if token != SERVER_TOKEN:
        raise HTTPException(status_code=403)

    cal = full_chain(TMETRIC_TOKEN)
    body = IcsCalendarStream.calendar_to_ics(cal)
    body = to_crlf(body)
    return Response(body, media_type="text/calendar; charset=utf-8")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=4242)
