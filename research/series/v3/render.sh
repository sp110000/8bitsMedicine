#!/usr/bin/env bash
# Run from a private copy of the assets, in a new folder.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
mkdir -p v3
ff(){ ffmpeg -nostdin -loglevel error -y "$@"; }
plate(){ ff -i "$1" -vf "format=rgb24,crop=470:836:$2:$3" -pix_fmt rgb24 -f rawvideo "$4.rgb"; }
plate key.png 0 836 0
plate key.png 471 0 1
plate key2.png 0 836 2
plate key2.png 471 0 3
plate key2.png 0 0 4
plate key2.png 471 836 5
if [[ ${SPEAK:-0} == 1 ]];then python "$src/dialogue.py";fi
python "$src/mix.py"
g++ -O3 -std=c++17 -fopenmp -DBYSP_V3 "$src/../actor.cpp" -o v3/actor
gcc -O3 "$src/../rain.c" -lm -o v3/rain
if [[ ${WIDE:-1} == 1 ]];then
 OPENBLAS_NUM_THREADS=1 python "$src/body.py"
 blender -t 7 -b -noaudio --python-exit-code 1 -P "$src/stage.py" -- {0..33} {164..194} {574..608}
fi
v3/actor | ff -f rawvideo -pix_fmt rgb24 -video_size 470x836 -framerate 24 -i - -vf 'crop=436:776:17:30,scale=720:1280:flags=lanczos,setsar=1,format=yuv420p' -c:v libx264 -crf 12 -preset veryfast v3/face.mp4
if [[ ${FACE_ONLY:-0} == 1 ]];then exit; fi
bash "$src/finish.sh"
