import os
import uuid
import tempfile
import threading
from flask import Flask, request, jsonify, send_file, render_template
import yt_dlp

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(BASE_DIR, "bin")
os.environ["PATH"] = f"{BIN_DIR}:{os.environ.get('PATH', '')}"

COOKIES_PATH = "/etc/secrets/cookies.txt"
# Use system temp folder so nothing lands inside the project folder (keeps GitHub repo clean)
DOWNLOAD_DIR = os.path.join(tempfile.gettempdir(), "streamgrab_downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

VIDEO_FORMATS = {
    "best":   "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "1080p":  "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[height<=1080]",
    "720p":   "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[height<=720]",
    "480p":   "bestvideo[ext=mp4][height<=480]+bestaudio[ext=m4a]/best[height<=480]",
    "360p":   "bestvideo[ext=mp4][height<=360]+bestaudio[ext=m4a]/best[height<=360]",
}

AUDIO_QUALITY = {
    "best": "320",
    "high": "256",
    "medium": "192",
    "low": "128",
}

# In-memory progress tracker: { job_id: {status, percent, filename, error} }
JOBS = {}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/info", methods=["POST"])
def get_info():
    url = request.json.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400
    try:
        ydl_opts = {"quiet": True, "skip_download": True, "noplaylist": True}

        ydl_opts["ffmpeg_location"] = BIN_DIR
        if os.path.exists(COOKIES_PATH):
            ydl_opts["cookiefile"] = COOKIES_PATH

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        return jsonify({
            "title": info.get("title"),
            "thumbnail": info.get("thumbnail"),
            "duration": info.get("duration"),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def run_download(job_id, url, fmt, quality):
    unique_id = str(uuid.uuid4())[:8]
    output_template = os.path.join(DOWNLOAD_DIR, f"%(title)s-{unique_id}.%(ext)s")

    def progress_hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                percent = round(downloaded / total * 100, 1)
            else:
                percent = JOBS[job_id].get("percent", 0)
            JOBS[job_id]["percent"] = percent
            JOBS[job_id]["status"] = "downloading"
        elif d["status"] == "finished":
            JOBS[job_id]["status"] = "processing"
            JOBS[job_id]["percent"] = 100

    common_opts = {
        "outtmpl": output_template,
        "noplaylist": True,
        "concurrent_fragment_downloads": 8,
        "retries": 5,
        "fragment_retries": 5,
        "progress_hooks": [progress_hook],
    }

    if fmt == "mp3":
        bitrate = AUDIO_QUALITY.get(quality, "192")
        ydl_opts = {
            **common_opts,
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": bitrate,
            }],
        }
    else:
        format_string = VIDEO_FORMATS.get(quality, VIDEO_FORMATS["best"])
        ydl_opts = {
            **common_opts,
            "format": format_string,
            "merge_output_format": "mp4",
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            if fmt == "mp3":
                filename = os.path.splitext(filename)[0] + ".mp3"

        ext = os.path.splitext(filename)[1]
        clean_title = info.get("title", "download")
        # remove characters Windows doesn't allow in filenames
        clean_title = "".join(c for c in clean_title if c not in '\\/:*?"<>|')

        JOBS[job_id]["status"] = "done"
        JOBS[job_id]["filename"] = filename
        JOBS[job_id]["download_name"] = clean_title + ext
        JOBS[job_id]["percent"] = 100

    except yt_dlp.utils.DownloadError as e:
        clean_error = str(e).split("ERROR:")[-1].strip()
        JOBS[job_id]["status"] = "error"
        JOBS[job_id]["error"] = clean_error
    except Exception as e:
        JOBS[job_id]["status"] = "error"
        JOBS[job_id]["error"] = str(e)



@app.route("/api/start-download", methods=["POST"])
def start_download():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    fmt = data.get("format", "mp4")
    quality = data.get("quality", "best")

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    if "youtube.com" not in url and "youtu.be" not in url:
        return jsonify({"error": "Unsupported URL. Please paste a valid YouTube link."}), 400

    if fmt not in ("mp4", "mp3"):
        return jsonify({"error": "Unsupported format."}), 400

    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"status": "downloading", "percent": 0, "filename": None, "error": None}
    thread = threading.Thread(target=run_download, args=(job_id, url, fmt, quality), daemon=True)
    thread.start()
    return jsonify({"job_id": job_id})


@app.route("/api/progress/<job_id>")
def progress(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.route("/api/fetch-file/<job_id>")
def fetch_file(job_id):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        return jsonify({"error": "File not ready"}), 400
    filename = job["filename"]
    download_name = job.get("download_name", os.path.basename(filename))
    response = send_file(filename, as_attachment=True, download_name=download_name)
    del JOBS[job_id]
    return response


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)