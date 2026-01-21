from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import shutil
from app.api import routes

# --- FFmpeg Path Fix for Windows ---
def ensure_ffmpeg_in_path():
    if shutil.which("ffmpeg"):
        return
        
    # Common WinGet path
    winget_ffmpeg_path = os.path.expandvars(
        r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-essentials_build\bin"
    )
    if os.path.exists(winget_ffmpeg_path):
        os.environ["PATH"] += os.pathsep + winget_ffmpeg_path
        print(f"Added FFmpeg to PATH: {winget_ffmpeg_path}")

ensure_ffmpeg_in_path()

app = FastAPI(title="Stan Edit Engine")


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP, allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router)

# Mount Static Files (for serving generated videos)
os.makedirs("storage/temp", exist_ok=True)
app.mount("/static", StaticFiles(directory="storage/temp"), name="static")

@app.get("/health")
def health_check():
    return {"status": "healthy", "engine": "gemini-flash"}
