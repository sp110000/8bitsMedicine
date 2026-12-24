#!/usr/bin/env bash
set -euo pipefail
ff(){ ffmpeg -nostdin -loglevel error -y "$@"; }
for i in {0..29} {164..194} {574..608};do
 printf -v image 'v3/wide%03d.png' "$i"
 cat "$image"
done | ff -f image2pipe -framerate 24 -vcodec png -i - -vf 'crop=342:608:9:28,format=yuv420p,hqdn3d=8:7:8:7,gblur=sigma=1,eq=gamma=0.82:saturation=0.78,scale=720:1280:flags=lanczos,setsar=1' -crf 13 -preset veryfast v3/wide.mp4
title="drawtext=fontfile=/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf:text='L A   L L A V E':fontsize=72:fontcolor=0xffe6bd:x=(w-tw)/2:y=590:enable='gte(t,28.24)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='B Y S P     S T U D I O S':fontsize=19:fontcolor=0xdcbc89:x=(w-tw)/2:y=710:enable='gte(t,28.24)'"
sub="subtitles=v3/dialogue.srt:force_style='FontName=DejaVu Sans,FontSize=13,Outline=0.8,Shadow=0.4,MarginV=35,Alignment=2'"
v3/rain | ff -i v3/face.mp4 -i v3/wide.mp4 -i v3/mix.wav -f rawvideo -pixel_format gray -video_size 720x1280 -framerate 24 -i - -filter_complex "
[0:v]split=3[x][y][z];[1:v]split=3[a][b][c];
[a]trim=end_frame=30,setpts=PTS-STARTPTS[a0];
[x]trim=start_frame=30:end_frame=164,setpts=PTS-STARTPTS[x0];
[b]trim=start_frame=30:end_frame=61,setpts=PTS-STARTPTS[b0];
[y]trim=start_frame=195:end_frame=574,setpts=PTS-STARTPTS[y0];
[c]trim=start_frame=61:end_frame=96,setpts=PTS-STARTPTS[c0];
[z]trim=start_frame=609,setpts=PTS-STARTPTS[z0];
[a0][x0][b0][y0][c0][z0]concat=n=6:v=1:a=0,fps=24,settb=1/24,setpts=N[edit];
[3:v]format=yuv420p[r];[edit][r]blend=c0_mode=screen:c0_opacity=0.45:c1_opacity=1:c2_opacity=1,fade=in:d=0.24,fade=out:st=27.93:d=0.29,$sub,$title,fade=out:st=29.7:d=0.3[v]" -map '[v]' -map 2:a -r 24 -fps_mode cfr -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart v3/La-Llave-V3.mp4
