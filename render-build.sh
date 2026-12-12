#!/usr/bin/env bash
set -e

pip install --upgrade pip
pip install -r requirements.txt

mkdir -p bin

# 1. Install static FFmpeg (no apt-get required)
curl -L https://github.com/yt-dlp/FFmpeg-Builds/releases/latest/download/ffmpeg-master-latest-linux64-gpl.tar.xz -o ffmpeg.tar.xz
tar -xf ffmpeg.tar.xz
cp ffmpeg-master-latest-linux64-gpl/bin/ffmpeg ffmpeg-master-latest-linux64-gpl/bin/ffprobe bin/
rm -rf ffmpeg.tar.xz ffmpeg-master-latest-linux64-gpl

# 2. Install Deno (default JS runtime for yt-dlp)
curl -fsSL https://deno.land/install.sh | DENO_INSTALL="$PWD/bin/deno_dir" sh
cp bin/deno_dir/bin/deno bin/
rm -rf bin/deno_dir

chmod +x bin/ffmpeg bin/ffprobe bin/deno
