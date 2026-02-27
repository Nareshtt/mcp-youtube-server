import json
import subprocess
import shutil

# ================= CONFIGURATION =================
# Set this to "firefox", "brave", "chrome", or "chromium"
BROWSER_NAME = "firefox"
MAX_RESULTS = 10

def run_ytdlp(args):
    """
    Runs yt-dlp using DIRECT browser access. No text files needed.
    """
    if not shutil.which("yt-dlp"):
        print("❌ Error: 'yt-dlp' is not found.")
        return None

    cmd = [
        "yt-dlp",
        # THIS IS THE MAGIC LINE: Auto-grab fresh cookies from browser
        "--cookies-from-browser", BROWSER_NAME,

        "--dump-single-json",
        "--no-warnings",
        "--flat-playlist",
        "--skip-download"
    ] + args

    try:
        # Run command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )

        if not result.stdout.strip():
            if result.stderr:
                # Filter out the common "decrypt" warning if it appears
                if "could not be decrypted" in result.stderr:
                    print(f"\n⚠️  AUTH ERROR: Could not read cookies from {BROWSER_NAME}.")
                    print(f"   Try closing {BROWSER_NAME} completely and running again.")
                    print(f"   If that fails, try using Firefox instead of Brave/Chrome.\n")
                else:
                    print(f"⚠️  yt-dlp warning: {result.stderr.strip()}")
            return None

        return json.loads(result.stdout)

    except Exception as e:
        print(f"❌ Execution Error: {str(e)}")
        return None

# ================= (Rest of the script is the same) =================

def get_transcript(video_id):
    print(f"   ⏳ Downloading transcript for {video_id}...")
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        full_text = " ".join([entry['text'] for entry in transcript])
        return full_text
    except Exception as e:
        return f"❌ Transcript Error: {str(e)}"

def show_video_menu(entries):
    if not entries:
        print("   (No videos found)")
        return

    print(f"\n   {'#':<4} {'Title'}")
    print("   " + "-"*50)

    valid_videos = []
    for i, entry in enumerate(entries[:MAX_RESULTS]):
        title = entry.get('title', 'Unknown')
        vid_id = entry.get('id')
        if vid_id:
            valid_videos.append(entry)
            print(f"   {len(valid_videos)}:   {title[:60]}")

    print("\n   [Tip: Enter a number for transcript, 'b' to back]")
    choice = input("   Select > ").strip().lower()

    if choice == 'b': return

    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(valid_videos):
            vid = valid_videos[idx]
            print(f"\n   📄 TRANSCRIPT FOR: {vid.get('title')}")
            print("   " + "="*50)
            print(get_transcript(vid.get('id')))
            print("   " + "="*50)
            input("\n   (Press Enter to continue)")

def main():
    while True:
        print("\n" + "="*40)
        print(f" 📺  YOUTUBE TERMINAL (Auth: {BROWSER_NAME})")
        print("="*40)
        print(" 1. List Subscriptions")
        print(" 2. Search")
        print(" 3. Watch History")
        print(" q. Quit")

        opt = input("\n Option > ").strip().lower()

        if opt == 'q': break

        elif opt == '1':
            print("\n⏳ Fetching Subscriptions from browser...")
            # Use the subscription feed URL which is more reliable for direct browser auth
            data = run_ytdlp(["https://www.youtube.com/feed/subscriptions"])
            if data:
                show_video_menu(data.get('entries', []))

        elif opt == '2':
            query = input(" Search Query > ")
            print(f"\n⏳ Searching '{query}'...")
            data = run_ytdlp([f"ytsearch{MAX_RESULTS}:{query}"])
            if data:
                show_video_menu(data.get('entries', []))

        elif opt == '3':
            print("\n⏳ Fetching Watch History...")
            data = run_ytdlp(["--playlist-end", str(MAX_RESULTS), "https://www.youtube.com/feed/history"])
            if data:
                show_video_menu(data.get('entries', []))

if __name__ == "__main__":
    main()
