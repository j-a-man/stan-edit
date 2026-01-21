import ffmpeg
import os
import math

def get_video_info(path):
    probe = ffmpeg.probe(path)
    video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
    return video_stream

def process_video(raw_path: str, target_asl: float, output_path: str):
    """
    Applies a "Virtual Camera" effect to the raw video.
    Cuts the video into segments of length `target_asl`.
    Rotates between [Wide, Close, Medium] crops.
    """
    try:
        # 1. Get Video Info
        info = get_video_info(raw_path)
        width = int(info['width'])
        height = int(info['height'])
        duration = float(info['duration'])
        
        # 2. Plan the Cuts
        # If ASL is 0 or None, default to 3s
        if not target_asl or target_asl < 0.5:
            target_asl = 3.0
            
        num_segments = math.ceil(duration / target_asl)
        
        # Zoom Levels
        # 1.0 = No Crop
        # 1.1 = 110% Zoom (Medium)
        # 1.2 = 120% Zoom (Close)
        # Pattern: Wide -> Close -> Medium -> Close -> Repeat
        pattern = [1.0, 1.2, 1.1, 1.2]
        
        segments_v = []
        segments_a = []
        
        input_ffmpeg = ffmpeg.input(raw_path)
        
        for i in range(num_segments):
            start = i * target_asl
            end = min((i + 1) * target_asl, duration)
            seg_duration = end - start
            
            if seg_duration <= 0:
                continue
                
            zoom = pattern[i % len(pattern)]
            
            # --- Video Filter Chain ---
            # 1. Trim
            vid = input_ffmpeg.video.trim(start=start, end=end).setpts('PTS-STARTPTS')
            
            # 2. Crop (Virtual Camera)
            if zoom > 1.0:
                # Calculate Crop Box
                # New Width = Width / Zoom
                cw = width / zoom
                ch = height / zoom
                
                # Center it
                x = (width - cw) / 2
                y = (height - ch) / 2
                
                vid = vid.crop(x=x, y=y, width=cw, height=ch)
                # Force SAR to 1:1 explicitly
                vid = vid.filter('setsar', sar='1/1').filter('scale', width, height)
            else:
                # Force SAR 1:1 explicitly
                vid = vid.filter('setsar', sar='1/1').filter('scale', width, height)
            
            segments_v.append(vid)
            
            # --- Audio Filter Chain ---
            aud = input_ffmpeg.audio.filter('atrim', start=start, end=end).filter('asetpts', 'PTS-STARTPTS')
            segments_a.append(aud)

        # 3. Concatenate
        joined_v = ffmpeg.concat(*segments_v, v=1, a=0)
        joined_a = ffmpeg.concat(*segments_a, v=0, a=1)
        
        # 4. Render
        output = ffmpeg.output(joined_v, joined_a, output_path, vcodec='libx264', acodec='aac', preset='fast')
        output.run(overwrite_output=True)
        
        return {
            "status": "success",
            "output_path": output_path,
            "cuts_made": num_segments
        }

    except Exception as e:
        print(f"FFmpeg Error: {e}")
        return {"status": "error", "error": str(e)}
