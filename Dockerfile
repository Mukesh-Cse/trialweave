FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pilot/screen.py pilot/screen.py
COPY pilot/manifest.json pilot/external.json pilot/
COPY tests/identity.py check_identity.py
COPY tests/feedback.py check_feedback.py
COPY identity.py intelligence.py benchmark.py engine.py app.py index.html ./
USER 10001
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
