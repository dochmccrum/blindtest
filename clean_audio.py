import os
from pydub import AudioSegment
from pydub.silence import detect_leading_silence

BOT_DIR = "Mp3s - bot"
HUMAN_DIR = "mp3s - human"
CLEAN_BOT_DIR = "Mp3s - bot - cleaned"
CLEAN_HUMAN_DIR = "mp3s - human - cleaned"

os.makedirs(CLEAN_BOT_DIR, exist_ok=True)
os.makedirs(CLEAN_HUMAN_DIR, exist_ok=True)

def trim_silence(sound, silence_threshold=-40.0, chunk_size=10):
    trim_ms = detect_leading_silence(sound, silence_threshold=silence_threshold, chunk_size=chunk_size)
    trimmed_sound = sound[trim_ms:]
    return trimmed_sound

def process_audio(input_path, output_path):
    print(f"Reading {input_path}...")
    try:
        audio = AudioSegment.from_mp3(input_path)
        
        # 1. Trim leading / trailing silence and miss-plucks
        # -40 dBFS is usually a good threshold for "silence" / background noise.
        # We find where it gets louder than -35 dBFS (the pluck) and keep from a bit before it
        trim_start = detect_leading_silence(audio, silence_threshold=-30.0, chunk_size=10)
        
        # Reverse audio to find trailing silence
        reversed_audio = audio.reverse()
        trim_end = detect_leading_silence(reversed_audio, silence_threshold=-35.0, chunk_size=10)
        
        start_idx = max(0, trim_start - 50)  # Add a 50ms buffer before the pluck starts
        end_idx = len(audio) - trim_end
        
        if end_idx > start_idx:
            audio = audio[start_idx:end_idx]
            
        # 2. Peak normalization (normalize to 0 dBFS or near it)
        # We calculate the difference between the peak and the target (-1 dBFS)
        target_dBFS = -1.0
        change_in_dBFS = target_dBFS - audio.max_dBFS
        audio = audio.apply_gain(change_in_dBFS)
        
        # Export processed audio
        audio.export(output_path, format="mp3", bitrate="192k")
        print(f"Processed: {input_path} -> {output_path}")
        
    except Exception as e:
        print(f"Error processing {input_path}: {e}")

def process_directory(in_dir, out_dir):
    for filename in os.listdir(in_dir):
        if filename.endswith(".mp3"):
            input_path = os.path.join(in_dir, filename)
            output_path = os.path.join(out_dir, filename)
            process_audio(input_path, output_path)

if __name__ == "__main__":
    print("Processing Bot Audios...")
    process_directory(BOT_DIR, CLEAN_BOT_DIR)
    
    print("Processing Human Audios...")
    process_directory(HUMAN_DIR, CLEAN_HUMAN_DIR)
    
    print("Done processing all audios!")
