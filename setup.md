# Setup Guide

## 1. Prerequisites
- **Docker Desktop** installed and running.
- **Git** installed.
- **NVIDIA GPU Drivers** & **NVIDIA Container Toolkit** (Optional, but required for GPU acceleration).

## 2. Environment Configuration
The application uses environment variables for configuration. The defaults work out-of-the-box for Docker, but you can override them.

1. Navigate to the `infra` directory:
   ```bash
   cd infra
   ```

2. Create a `.env` file in the `infra` directory:
   ```bash
   # Linux/Mac
   touch .env
   
   # Windows PowerShell
   New-Item -ItemType File -Name .env
   ```

3. Add the following variables to `.env` (optional, defaults are shown):
   ```env
   MONGO_URI=mongodb://mongo:27017
   REDIS_HOST=redis
   REDIS_PORT=6379
   ```

## 3. Running the Project
The `docker-compose.yml` file is located in the `infra` folder.

1. **Build and Start**:
   Make sure you are in the `infra` directory (or specify the file path).
   
   ```bash
   # Option 1: From the root directory
   docker-compose -f infra/docker-compose.yml up --build

   # Option 2: From the infra directory
   cd infra
   docker-compose up --build
   ```

2. **Verify Services**:
   - API should be running at `http://localhost:8000`
   - MongoDB and Redis running in background.

## 4. Testing the Pipeline

### Option A: Using cURL (Command Line)
**1. Upload an Audio File (.mp3/.wav)**
```bash
# Windows (PowerShell) - minimal example
curl.exe -X POST "http://localhost:8000/upload" `
  -F "file=@D:\College\Projects\High-Throughput-Audio-Processing-Pipeline\test\sample1.mp3"



# Linux/Mac
curl -X POST "http://localhost:8000/upload" -F "file=@audio.mp3"
```
*Note the response `job_id`.*

**2. Check Status**
```bash
curl http://localhost:8000/status/<job_id>
```
Status will go `queued` -> `processing` -> `completed`.

**3. Get Results**
```bash
curl http://localhost:8000/result/<job_id>
```

### Option B: Interactive Docs
Open your browser to: [http://localhost:8000/docs](http://localhost:8000/docs)
You can use the Swagger UI to upload files and check endpoints interactively.

## 5. Troubleshooting
- **"no configuration file provided"**: You ran `docker-compose up` in the root. Use `docker-compose -f infra/docker-compose.yml up`.
- **GPU errors**: Ensure NVIDIA Container Toolkit is set up. If not, modify `infra/docker-compose.yml` to remove the `deploy/resources` section for the `worker` service.
- **Worker / ASR model**: The worker uses **NVIDIA Canary Qwen 2.5B (ASR)** via NeMo and requires **PyTorch 2.6+** and a CUDA GPU for best performance. The worker image is built from `pytorch:2.6.0-cuda11.8-cudnn9-runtime` and installs NeMo from GitHub. First build may take longer while NeMo and the Canary model are downloaded.

- **Jobs stuck at "queued"**: The worker only starts consuming the queue **after** both Canary and sentiment models finish loading. Look for these log lines in order: `Canary ASR model loaded.` → `Models loaded successfully (Canary ASR + Sentiment). Ready for jobs.` → `Waiting for jobs on queue 'audio_queue'...`. Until you see `Waiting for jobs...`, all jobs will stay queued. First-time model load can take **2–5 minutes**; wait for that before expecting jobs to move to "processing".

- **ONNX/DRM GPU warning**: `GPU device discovery failed: ... Failed to open file: "/sys/class/drm/card0/device/vendor"` is a common warning when running in Docker. The main Canary model still uses CUDA; this warning is from a dependency (e.g. ONNX Runtime) and can be ignored. Ensure the container is run with GPU access (e.g. `deploy.resources.reservations.devices` in docker-compose).
