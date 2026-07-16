"""
audio_analyzer.py — FFmpeg-based silence detection and speech segment extraction
"""
import subprocess
import re
import os


def check_ffmpeg():
    """Check if FFmpeg is available on the system."""
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False


def get_video_duration(video_path):
    """
    Get video duration in seconds using FFprobe.
    
    Args:
        video_path: Path to the video file
        
    Returns:
        Duration in seconds (float)
    """
    cmd = [
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        video_path
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding='utf-8', errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        return float(result.stdout.strip())
    except (ValueError, Exception) as e:
        raise RuntimeError(f"ไม่สามารถอ่านความยาววิดีโอได้: {e}")


def get_video_info(video_path):
    """
    Get video metadata (width, height, fps, duration, has_audio).
    
    Args:
        video_path: Path to the video file
        
    Returns:
        dict with keys: width, height, fps, duration, has_audio
    """
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,r_frame_rate',
        '-show_entries', 'format=duration',
        '-of', 'json',
        video_path
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding='utf-8', errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        import json
        data = json.loads(result.stdout)

        # Extract video stream info
        stream = data.get('streams', [{}])[0]
        width = stream.get('width', 1920)
        height = stream.get('height', 1080)

        # Parse frame rate (e.g. "30/1" or "30000/1001")
        fps_str = stream.get('r_frame_rate', '30/1')
        if '/' in fps_str:
            num, den = fps_str.split('/')
            fps = float(num) / float(den) if float(den) != 0 else 30.0
        else:
            fps = float(fps_str)

        # Duration
        duration = float(data.get('format', {}).get('duration', 0))

        # Check for audio stream
        cmd_audio = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'a:0',
            '-show_entries', 'stream=index',
            '-of', 'csv=p=0',
            video_path
        ]
        result_audio = subprocess.run(
            cmd_audio, capture_output=True, text=True,
            encoding='utf-8', errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        has_audio = bool(result_audio.stdout.strip())

        return {
            'width': width,
            'height': height,
            'fps': round(fps, 2),
            'duration': duration,
            'has_audio': has_audio
        }
    except Exception as e:
        raise RuntimeError(f"ไม่สามารถอ่านข้อมูลวิดีโอได้: {e}")


def detect_silence(video_path, threshold_db=-30, min_silence_duration=0.5, progress_callback=None):
    """
    Detect silence segments in a video file using FFmpeg's silencedetect filter.
    
    Args:
        video_path: Path to the video file
        threshold_db: Noise threshold in dB (default: -30dB)
        min_silence_duration: Minimum silence duration in seconds (default: 0.5s)
        progress_callback: Optional callback function(progress_percent)
        
    Returns:
        List of tuples (start_time, end_time) representing silence segments in seconds
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"ไม่พบไฟล์วิดีโอ: {video_path}")

    cmd = [
        'ffmpeg', '-i', video_path,
        '-af', f'silencedetect=n={threshold_db}dB:d={min_silence_duration}',
        '-f', 'null', '-'
    ]

    try:
        process = subprocess.Popen(
            cmd,
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )

        output_lines = []
        duration = None

        for line in process.stderr:
            output_lines.append(line)

            # Try to get duration for progress reporting
            if duration is None:
                dur_match = re.search(r'Duration:\s*(\d+):(\d+):([\d.]+)', line)
                if dur_match:
                    h, m, s = dur_match.groups()
                    duration = int(h) * 3600 + int(m) * 60 + float(s)

            # Report progress based on time= in FFmpeg output
            if progress_callback and duration:
                time_match = re.search(r'time=(\d+):(\d+):([\d.]+)', line)
                if time_match:
                    h, m, s = time_match.groups()
                    current = int(h) * 3600 + int(m) * 60 + float(s)
                    progress = min(100, (current / duration) * 100)
                    progress_callback(progress)

        process.wait()
        output = ''.join(output_lines)

        # Parse silence_start and silence_end timestamps
        silence_starts = [float(x) for x in re.findall(r'silence_start:\s*([\d.]+)', output)]
        silence_ends = [float(x) for x in re.findall(r'silence_end:\s*([\d.]+)', output)]

        # Build silence segments
        silences = []
        for i in range(len(silence_ends)):
            start = silence_starts[i] if i < len(silence_starts) else 0
            end = silence_ends[i]
            silences.append((start, end))

        # Handle case where silence continues to end of file (no silence_end for last)
        if len(silence_starts) > len(silence_ends):
            video_duration = get_video_duration(video_path)
            silences.append((silence_starts[-1], video_duration))

        if progress_callback:
            progress_callback(100)

        return silences

    except FileNotFoundError:
        raise RuntimeError("FFmpeg ไม่พบในระบบ กรุณาติดตั้ง FFmpeg ก่อนใช้งาน")
    except Exception as e:
        raise RuntimeError(f"เกิดข้อผิดพลาดในการตรวจจับเสียง: {e}")


def get_speech_segments(video_path, threshold_db=-30, min_silence_duration=0.5,
                        padding=0.1, progress_callback=None):
    """
    Get speech (non-silence) segments from a video file.
    Inverts silence segments to extract segments where speech/sound is present.
    
    Args:
        video_path: Path to the video file
        threshold_db: Noise threshold in dB (default: -30dB)
        min_silence_duration: Minimum silence duration to cut (default: 0.5s)
        padding: Margin in seconds to keep around speech segments (default: 0.1s)
        progress_callback: Optional callback function(progress_percent)
        
    Returns:
        List of tuples (start_time, end_time) in seconds representing speech segments
    """
    duration = get_video_duration(video_path)
    silences = detect_silence(video_path, threshold_db, min_silence_duration, progress_callback)

    if not silences:
        # No silence detected — return the whole video as one segment
        return [(0, duration)]

    speech_segments = []
    current_pos = 0.0

    for silence_start, silence_end in silences:
        # Speech ends at silence_start + padding (keep a bit of "breath" before silence)
        speech_end = min(duration, silence_start + padding)
        # Next speech starts at silence_end - padding (start a bit before speech resumes)
        next_speech_start = max(0, silence_end - padding)

        if current_pos < speech_end and (speech_end - current_pos) > 0.05:
            speech_segments.append((round(current_pos, 4), round(speech_end, 4)))

        current_pos = next_speech_start

    # Add trailing speech segment after last silence
    if current_pos < duration and (duration - current_pos) > 0.05:
        speech_segments.append((round(current_pos, 4), round(duration, 4)))

    # Merge segments that are very close together (< 0.05s gap)
    merged = []
    for seg in speech_segments:
        if merged and (seg[0] - merged[-1][1]) < 0.05:
            merged[-1] = (merged[-1][0], seg[1])
        else:
            merged.append(seg)

    return merged


def calculate_stats(video_path, speech_segments):
    """
    Calculate statistics about the editing result.
    
    Args:
        video_path: Path to the original video
        speech_segments: List of (start, end) tuples
        
    Returns:
        dict with keys: original_duration, final_duration, removed_duration,
                        removed_percent, segment_count
    """
    original_duration = get_video_duration(video_path)
    final_duration = sum(end - start for start, end in speech_segments)
    removed_duration = original_duration - final_duration
    removed_percent = (removed_duration / original_duration * 100) if original_duration > 0 else 0

    return {
        'original_duration': round(original_duration, 2),
        'final_duration': round(final_duration, 2),
        'removed_duration': round(removed_duration, 2),
        'removed_percent': round(removed_percent, 1),
        'segment_count': len(speech_segments)
    }
