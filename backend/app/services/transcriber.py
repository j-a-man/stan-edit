from faster_whisper import WhisperModel
import os

# Initialize model once (lazy load recommended for production, but global for MVP is fine)
# "tiny" or "base" is faster for CPU. "small" is better balance. 
# Since user wants "Free", let's use "base.en" for speed and reasonable accuracy.
model_size = "base.en" 
_model = None

def get_model():
    global _model
    if _model is None:
        print("Loading Whisper Model...")
        # Run on CPU by default to be safe (unless CUDA is available)
        # device="auto" might pick CUDA if installed.
        _model = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _model

def transcribe_audio(file_path: str):
    """
    Transcribes audio from a video/audio file.
    Returns the full text.
    """
    try:
        model = get_model()
        segments, info = model.transcribe(file_path, beam_size=5)
        
        # Collect text
        full_text = ""
        for segment in segments:
            full_text += segment.text + " "
            
        return full_text.strip()
    except Exception as e:
        print(f"Error transcribing: {e}")
        return ""
