from scenedetect import detect, ContentDetector

def analyze_video(video_path: str):
    """
    Analyzes a video file to calculate the Average Shot Length (ASL).
    Returns a dictionary with metrics.
    """
    try:
        # Detect scenes (cuts) using ContentDetector
        scene_list = detect(video_path, ContentDetector())
        
        cut_count = len(scene_list)
        
        # Calculate duration roughly based on last scene (if available)
        # Or better: get it from ffmpeg. For now, we'll try to infer from scenes 
        # but scenedetect isn't always perfect for duration. 
        # Let's rely on cut_count for now, or just ASL if we trust the scene list covers full video.
        
        # Actually, let's keep it simple. ASL = Duration / (Cuts + 1).
        # We need duration. Let's use ffmpeg-python for that in a helper, 
        # but for this MVP, let's assume valid scene detection.
        
        shots = []
        total_duration_sec = 0.0
        
        for scene in scene_list:
            start, end = scene
            duration = (end.get_seconds() - start.get_seconds())
            shots.append(duration)
            total_duration_sec += duration

        # If no cuts found, it's one long shot
        if cut_count == 0:
            # We would need actual curation. 
            # For MVP, return default "Slow" if no cuts found.
            return {"asl": 999.0, "cut_count": 0, "status": "no_cuts_detected"}
            
        avg_shot_length = total_duration_sec / len(shots)
        
        return {
            "asl": round(avg_shot_length, 2),
            "cut_count": cut_count,
            "duration": round(total_duration_sec, 2),
            "status": "success"
        }
        
    except Exception as e:
        print(f"Error analyzing video: {e}")
        return {"asl": 0, "cut_count": 0, "status": "error", "error": str(e)}
