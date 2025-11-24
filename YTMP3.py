import os
import requests
import yt_dlp
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, APIC
def download_youtube_audio_with_metadata(youtube_url, output_filename="output.mp3", bitrate="192"):
    ffmpeg_path = r"C:\ffmpeg\ffmpeg-7.1.1-full_build\bin\ffmpeg.exe"   # must point exactly to ffmpeg.exe

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": "temp_audio.%(ext)s",
        "quiet": True,
        "ffmpeg_location": ffmpeg_path,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": bitrate,
            }
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        print("Fetching video info...")
        info = ydl.extract_info(youtube_url, download=False)

        title = info.get("title", "Unknown Title")
        artist = info.get("uploader", "Unknown Artist")
        thumbnail_url = info.get("thumbnail", "")

        print(f"Downloading audio: {title} by {artist} at {bitrate} kbps")
        ydl.download([youtube_url])
    # ---- Locate downloaded file (mp3) ----
    temp_file = None
    possible_files = ["temp_audio.mp3", "temp_audio.m4a", "temp_audio.webm"]
    for f in possible_files:
        if os.path.exists(f):
            temp_file = f
            break
    if temp_file is None:
        print("❌ Error: Audio file not created. Something went wrong.")
        return
    # Converted output is always mp3
    if temp_file != output_filename:
        os.rename(temp_file, output_filename)
    # ---- Download thumbnail ----
    thumbnail_file = "thumbnail.jpg"
    if thumbnail_url:
        try:
            print("Downloading thumbnail...")
            r = requests.get(thumbnail_url)
            with open(thumbnail_file, "wb") as f:
                f.write(r.content)
        except Exception as e:
            print(f"Thumbnail download failed: {e}")
            thumbnail_file = None
    else:
        thumbnail_file = None
    # ---- Add metadata ----
    print("Embedding metadata...")
    audio = MP3(output_filename, ID3=ID3)
    try:
        audio.add_tags()
    except:
        pass
    audio.tags.add(TIT2(encoding=3, text=title))
    audio.tags.add(TPE1(encoding=3, text=artist))
    if thumbnail_file and os.path.exists(thumbnail_file):
        with open(thumbnail_file, "rb") as img:
            audio.tags.add(
                APIC(
                    encoding=3,
                    mime="image/jpeg",
                    type=3,
                    desc="Cover",
                    data=img.read(),
                )
            )
        os.remove(thumbnail_file)
    audio.save()
    print(f"✔ Done! Saved as: {output_filename}")
# --- CLI ---
def main():
    youtube_link = input("Enter YouTube link: ").strip()
    print("\nChoose MP3 Bitrate:")
    print("1. 128 kbps")
    print("2. 192 kbps (recommended)")
    print("3. 256 kbps")
    print("4. 320 kbps")
    choice = input("Enter your choice (1-4): ").strip()
    bitrate_map = {"1": "128", "2": "192", "3": "256", "4": "320"}
    bitrate = bitrate_map.get(choice, "192")
    filename = input("Enter output filename (without extension): ").strip() or "output"
    output_file = f"{filename}.mp3"
    download_youtube_audio_with_metadata(youtube_link, output_file, bitrate)
if __name__ == "__main__":
    main()
