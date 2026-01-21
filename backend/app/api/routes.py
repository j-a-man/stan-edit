from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
import shutil
import os
from app.services.analyzer import analyze_video
from app.services.transcriber import transcribe_audio
from app.services.gemini import analyze_tone

router = APIRouter()

# Temporary storage for MVP
UPLOAD_DIR = "storage/temp"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/analyze")
async def analyze_project(
    background_tasks: BackgroundTasks,
    reference_file: UploadFile = File(...)
):
    """
    Ingest a Reference Video and return its "DNA" (ASL + Tone).
    For MVP: This is synchronous-ish (awaits analysis) for instant feedback diff. 
    In Prod: This would return a Job ID.
    """
    try:
        # 1. Save File
        file_path = os.path.join(UPLOAD_DIR, reference_file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(reference_file.file, buffer)
            
        # 2. Analyze Visuals (ASL)
        # Check if it's a video
        video_metrics = analyze_video(file_path)
        
        # 3. Analyze Audio (Transcription)
        # Note: scenedetect might fail if no duration. 
        # Whisper handles extraction automatically usually.
        transcript = transcribe_audio(file_path)
        
        # 4. Analyze Tone (Gemini)
        tone_analysis = {}
        if transcript:
            tone_analysis = analyze_tone(transcript)
            
        # Clean up? Maybe keep for now for debugging.
        # os.remove(file_path) 
        
        return {
            "filename": reference_file.filename,
            "metrics": video_metrics,
            "tone": tone_analysis,
            "transcript_preview": transcript[:100] + "..." if transcript else ""
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from app.services.video_editor import process_video
from app.services.gemini import generate_social_copy

@router.post("/process")
async def process_project(
    background_tasks: BackgroundTasks,
    reference_file: UploadFile = File(...),
    raw_file: UploadFile = File(...)
):
    """
    The Magic Button endpoint.
    1. Analyzes Reference (ASL + Tone).
    2. Edits Raw File (Matches ASL).
    3. Transcribes Edited Video.
    4. Generates Text for X, LinkedIn, Substack.
    """
    try:
        # 1. Save Files
        ref_path = os.path.join(UPLOAD_DIR, "ref_" + reference_file.filename)
        raw_path = os.path.join(UPLOAD_DIR, "raw_" + raw_file.filename)
        
        with open(ref_path, "wb") as b1:
            shutil.copyfileobj(reference_file.file, b1)
        with open(raw_path, "wb") as b2:
            shutil.copyfileobj(raw_file.file, b2)
            
        # 2. Analyze "DNA" (Reference)
        ref_metrics = analyze_video(ref_path)
        ref_asl = ref_metrics.get("asl", 3.0)
        
        # Get Reference Tone
        ref_transcript = transcribe_audio(ref_path)
        ref_tone = analyze_tone(ref_transcript)
        
        # 3. Edit Video (The Clone)
        output_filename = "final_" + raw_file.filename
        output_path = os.path.join(UPLOAD_DIR, output_filename)
        
        edit_result = process_video(raw_path, ref_asl, output_path)
        
        if edit_result.get("status") == "error":
            raise HTTPException(status_code=500, detail=f"Video Edit Failed: {edit_result.get('error')}")
            
        # 4. Transcribe Result
        final_transcript = transcribe_audio(output_path)
        
        # 5. Generate Text (The Transmutation)
        twitter_post = generate_social_copy(final_transcript, ref_tone, "twitter")
        linkedin_post = generate_social_copy(final_transcript, ref_tone, "linkedin")
        substack_post = generate_social_copy(final_transcript, ref_tone, "substack")
        
        return {
            "status": "completed",
            "video_url": f"/static/{output_filename}", # We need to serve static files
            "metrics": {
                "target_asl": ref_asl,
                "cuts_made": edit_result.get("cuts_made", 0)
            },
            "tone_analysis": ref_tone,
            "text_content": {
                "twitter": twitter_post,
                "linkedin": linkedin_post,
                "substack": substack_post
            }
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
