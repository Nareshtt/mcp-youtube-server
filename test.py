import json
import subprocess
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound
)

# ================= CONFIG =================
BROWSER = "firefox"

HISTORY_DEPTH = 80
SUBSCRIPTION_DEPTH = 300
WATCH_LATER_DEPTH = 300
LIKED_DEPTH = 300

CACHE_FILE = "cache_history.json"


# ================= CORE YT-DLP WRAPPER =================
def run_ytdlp(args):
    """
    Always uses flat playlist + dump-json (stable mode)
    """
    cmd = [
        "yt-dlp",
        "--cookies-from-browser", BROWSER,
        "--no-warnings",
        "--ignore-errors",
        "--skip-download",
        "--flat-playlist",
        "--dump-json"
    ]

    cmd.extend(args)

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)

        entries = []
        for line in result.stdout.strip().split("\n"):
            if line:
                entries.append(json.loads(line))

        return entries

    except subprocess.CalledProcessError as e:
        print("STDERR:\n", e.stderr)
        return []


# ================= CACHE SYSTEM =================
def load_history_cache():
    try:
        with open(CACHE_FILE) as f:
            return set(json.load(f))
    except:
        return set()


def save_history_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(list(cache), f)


# ================= HISTORY SYNC =================
def update_history():
    print("⏳ Syncing recent watch history...")
    cache = load_history_cache()

    videos = run_ytdlp([
        "--playlist-end", str(HISTORY_DEPTH),
        "https://www.youtube.com/feed/history"
    ])

    for video in videos:
        vid_id = video.get("id")
        if not vid_id:
            continue

        if vid_id in cache:
            break

        cache.add(vid_id)

    save_history_cache(cache)
    return cache


# ================= FETCHERS =================
def get_subscription_feed():
    print("⏳ Fetching subscription feed...")
    return run_ytdlp([
        "--playlist-end", str(SUBSCRIPTION_DEPTH),
        "https://www.youtube.com/feed/subscriptions"
    ])


def get_watch_later():
    print("⏳ Fetching Watch Later...")
    return run_ytdlp([
        "--playlist-end", str(WATCH_LATER_DEPTH),
        "https://www.youtube.com/playlist?list=WL"
    ])


def get_liked_videos():
    print("⏳ Fetching Liked Videos...")
    return run_ytdlp([
        "--playlist-end", str(LIKED_DEPTH),
        "https://www.youtube.com/playlist?list=LL"
    ])


def search_youtube(query):
    print(f"⏳ Searching '{query}'...")
    return run_ytdlp([
        f"ytsearch20:{query}"
    ])


# ================= TRANSCRIPT =================
def get_transcript(video_id):
    print(f"⏳ Fetching transcript for {video_id}...")
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
        return " ".join([t.text for t in transcript])
    except (TranscriptsDisabled, NoTranscriptFound):
        return "❌ No transcript available."
    except Exception as e:
        return f"❌ Error: {str(e)}"


# ================= DISPLAY =================
def show_videos(videos, history_cache=None, only_new=False):
    filtered = []

    for vid in videos:
        vid_id = vid.get("id")
        if not vid_id:
            continue

        watched = vid_id in history_cache if history_cache else False

        if only_new and watched:
            continue

        filtered.append(vid)

    for i, vid in enumerate(filtered):
        vid_id = vid.get("id")
        title = vid.get("title", "Unknown")
        views = vid.get("view_count", "?")

        watched = vid_id in history_cache if history_cache else False
        state = "✅ Watched" if watched else "🆕 New"

        print(f"  {i+1}. {title} ({views} views) {state}")

    return filtered


def select_video_and_transcript(videos):
    idx = input("\nEnter number to get Transcript (or Enter to go back): ")

    if idx.isdigit():
        idx = int(idx)

        if 1 <= idx <= len(videos):
            vid = videos[idx - 1]

            print(f"\n📄 Transcript for: {vid.get('title')}")
            print("-" * 60)
            print(get_transcript(vid.get("id")))
            input("\n(Press Enter to continue)")


# ================= MAIN =================
def main():
    print("⏳ Initial history sync...")
    history_cache = update_history()

    while True:
        print("\n" + "="*70)
        print(" 📺 PRODUCTIVE YOUTUBE TERMINAL (STABLE FIREFOX MODE)")
        print("="*70)
        print("1. Latest From Subscriptions")
        print("2. Search")
        print("3. Watch History (Recent)")
        print("4. Watch Later")
        print("5. Liked Videos")
        print("6. Direct Transcript by URL")
        print("q. Quit")

        choice = input("\nSelect option: ").strip().lower()

        if choice == "q":
            break

        elif choice == "1":
            history_cache = update_history()
            videos = get_subscription_feed()

            print("\n📺 Latest Subscription Videos:")
            filtered = show_videos(videos, history_cache)

            if input("\nShow only unwatched? (y/n): ").lower() == "y":
                print("\n🆕 Unwatched Only:")
                filtered = show_videos(videos, history_cache, only_new=True)

            select_video_and_transcript(filtered)

        elif choice == "2":
            query = input("Search query: ")
            results = search_youtube(query)
            filtered = show_videos(results, history_cache)
            select_video_and_transcript(filtered)

        elif choice == "3":
            history_cache = update_history()
            recent = run_ytdlp([
                "--playlist-end", str(HISTORY_DEPTH),
                "https://www.youtube.com/feed/history"
            ])

            print("\n📜 Recent Watch History:")
            filtered = show_videos(recent)
            select_video_and_transcript(filtered)

        elif choice == "4":
            wl = get_watch_later()
            filtered = show_videos(wl, history_cache)
            select_video_and_transcript(filtered)

        elif choice == "5":
            liked = get_liked_videos()
            filtered = show_videos(liked, history_cache)
            select_video_and_transcript(filtered)

        elif choice == "6":
            url = input("Enter URL or ID: ")

            if "v=" in url:
                vid_id = url.split("v=")[1].split("&")[0]
            elif "youtu.be/" in url:
                vid_id = url.split("youtu.be/")[1].split("?")[0]
            else:
                vid_id = url

            print("\n📄 Transcript:")
            print("-" * 60)
            print(get_transcript(vid_id))
            input("\n(Press Enter to continue)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye 👋")
