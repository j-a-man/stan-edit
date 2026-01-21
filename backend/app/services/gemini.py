import google.generativeai as genai
from app.core.config import settings
import json

# Configure Gemini
genai.configure(api_key=settings.GOOGLE_API_KEY)

def analyze_tone(transcript: str):
    """
    Sends transcript to Gemini 1.5 Flash to analyze tone.
    Returns a dict with 'energy', 'mood', 'style'.
    """
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
        Analyze the following video transcript for its Tone and Energy.
        
        Transcript: "{transcript[:3000]}"... (truncated)
        
        Return ONLY valid JSON with these keys:
        - energy: "High" (fast, loud) or "Low" (calm, slow)
        - mood: One word adjective (e.g. Educational, Emotional, Shitposting, Corporate)
        - style: "Hormozi" (punchy), "Diary" (vulnerable), or "Standard"
        
        JSON:
        """
        
        response = model.generate_content(prompt)
        text_response = response.text
        
        # Simple/Naive generic cleanup for JSON parsing
        clean_json = text_response.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_json)
        return data

    except Exception as e:
        print(f"Gemini Error: {e}")
        # Fallback
        return {"energy": "Medium", "mood": "Unknown", "style": "Standard", "error": str(e)}

def generate_social_copy(transcript: str, tone: dict, platform: str):
    """
    Generates social media copy based on the transcript and tone.
    Platform: "twitter", "linkedin", "substack"
    """
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        system_instruction = ""
        if platform == "twitter":
            system_instruction = "Write a Thread (5 tweets). Short punchy sentences. Lowercase implementation if 'vulnerable'. High energy if 'hype'. Use 🧵."
        elif platform == "linkedin":
            system_instruction = "Write a Broetry style post. Hook -> Space -> Value -> Space -> CTA. Professional but engaging."
        elif platform == "substack":
            system_instruction = "Expand this into a 500-word draft. Add context, make it an essay."
            
        prompt = f"""
        Tone Analysis: {json.dumps(tone)}
        Task: Write for {platform} based on this transcript.
        
        Transcript: "{transcript}"
        
        {system_instruction}
        """
        
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"Error generating copy: {e}"
