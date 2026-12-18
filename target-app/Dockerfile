FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
COPY core ./core
COPY models ./models
COPY routes ./routes
COPY tests ./tests
RUN python -B -m pytest -q -p no:cacheprovider tests
USER 65534:65534
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
