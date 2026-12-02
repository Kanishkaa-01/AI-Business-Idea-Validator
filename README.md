# AI-Powered Business Idea Validator

A college mini project designed to validate business ideas, analyze market potential, identify target audiences, and provide structured SWOT analysis and feasibility scoring.

---

## Tech Stack

- **Frontend**: React.js (v18), Vite, Tailwind CSS, Recharts, Axios, Lucide React
- **Backend**: Python 3.11, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings
- **AI Framework**: PydanticAI *(Phase 2)*
- **LLM**: Google Gemini API *(Phase 2)*
- **Database**: PostgreSQL with SQLAlchemy / Asyncpg *(Phase 3)*

---

## Project Structure

```text
AI-Business-Idea-Validator/
├── frontend/
│   ├── src/
│   │   ├── App.jsx           # Main application shell with health check test
│   │   ├── index.css         # Tailwind CSS directives
│   │   └── main.jsx          # React DOM render root
│   ├── index.html            # Vite HTML template
│   ├── package.json          # Node dependencies and scripts
│   ├── vite.config.js        # Vite build configuration
│   ├── tailwind.config.js    # Tailwind CSS design configuration
│   ├── postcss.config.js     # PostCSS plugins
│   ├── .env.example          # Environment variables template
│   ├── .env                  # Active frontend environment variables
│   └── .gitignore            # Git exclusion rules for frontend
│
└── backend/
    ├── app/
    │   ├── core/
    │   │   ├── __init__.py
    │   │   └── config.py     # Pydantic Settings & environment loader
    │   ├── __init__.py
    │   └── main.py           # FastAPI entrypoint, CORS, & /health endpoint
    ├── requirements.txt      # Python dependencies
    ├── .env.example          # Environment variables template
    ├── .env                  # Active backend environment variables
    └── .gitignore            # Git exclusion rules for backend
```

---

## Quickstart Guide

### 1. Backend Setup (FastAPI)

1. Open a terminal and navigate to the `backend/` directory:
   ```bash
   cd AI-Business-Idea-Validator/backend
   ```

2. Create and activate a Python virtual environment:
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **Windows (Command Prompt)**:
     ```cmd
     python -m venv venv
     venv\Scripts\activate.bat
     ```
   - **macOS/Linux**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. Upgrade pip and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Verify or customize `.env`:
   ```env
   APP_NAME="AI-Powered Business Idea Validator"
   ENVIRONMENT=development
   PORT=8000
   HOST=0.0.0.0
   ```

5. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   - API is running at: [http://localhost:8000](http://localhost:8000)
   - Interactive Swagger Docs: [http://localhost:8000/docs](http://localhost:8000/docs)
   - Health Endpoint: [http://localhost:8000/health](http://localhost:8000/health)

---

### 2. Frontend Setup (React + Vite + Tailwind)

1. Open a second terminal and navigate to the `frontend/` directory:
   ```bash
   cd AI-Business-Idea-Validator/frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Ensure `.env` points to the backend URL:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```

4. Start the Vite development server:
   ```bash
   npm run dev
   ```
   - Frontend is accessible at: [http://localhost:5173](http://localhost:5173)

---

## Current Status (Phase 1)

- [x] React frontend configured with Vite and Tailwind CSS.
- [x] FastAPI backend configured with CORS and `/health` route.
- [x] Axios HTTP communication verified between frontend and backend.
- [x] Environment variable support configured for both frontend and backend.
- [x] Proper `.gitignore` files for both modules.
- [ ] Authentication *(Deferred - Phase 4)*
- [ ] Database functionality *(Deferred - Phase 3)*
- [ ] PydanticAI / Gemini Agent *(Deferred - Phase 2)*
