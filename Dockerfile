FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home reviewer
COPY app.py ./
COPY src/ ./src/
COPY .streamlit/config.toml ./.streamlit/config.toml
COPY results/public/ ./results/public/
ENV APP_MODEL_PATH=/run/models/weak_tfidf_v3.joblib APP_PRIVATE_LLM_ENABLED=false PYTHONDONTWRITEBYTECODE=1
USER reviewer
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address", "0.0.0.0", "--server.headless", "true"]
