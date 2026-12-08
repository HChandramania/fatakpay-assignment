FROM python:3.13-slim-bookworm
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home reviewer
COPY app.py cloud_app.py ./
COPY src/ ./src/
COPY scripts/setup_final_models.py scripts/cloud_deployment_smoke.py ./scripts/
COPY .streamlit/config.toml ./.streamlit/config.toml
COPY results/public/ ./results/public/
ENV APP_PRIVATE_LLM_ENABLED=false PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_DISABLE_TELEMETRY=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
USER reviewer
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "cloud_app.py", "--server.address", "0.0.0.0", "--server.headless", "true"]
