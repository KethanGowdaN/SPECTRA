# CYBERSHIELD frontend
    cd frontend
    npm install
    npm run dev          # http://localhost:5173
Backend (separate terminal, from backend/): uvicorn main:app --reload   (port 8000)
Optional: copy .env.example to .env to change the API URL.

If the browser shows "Cannot reach backend", add CORS to backend/main.py:
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
