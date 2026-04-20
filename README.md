# AI-HelpCoach ⚽

A powerful AI-driven SaaS backend and dashboard for automated football video and image analytics. It leverages state-of-the-art computer vision models to track players, identify teams, locate the ball, and project real-world coordinates onto a 2D radar view.

## 🚀 Features

- **Entity Detection:** High-accuracy tracking of players, referees, goalkeepers, and the ball using custom YOLOv8 models.
- **Team Classification:** Automatic clustering of players into teams based on jersey colors using SigLIP.
- **Tactical Radar (Pitch Registration):** Maps players from 2D video coordinates to an interactive 2D pitch view.
- **Data Scraping:** Generates structured analytics reports in **JSON** and **CSV** formats containing bounding boxes, pitch coordinates, and confidence scores.
- **Asynchronous Processing:** Powered by Celery & Redis to handle large video files seamlessly in the background without blocking the API.
- **Modern UI:** Built with Next.js featuring a sleek dark-themed dashboard, drag-and-drop file uploads, and a tactical video player.

## 📂 Project Structure

- `app/`: FastAPI application handling file uploads, processing endpoints, and status polling.
- `worker/`: Celery tasks and AI inference logic (`inference.py` contains the core computer vision pipeline).
- `frontend/`: Next.js web application for the user dashboard.
- `models/`: Directory for placing the custom PyTorch (`.pt`) model weights. **(Not included in Git for privacy/size)**
- `static/`: Contains `uploads/` for raw user inputs and `outputs/` for the annotated videos and data files. **(Not included in Git)**
- `sports-repo/`: Underlying computer vision utilities and configurations.
- `scripts/`: Utility scripts (e.g., batch processing for creating datasets from folders of images).

## 🛠️ Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **Redis Server** (for Celery message brokering)

## 📦 Setup & Installation

### 1. Install Backend Dependencies
Clone the repository and install the Python packages:
```bash
git clone https://github.com/datawithakram/AI-HelpCoach.git
cd AI-HelpCoach
pip install -r requirements.txt
pip install -e sports-repo
```

### 2. Download Models
Place your custom trained YOLO weights inside the `models/` directory or at the root of the project:
- `football-player-detection.pt`
- `football-pitch-detection.pt`
- `football-ball-detection.pt`

*(Note: These files are ignored by Git to keep your models private.)*

### 3. Setup Redis
Ensure you have Redis installed and running on your system, or use Docker:
```bash
docker-compose up -d redis
```

### 4. Install Frontend Dependencies
Navigate to the frontend folder and install NPM packages:
```bash
cd frontend
npm install
```

## 🏃‍♂️ Running the Application

To start the full platform, you need three separate terminal windows:

**Terminal 1: Start the Backend (FastAPI)**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2: Start the AI Worker (Celery)**
```bash
# On Windows (use gevent or solo pool)
celery -A worker.tasks worker --loglevel=info -P gevent

# On Linux/Mac
celery -A worker.tasks worker --loglevel=info --concurrency=1
```

**Terminal 3: Start the UI (Next.js)**
```bash
cd frontend
npm run dev
```

Visit **http://localhost:3000** in your browser. Drag and drop a football video or image to begin analysis!

## 📊 Using the Results

Once your file is uploaded and processed through the dashboard:
1. **View Annotations:** The annotated video or image is viewable directly in the UI.
2. **Download Data:** Click to download the raw data in CSV or JSON.
3. **Analyze Data:** The data includes frame-by-frame bounding boxes (`x1`, `y1`, `x2`, `y2`), class IDs, team assignments, and radar coordinates (`pitch_x`, `pitch_y`).

---
*Built by [Akram](https://github.com/datawithakram)*