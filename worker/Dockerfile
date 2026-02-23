# NeMo Canary Qwen 2.5B requires PyTorch 2.6+
FROM pytorch/pytorch:2.6.0-cuda11.8-cudnn9-runtime

WORKDIR /app

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y ffmpeg git build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir "nemo_toolkit[asr,tts] @ git+https://github.com/NVIDIA/NeMo.git"

CMD ["python", "-m", "worker.main"]
