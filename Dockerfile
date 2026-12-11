FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Bake the chunks, figure crops, search index and embedding model into the image (no downloads at start-up)
RUN python -m app.ingest
# One tiny Gemini call at start-up, so the first visitor doesn't wait for the SDK's one-time setup
ENV WARM_UP=1
EXPOSE 8000
# The Gemini key is passed at run time:  docker run --env-file .env -p 8000:8000 pdf-chatbot
# Hosts such as Render set PORT; 8000 otherwise
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
