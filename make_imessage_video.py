import random
import subprocess
import urllib.request

SLIDE_1 = "slide1.jpg"
SLIDE_2 = "slide2.jpg"
OUT_VIDEO = "imessage_short.mp4"
SLIDE_1_DUR = 3.0  # seconds to show the first message

# Pick a random short Quran passage (Surah, start ayah, end ayah)
passages = [
    (112, 1, 4),   # Surah Al-Ikhlas
    (113, 1, 5),   # Surah Al-Falaq
    (114, 1, 6),   # Surah An-Nas
    (103, 1, 3),   # Surah Al-Asr
    (94, 1, 8),    # Surah Ash-Sharh
    (1, 1, 7),     # Surah Al-Fatihah
]
surah, start_a, end_a = random.choice(passages)
reciter_folder = "Yasser_Ad-Dussary_128kbps"
print(f"Selected Surah {surah} (Ayah {start_a}-{end_a})")

# 1. Download and join the ayah audio clips
audio_files = []
for idx, ayah in enumerate(range(start_a, end_a + 1)):
    url = f"https://everyayah.com/data/{reciter_folder}/{surah:03d}{ayah:03d}.mp3"
    path = f"ayah_{idx}.mp3"
    urllib.request.urlretrieve(url, path)
    audio_files.append(path)

with open("imsg_audio.txt", "w") as f:
    for p in audio_files:
        f.write(f"file '{p}'\n")

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "imsg_audio.txt",
    "-c:a", "aac", "-b:a", "192k", "imsg_full.m4a"
], check=True)

# 2. Get exact audio duration so slide 2 lasts until the recitation ends
total_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1", "imsg_full.m4a"
]).decode().strip())
slide_2_dur = max(1.0, total_dur - SLIDE_1_DUR)

# 3. Build the 1080x1920 vertical video from your 2 exact images + Quran audio
vf = (
    "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#000000,setsar=1[v0];"
    "[1:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#000000,setsar=1[v1];"
    "[v0][v1]concat=n=2:v=1:a=0[v]"
)

subprocess.run([
    "ffmpeg", "-y",
    "-loop", "1", "-t", str(SLIDE_1_DUR), "-i", SLIDE_1,
    "-loop", "1", "-t", str(slide_2_dur), "-i", SLIDE_2,
    "-i", "imsg_full.m4a",
    "-filter_complex", vf,
    "-map", "[v]", "-map", "2:a",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-r", "30",
    "-c:a", "copy", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest",
    OUT_VIDEO
], check=True)

print(f"Done! Created {OUT_VIDEO} ({total_dur:.1f}s)")
