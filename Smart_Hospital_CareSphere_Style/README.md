# Smart Hospital Management System — CareSphere-style UI

This academic project package adapts the uploaded CareSphere AI interface style for a Smart Hospital Management System.

## Included
- `frontend/index.html` — browser-based dashboard prototype using the uploaded design as a reference (navy/teal theme, sidebar, patient directory, registration, case-taking, consultation history, AI note summarizer, reports).
- `backend/main.py` — FastAPI REST API for hospital modules.
- `backend/requirements.txt` — Python dependencies.

## Run the backend (Windows)
1. Open VS Code and open the project folder.
2. Open Terminal and run:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

3. Open the API documentation: http://127.0.0.1:8000/docs

## Run the frontend
Open `frontend/index.html` in Chrome or Edge. The UI prototype stores its demo patient and consultation data in browser local storage.

## Important integration note
The supplied HTML frontend is a visual/functional browser prototype and currently stores its demo data in the browser. The FastAPI backend is included as a separate REST API. The HTML prototype is not yet wired to call those API endpoints. This makes it suitable for demonstrating the interface and the backend API separately; connecting every screen to the API is a further integration step.

## Academic and safety note
Use fictional sample data only. The AI note summarizer is a demonstration and must not be used for diagnosis, treatment decisions, or real patient records. This project is not production-ready clinical software.
