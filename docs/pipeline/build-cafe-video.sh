#!/usr/bin/env bash
# Builds the site video and poster from the generated 720p video and the clean still.
#
# Steps: extract frames -> upscale 2x with Real-ESRGAN -> scale to 1920x1080 ->
# paste crisp text regions from the clean still over the video (AI video garbles small text) ->
# hide the Gemini sparkle -> 1 s crossfade loop -> MP4 + WebM, plus a WebP poster.
#
# Requirements: ffmpeg (with libx264, libvpx-vp9, libwebp) and the realesrgan-ncnn-vulkan
# macOS release (https://github.com/xinntao/Real-ESRGAN/releases, v0.2.5.0 ncnn build).
#
# Usage:
#   ESRGAN_DIR=/path/to/realesrgan-ncnn-vulkan-dir \
#   ./build-cafe-video.sh ../reference/cafe-master-v2-source.mp4 ../reference/cafe-master-v2.png ./out
set -euo pipefail

VIDEO="${1:?source video}"
STILL="${2:?clean still image}"
OUT="${3:?output dir}"
ESRGAN_DIR="${ESRGAN_DIR:?set ESRGAN_DIR to the realesrgan-ncnn-vulkan folder}"
FFMPEG="${FFMPEG:-ffmpeg}"

# Regions (x:y:w:h in 1920x1080 space) copied from the clean still onto every frame.
# Keep them clear of anything that moves (the barista, cats, kettle).
PATCHES="588:296:175:235 806:333:138:40 793:375:72:68 886:380:70:68 797:448:58:28 123:700:125:262 1750:395:125:230"
# Region of the Gemini sparkle in the bottom-right corner (x:y:w:h).
LOGO="1808:970:76:70"

mkdir -p "$OUT/frames" "$OUT/up"
"$FFMPEG" -hide_banner -loglevel error -y -i "$VIDEO" -an -vsync 0 "$OUT/frames/%04d.png"
"$ESRGAN_DIR/realesrgan-ncnn-vulkan" -i "$OUT/frames" -o "$OUT/up" \
  -n realesr-animevideov3 -s 2 -m "$ESRGAN_DIR/models" -f png

# Clean still, upscaled and scaled to 1080p: the patch source and the poster.
"$ESRGAN_DIR/realesrgan-ncnn-vulkan" -i "$STILL" -o "$OUT/still_x2.png" \
  -n realesr-animevideov3 -s 2 -m "$ESRGAN_DIR/models"
"$FFMPEG" -hide_banner -loglevel error -y -i "$OUT/still_x2.png" -vf scale=1920:1080:flags=lanczos "$OUT/still_1080.png"
"$FFMPEG" -hide_banner -loglevel error -y -i "$OUT/still_1080.png" -c:v libwebp -quality 82 "$OUT/cafe-poster.webp"

# Build the overlay filter graph.
set -- $PATCHES
count=$#
chain="[0:v]scale=1920:1080:flags=lanczos[b0];[1:v]split=$count"
for i in $(seq 1 "$count"); do chain="$chain[s$i]"; done
i=0
prev=b0
for r in $PATCHES; do
  i=$((i + 1))
  IFS=: read -r x y w h <<<"$r"
  chain="$chain;[s$i]crop=$w:$h:$x:$y[c$i];[$prev][c$i]overlay=$x:$y[b$i]"
  prev=b$i
done
IFS=: read -r lx ly lw lh <<<"$LOGO"
chain="$chain;[$prev]delogo=x=$lx:y=$ly:w=$lw:h=$lh[out]"

frames=$(ls "$OUT/up" | wc -l | tr -d ' ')
"$FFMPEG" -hide_banner -loglevel error -y -framerate 24 -i "$OUT/up/%04d.png" -loop 1 -i "$OUT/still_1080.png" \
  -filter_complex "$chain" -map "[out]" -frames:v "$frames" -c:v ffv1 "$OUT/comp.mkv"

# Seamless loop: play seconds 1-9, then crossfade second 9-10 into second 0-1 (9 s total).
"$FFMPEG" -hide_banner -loglevel error -y -i "$OUT/comp.mkv" -filter_complex \
  "[0:v]split=3[a][b][c];[a]trim=1:9,setpts=PTS-STARTPTS[m];[b]trim=9:10,setpts=PTS-STARTPTS[t];[c]trim=0:1,setpts=PTS-STARTPTS[h];[t][h]xfade=transition=fade:duration=1:offset=0[x];[m][x]concat=n=2:v=1:a=0[v]" \
  -map "[v]" -c:v ffv1 "$OUT/loop.mkv"

"$FFMPEG" -hide_banner -loglevel error -y -i "$OUT/loop.mkv" -an -c:v libx264 -crf 22 -preset slow \
  -pix_fmt yuv420p -movflags +faststart "$OUT/cafe-loop.mp4"
"$FFMPEG" -hide_banner -loglevel error -y -i "$OUT/loop.mkv" -an -c:v libvpx-vp9 -crf 32 -b:v 0 -row-mt 1 "$OUT/cafe-loop.webm"

echo "Done: $OUT/cafe-loop.mp4, $OUT/cafe-loop.webm, $OUT/cafe-poster.webp"
echo "Delete $OUT/frames, $OUT/up and the .mkv files when finished (they are large)."
