# DEMS — Disaster & Emergency Management System

A dashboard for tracking disasters, volunteers and relief stock, with a machine-learning model
that predicts the likely **type** of disaster for a place and month.

| Part | Folder | Built with |
|---|---|---|
| Data science | `ml/` | pandas, scikit-learn, Jupyter |
| Backend API | `backend/` | FastAPI, PostgreSQL (Supabase) |
| Frontend | `frontend/` | React, Vite, Leaflet |

## What it does

- **Incidents:** world map and list of disasters. Anyone can view; a logged-in admin can report new
  ones (click the map), change status, or delete them.
- **Predict:** click anywhere on the map and pick a month. The model shows the probability of each
  disaster type *if* one is reported there. It does not predict whether a disaster will happen.
- **Resources:** relief stock (water, food, tents, …). Admins update quantities.
- **Volunteers** (admin only): add volunteers and deploy them to active incidents.
- **Audit log** (admin only): every change, who made it and when.

## The data and model (`ml/`)

`ml/data/processed/disasters.csv` holds 19,565 real events from 2002–2025:

| Type | Events | Source |
|---|---|---|
| Wildfires | 12,365 | NASA EONET |
| Earthquakes | 3,577 | USGS (magnitude 6+) |
| Severe Storms | 2,142 | NASA EONET |
| Volcanoes | 816 | NASA EONET |
| Floods | 512 | NASA EONET |
| Sea and Lake Ice | 153 | NASA EONET |

`ml/analysis.ipynb` explores the data and compares four models on latitude, longitude and month.
Random Forest wins: **macro F1 0.84** (5-fold CV 0.845 ± 0.013), against 0.13 for always guessing
"Wildfires". `ml/train.py` retrains it on all the data and saves `backend/app/model.joblib`.

Known limits: NASA's wildfire and flood records are sparse before 2014; floods are the hardest
type to predict (F1 0.52); far from past events the model's answers are guesses.

```
cd ml
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python fetch_data.py              # optional: re-download the raw data (slow) and rebuild the CSV
python train.py                   # retrain the model used by the backend
```

Open `analysis.ipynb` in VS Code and choose the `ml/.venv` kernel.

## Run it locally

You need Python 3.12, Node 20+, and a PostgreSQL database (a free Supabase project, see below).

**Backend**

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env            # then fill in the values in .env
python -m app.seed                # creates tables, the admin user and demo data
uvicorn app.main:app --reload     # http://localhost:8000, API docs at /docs
```

**Frontend**

```
cd frontend
npm install
copy .env.example .env
npm run dev                       # http://localhost:5173
```

## Set up Supabase (database)

1. Sign up at [supabase.com](https://supabase.com) and click **New project**. Choose a name, a strong
   database password (save it), and the region closest to you.
2. When it is ready, click **Connect** at the top of the project page. Under **Connection string**,
   pick **Session pooler** and copy the URI.
3. Put it in `backend/.env` as `DATABASE_URL`, replacing `[YOUR-PASSWORD]` with your database password.
4. Run `python -m app.seed` from `backend/`. The tables appear under **Table Editor** in Supabase.

Use the *Session pooler* string, not *Direct connection*: the direct one only works over IPv6,
which Render does not support. The schema turns on row level security, so Supabase's built-in
public API cannot read or change the tables; only this backend can.

Free Supabase projects pause after a week without activity; resume them from the dashboard.

## Deploy on Render

**Backend:** on [render.com](https://render.com) create a **Web Service** from this repository.

| Setting | Value |
|---|---|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment variables | `DATABASE_URL`, `JWT_SECRET`, `FRONTEND_ORIGIN` (the frontend's URL, set after step 2), `PYTHON_VERSION` = `3.12.10` |

**Frontend:** create a **Static Site** from the same repository.

| Setting | Value |
|---|---|
| Root Directory | `frontend` |
| Build Command | `npm install && npm run build` |
| Publish Directory | `dist` |
| Environment variables | `VITE_API_URL` = the backend's URL, e.g. `https://dems-api.onrender.com` |

Then set the backend's `FRONTEND_ORIGIN` to the static site's URL. Free Render services sleep
after 15 minutes idle, so the first request after a break takes about a minute.
