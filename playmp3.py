import os
import requests
import yt_dlp
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, APIC
import subprocess

# -----------------------------
#   FIX: SAFE WINDOWS FILENAME
# -----------------------------
def sanitize_filename(name):
    invalid = '\\/:*?"<>|'
    for ch in invalid:
        name = name.replace(ch, "_")
    return name.strip()


# -----------------------------
#   DOWNLOAD SINGLE AUDIO FILE
# -----------------------------
def download_audio_only(info, output_filename, bitrate, ffmpeg_path):
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_filename.replace(".mp3", "") + ".%(ext)s",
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

    url = info["webpage_url"]
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])


# ---------------------------------------------
#   ADD METADATA TO FINAL MERGED PLAYLIST FILE
# ---------------------------------------------
def add_metadata_to_final(mp3_file, playlist_title, playlist_author, thumbnail_url):
    print("\n🎵 Adding metadata to merged playlist...")

    audio = MP3(mp3_file, ID3=ID3)
    try:
        audio.add_tags()
    except:
        pass

    audio.tags.add(TIT2(encoding=3, text=playlist_title))
    audio.tags.add(TPE1(encoding=3, text=playlist_author))

    # Thumbnail download
    if thumbnail_url:
        try:
            r = requests.get(thumbnail_url)
            with open("playlist_thumb.jpg", "wb") as f:
                f.write(r.content)

            with open("playlist_thumb.jpg", "rb") as img:
                audio.tags.add(
                    APIC(
                        encoding=3,
                        mime="image/jpeg",
                        type=3,
                        desc="Cover",
                        data=img.read(),
                    )
                )
            os.remove("playlist_thumb.jpg")
        except:
            print("⚠ Thumbnail embedding failed.")

    audio.save()
    print("✔ Metadata added!")


# ---------------------------------------------
#               MAIN FUNCTION
# ---------------------------------------------
def main():
    ffmpeg_path = r"C:\ffmpeg\ffmpeg-7.1.1-full_build\bin\ffmpeg.exe"

    youtube_link = input("Enter YouTube playlist link: ").strip()

    print("\nChoose MP3 Bitrate:")
    print("1. 128 kbps")
    print("2. 192 kbps (recommended)")
    print("3. 256 kbps")
    print("4. 320 kbps")

    bitrate_map = {"1": "128", "2": "192", "3": "256", "4": "320"}
    bitrate = bitrate_map.get(input("Enter choice (1-4): ").strip(), "192")

    # Extract playlist info
    print("\nFetching playlist info...")
    extract_opts = {"quiet": True, "extract_flat": False}
    with yt_dlp.YoutubeDL(extract_opts) as ydl:
        info = ydl.extract_info(youtube_link, download=False)

    if "entries" not in info:
        print("❌ Not a playlist! Use a playlist link.")
        return

    playlist_title = sanitize_filename(info.get("title", "Merged Playlist"))
    playlist_author = info.get("uploader", "Unknown")
    playlist_thumbnail = info.get("thumbnail")

    print(f"\n📂 Playlist detected: {playlist_title}")
    print("Downloading & merging tracks...")

    entries = info["entries"]
    total = len(entries)

    # Temp folder
    temp_folder = "_temp_playlist"
    if not os.path.exists(temp_folder):
        os.mkdir(temp_folder)

    audio_files = []

    # Download each track
    for index, video in enumerate(entries, start=1):
        if not video:
            continue

        print(f"\n➡ Downloading track {index}/{total}: {video.get('title', 'Unknown')}")
        safe_name = f"{index:03d}"
        output_file = os.path.join(temp_folder, f"{safe_name}.mp3")

        download_audio_only(video, output_file, bitrate, ffmpeg_path)
        audio_files.append(output_file)

    # ---------------------------------------------
    #   MERGE ALL MP3s INTO ONE FILE
    # ---------------------------------------------
    print("\n🔧 Merging MP3 files...")

    txtfile = os.path.join(temp_folder, "list.txt")
    with open(txtfile, "w", encoding="utf-8") as f:
        for mp3 in audio_files:
            f.write(f"file '{os.path.abspath(mp3)}'\n")

    merged_output = f"{playlist_title}.mp3"

    subprocess.call(
        [
            ffmpeg_path,
            "-f", "concat",
            "-safe", "0",
            "-i", txtfile,
            "-c", "copy",
            merged_output,
        ]
    )

    print(f"\n🎉 Merged playlist created: {merged_output}")

    # Add metadata + thumbnail
    add_metadata_to_final(merged_output, playlist_title, playlist_author, playlist_thumbnail)

    # Cleanup
    for f in audio_files:
        os.remove(f)
    os.remove(txtfile)
    os.rmdir(temp_folder)

    print("\n✔ All done! Enjoy your merged playlist MP3!")


if __name__ == "__main__":
    main()
