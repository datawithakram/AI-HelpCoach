import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from worker.tasks import run_analytics_task, celery_app
from celery.result import AsyncResult

app = FastAPI(title="Football AI Analytics SaaS")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Storage paths
UPLOAD_DIR = "static/uploads"
OUTPUT_DIR = "static/outputs"
STORAGE_DIR = "storage"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(STORAGE_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    extension = os.path.splitext(file.filename)[1]
    is_video = extension.lower() in ['.mp4', '.avi', '.mov', '.mkv']
    
    source_path = os.path.join(UPLOAD_DIR, f"{file_id}{extension}")
    target_path = os.path.join(OUTPUT_DIR, f"{file_id}_annotated{extension}")
    output_data_path = os.path.join(OUTPUT_DIR, f"{file_id}_data")
    
    with open(source_path, "wb") as buffer:
        buffer.write(await file.read())
    
    task = run_analytics_task.delay(source_path, target_path, output_data_path, is_video=is_video)
    
    return {"task_id": task.id, "status": "Processing started"}

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    task_result = AsyncResult(task_id, app=celery_app)
    
    result = {
        "task_id": task_id,
        "status": task_result.status,
        "result": task_result.result if task_result.ready() else None
    }
    
    if task_result.status == 'PROGRESS':
        result['meta'] = task_result.info
        
    return result

@app.get("/download/{task_id}/{file_type}")
async def download_file(task_id: str, file_type: str):
    """
    file_type can be: video, json, csv
    """
    task_result = AsyncResult(task_id, app=celery_app)
    if not task_result.ready():
        raise HTTPException(status_code=400, detail="Task not finished yet")
    
    if task_result.status == 'FAILURE':
        raise HTTPException(status_code=500, detail="Task failed")
        
    res_data = task_result.result
    
    if file_type == "video":
        path = res_data['output_video']
    elif file_type == "json":
        path = res_data['output_data'] + ".json"
    elif file_type == "csv":
        path = res_data['output_data'] + ".csv"
    else:
        raise HTTPException(status_code=400, detail="Invalid file type")
        
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
        
    return FileResponse(path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
