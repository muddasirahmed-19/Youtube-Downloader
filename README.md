# Local YouTube Downloader

A simple local web app (Flask + yt-dlp) that lets you download YouTube videos as MP4 or audio as MP3, through a clean browser based UI running on `localhost`.

Built as a personal learning project to practice Flask, REST APIs, and working with third party libraries like `yt-dlp`.

This project is for **personal, educational use only**. It is designed to run locally on your own machine for downloading content you have the right to download (e.g. your own uploads, Creative Commons content, or personal backups).

Downloading copyrighted material without permission may violate YouTube's Terms of Service and copyright law. This project is **not intended to be deployed as a public service**, and the author does not condone using it to infringe on content creators' rights.

## Features

- Paste a YouTube link, choose MP4 (video) or MP3 (audio)
- Clean, minimal web interface
- Runs entirely locally (no data leaves your machine)

## Tech Stack

- **Backend:** Python, Flask
- **Download engine:** [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- **Frontend:** HTML, CSS, vanilla JavaScript

## Setup

1. Clone this repo:
   ```bash
   git clone https://github.com/yourusername/yt-downloader.git
   cd yt-downloader
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Install FFmpeg (required for audio extraction/merging):
   ```bash
   ffdl install
   ```
   Restart your terminal afterward, then verify with `ffmpeg -version`.

4. Run the app:
   ```bash
   python app.py
   ```

5. Open your browser to `http://127.0.0.1:5000`

## Project Structure

```
yt-downloader/
├── app.py              # Flask backend
├── assets
│   ├── portfolio-icon.svg
│   └── YouTube Download.png
├── templates/
│   └── index.html      # Frontend UI
├── requirements.txt
├── .gitignore
└── README.md
```

## License

MIT --- feel free to learn from or build on this code for your own personal projects.
