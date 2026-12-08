# The stand image of the example: the API and its checks in one container. Nothing is published outside.
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY tests tests
# "docker compose up --wait" waits for this check (there is no curl in the image — python does the request)
HEALTHCHECK --interval=2s --timeout=3s --retries=30 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)"
# uvicorn listens only inside the container (its default host): the checks run in the same container
CMD ["uvicorn", "app.main:app", "--port", "8000"]
