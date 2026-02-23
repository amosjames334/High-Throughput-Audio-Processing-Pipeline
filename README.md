# High-Throughput Audio Processing Pipeline

An industrial-grade asynchronous ML pipeline designed for high-concurrency audio ingestion, speech-to-text transcription (NVIDIA Canary Qwen 2.5B ASR), and sentiment analysis (distilbert-base-uncased-finetuned-sst-2-english).


## 🚀 Overview
This project demonstrates a production-ready ML infrastructure capable of decoupling intensive model inference from user-facing APIs. It addresses the challenges of **latency**, **resource contention**, and **system observability** in ML systems.


## 🛑 The Problem: The "ML Inference Bottleneck"
Standard web architectures often struggle with Machine Learning tasks due to:
* **Synchronous Blocking:** ML models (like the Canary ASR model) are computationally expensive. Processing a 10-minute audio file in a standard request-response cycle causes API timeouts and a poor user experience.
* **Resource Contention:** Running heavy models on every request can overwhelm CPU/GPU memory, leading to system crashes when multiple users upload files simultaneously.
* **Cold-Start Latency:** Initializing large models for every single request adds several seconds of "dead time," making real-time analysis impossible.

## ✅ The Solution: A Scalable, Asynchronous ML Pipeline
This project solves these issues by implementing an **Event-Driven Architecture** that treats ML inference as a background task:

* **Asynchronous Task Queuing:** Using **FastAPI** and **Redis**, the system acknowledges the user's upload immediately with a `job_id`. This decouples "ingestion" from "processing," ensuring the API is always available.
* **Persistent Model Warm-up:** The worker service loads the **NVIDIA Canary Qwen 2.5B (ASR)** and **distilbert-base-uncased-finetuned-sst-2-english** models into memory once upon startup (Singleton pattern). This eliminates cold-start latency for all subsequent requests.
* **Reliable Data Flow:** **MongoDB** tracks the state of every job (Queued, Processing, Completed, Failed). If a worker fails, the job can be retried without losing data, ensuring high system availability.

## 🛠️ Tech Stack
- **API**: FastAPI (Asynchronous Python)
- **Task Orchestration**: Redis + Custom Worker
- **Inference Engines**: NVIDIA Canary Qwen 2.5B (ASR, via NeMo), distilbert-base-uncased-finetuned-sst-2-english (Sentiment)
- **Infrastructure**: Docker & Docker Compose
- **Data Persistence**: MongoDB & Google Cloud Storage (GCS) / S3

### Speech-to-Text (ASR)
The pipeline uses **NVIDIA Canary Qwen 2.5B** for automatic speech recognition (best-in-class WER on English benchmarks). The model is loaded via the NeMo framework (`nvidia/canary-qwen-2.5b`) and requires **PyTorch 2.6+** and a CUDA-capable GPU for best performance. The worker container is built with `pytorch:2.6.0-cuda11.8-cudnn9-runtime` and installs `nemo_toolkit[asr,tts]` from the NeMo GitHub repository.

## Frontend view
**Live Session**
![Image Alt](https://github.com/amosjames334/High-Throughput-Audio-Processing-Pipeline/blob/main/share/IMAGE1.png)
**Chat History**
![Image Alt](https://github.com/amosjames334/High-Throughput-Audio-Processing-Pipeline/blob/main/share/Image3.png)
**Sentiment Analysis Result for chunks**
![Image Alt](https://github.com/amosjames334/High-Throughput-Audio-Processing-Pipeline/blob/main/share/Image2.png)
## 🏗️ Architecture & Engineering Decisions
- **Asynchronous Decoupling**: Utilizes a Redis-backed queue to ensure the API remains responsive while workers process heavy audio files.
- **Model Warm-up & Singleton Pattern**: Models are loaded into GPU/CPU memory during the worker's bootstrap phase to eliminate per-request cold-start latency.
- **Efficient Data Handling**: Implemented a "Pass-by-Reference" pattern where the API stores the raw audio in Object Storage (GCS/S3) and only passes the URI through the queue, reducing memory overhead.
- **Batch Processing**: Configurable batching logic allows the worker to process multiple audio chunks simultaneously, maximizing TFLOPS utilization.



## ⚙️ Setup & Deployment
### Prerequisites
- Docker & Docker Compose
- NVIDIA Container Toolkit (for GPU acceleration)

### Execution
1. **Clone the repository**:
   ```bash
   git clone [https://github.com/amosjames334/audio-pipeline.git](https://github.com/amosjames334/audio-pipeline.git)
   cd audio-pipeline
Configure Environment: Create a .env file to manage API keys and database credentials.


2. **Start the cluster**:
   ```bash
   cd \infra
   docker-compose up --build
&
 
    cd \frontend
    npm run dev

## 🧪 API Usage
1. Submit Processing Job
   ```bash

   curl -X POST "http://localhost:8000/api/v1/upload" -F "file=@interview_audio.mp3"

Response: {"job_id": "8db3-4e...", "status": "processing"}

2. Retrieve Results
   ```bash

   curl http://localhost:8000/api/v1/results/8db3-4e...<job_id>

## 📜 License
MIT