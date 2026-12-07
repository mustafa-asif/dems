from dotenv import load_dotenv

load_dotenv()  # before the imports below, which read environment variables

import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg.errors import ForeignKeyViolation
from pydantic import BaseModel, Field

from . import model
from .auth import check_password, current_user, make_token
from .db import pool, query

Category = Literal["Wildfires", "Severe Storms", "Volcanoes", "Floods", "Sea and Lake Ice", "Earthquakes"]
Severity = Literal["Low", "Medium", "High", "Critical"]
Status = Literal["Active", "Contained", "Resolved"]


@asynccontextmanager
async def lifespan(app):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="DEMS API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def audit(username, action, details=""):
    query("insert into audit_logs (username, action, details) values (%s, %s, %s)",
          (username, action, details))


def one_or_404(rows, what):
    if not rows:
        raise HTTPException(404, f"{what} not found")
    return rows[0]


@app.get("/api/health")
def health():
    return {"ok": True}


# ---------- auth ----------

class Login(BaseModel):
    username: str
    password: str


@app.post("/api/login")
def login(body: Login):
    rows = query("select password_hash from users where username = %s", (body.username,))
    if not rows or not check_password(body.password, rows[0]["password_hash"]):
        raise HTTPException(401, "Wrong username or password")
    audit(body.username, "login")
    return {"token": make_token(body.username), "username": body.username}


# ---------- incidents (anyone can view; logged-in users can change) ----------

class IncidentIn(BaseModel):
    title: str = Field(min_length=1)
    category: Category
    severity: Severity = "Medium"
    status: Status = "Active"
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    occurred_on: date | None = None


class IncidentUpdate(BaseModel):
    severity: Severity | None = None
    status: Status | None = None


@app.get("/api/incidents")
def list_incidents(status: Status | None = None):
    if status:
        return query("select * from incidents where status = %s order by occurred_on desc, id desc", (status,))
    return query("select * from incidents order by occurred_on desc, id desc")


@app.post("/api/incidents", status_code=201)
def create_incident(body: IncidentIn, user: str = Depends(current_user)):
    row = query(
        """insert into incidents (title, category, severity, status, latitude, longitude, occurred_on)
           values (%s, %s, %s, %s, %s, %s, coalesce(%s, current_date)) returning *""",
        (body.title, body.category, body.severity, body.status, body.latitude, body.longitude, body.occurred_on),
    )[0]
    audit(user, "create incident", f"#{row['id']} {row['title']}")
    return row


@app.patch("/api/incidents/{incident_id}")
def update_incident(incident_id: int, body: IncidentUpdate, user: str = Depends(current_user)):
    row = one_or_404(query(
        """update incidents set severity = coalesce(%s, severity), status = coalesce(%s, status)
           where id = %s returning *""",
        (body.severity, body.status, incident_id),
    ), "Incident")
    audit(user, "update incident", f"#{incident_id} severity={row['severity']} status={row['status']}")
    return row


@app.delete("/api/incidents/{incident_id}", status_code=204)
def delete_incident(incident_id: int, user: str = Depends(current_user)):
    row = one_or_404(query("delete from incidents where id = %s returning title", (incident_id,)), "Incident")
    audit(user, "delete incident", f"#{incident_id} {row['title']}")


# ---------- volunteers (logged-in users only: contains phone numbers) ----------

class VolunteerIn(BaseModel):
    name: str = Field(min_length=1)
    phone: str | None = None
    skill: str | None = None


class Deploy(BaseModel):
    incident_id: int | None  # null = recall the volunteer


@app.get("/api/volunteers")
def list_volunteers(user: str = Depends(current_user)):
    return query(
        """select v.*, i.title as incident_title
           from volunteers v left join incidents i on i.id = v.incident_id
           order by v.name"""
    )


@app.post("/api/volunteers", status_code=201)
def create_volunteer(body: VolunteerIn, user: str = Depends(current_user)):
    row = query("insert into volunteers (name, phone, skill) values (%s, %s, %s) returning *",
                (body.name, body.phone, body.skill))[0]
    audit(user, "add volunteer", f"#{row['id']} {row['name']}")
    return row


@app.patch("/api/volunteers/{volunteer_id}/deploy")
def deploy_volunteer(volunteer_id: int, body: Deploy, user: str = Depends(current_user)):
    try:
        row = one_or_404(query("update volunteers set incident_id = %s where id = %s returning *",
                               (body.incident_id, volunteer_id)), "Volunteer")
    except ForeignKeyViolation:
        raise HTTPException(400, "Incident does not exist")
    action = f"to incident #{body.incident_id}" if body.incident_id else "recalled"
    audit(user, "deploy volunteer", f"#{volunteer_id} {row['name']} {action}")
    return row


@app.delete("/api/volunteers/{volunteer_id}", status_code=204)
def delete_volunteer(volunteer_id: int, user: str = Depends(current_user)):
    row = one_or_404(query("delete from volunteers where id = %s returning name", (volunteer_id,)), "Volunteer")
    audit(user, "remove volunteer", f"#{volunteer_id} {row['name']}")


# ---------- resources ----------

class ResourceUpdate(BaseModel):
    quantity: int = Field(ge=0)


@app.get("/api/resources")
def list_resources():
    return query("select * from resources order by name")


@app.patch("/api/resources/{resource_id}")
def update_resource(resource_id: int, body: ResourceUpdate, user: str = Depends(current_user)):
    row = one_or_404(query("update resources set quantity = %s where id = %s returning *",
                           (body.quantity, resource_id)), "Resource")
    audit(user, "update resource", f"{row['name']} = {row['quantity']} {row['unit']}")
    return row


# ---------- prediction (public) ----------

class PredictIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    month: int = Field(ge=1, le=12)


@app.post("/api/predict")
def predict(body: PredictIn):
    return model.predict(body.latitude, body.longitude, body.month)


# ---------- audit log ----------

@app.get("/api/audit-logs")
def list_audit_logs(user: str = Depends(current_user)):
    return query("select * from audit_logs order by created_at desc, id desc limit 200")
