#!/usr/bin/env bash
# Run from the private asset folder, outside the repo.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
ff(){ ffmpeg -nostdin -loglevel error -y "$@"; }
plate(){
 ff -i "$1" -vf "format=rgb24,crop=470:836:$2:$3" -pix_fmt rgb24 -f rawvideo "$4.rgb"
}
plate key.png 0 836 0
plate key.png 471 0 1
plate key2.png 0 836 2
plate key2.png 471 0 3
plate key2.png 0 0 4
plate key2.png 471 836 5
if [[ ! -e take/track.txt || "${REBUILD:-0}" == 1 ]];then
 node "$src/phonemes.cjs"
fi
python "$src/performance.py"
g++ -std=c++17 -O3 -fopenmp "$src/actor.cpp" -o actor
gcc -O3 "$src/rain.c" -lm -o rain
./actor | ff -f rawvideo -pix_fmt rgb24 -video_size 470x836 -framerate 24 -i - -vf 'crop=436:776:17:30,scale=720:1280:flags=lanczos,setsar=1,format=yuv420p' -c:v libx264 -crf 12 -preset veryfast take/acting.mp4
title="drawtext=fontfile=/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf:text='L A   L L A V E':fontsize=72:fontcolor=0xffe6bd:x=(w-tw)/2:y=590:enable='gte(t,28.25)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='B Y S P     S T U D I O S':fontsize=19:fontcolor=0xdcbc89:x=(w-tw)/2:y=710:enable='gte(t,28.25)'"
sub="subtitles=0.srt:force_style='FontName=DejaVu Sans,FontSize=13,Outline=0.8,Shadow=0.4,MarginV=35,Alignment=2'"
./rain | ff -i take/acting.mp4 -i mix0.wav -f rawvideo -pixel_format gray -video_size 720x1280 -framerate 24 -i - -filter_complex "[2:v]format=yuv420p[r];[0:v][r]blend=c0_mode=screen:c0_opacity=0.47:c1_opacity=1:c2_opacity=1,fade=in:d=0.2,fade=out:st=27.97:d=0.26,$sub,$title,fade=out:st=29.7:d=0.3[v]" -map '[v]' -map 1:a -c:v libx264 -preset veryfast -crf 16 -c:a aac -b:a 128k -ar 44100 -movflags +faststart take/La-Llave-V2.mp4
