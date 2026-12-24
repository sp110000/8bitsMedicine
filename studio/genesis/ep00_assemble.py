"""EP00: concatena planos, mezcla audio, quema subtítulos y añade título/créditos. Salida 1080x1920 24 fps H.264+AAC.

Uso: PYTHONPATH=. python -m studio.genesis.ep00_assemble
"""
from __future__ import annotations
import json, subprocess
from pathlib import Path

OUT = Path("output/genesis/ep00")
FINAL = OUT / "GENESIS_EP00_El_experimento_1080x1920.mp4"
ORDER = ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08A", "P08B", "P09", "P10"]
STYLE = ("FontName=Inter,FontSize=13,PrimaryColour=&H00F2F2F2,OutlineColour=&H80000000,BorderStyle=1,"
         "Outline=1.2,Shadow=0,MarginV=150,Alignment=2")


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main():
    lst = OUT / "concat.txt"
    lst.write_text("".join(f"file '{(OUT / f'GENESIS_EP00_{s}_1080x1920.mp4').resolve()}'\n" for s in ORDER))
    silent = OUT / "ep00_picture.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)])
    srt = (OUT / "audio/EP00.srt").resolve()
    vf = (f"subtitles={srt}:force_style='{STYLE}',"
          "drawtext=fontfile=/usr/share/fonts/opentype/inter/Inter-Light.otf:text='G É N E S I S':fontcolor=white:fontsize=78:"
          "x=(w-tw)/2:y=h*0.22:alpha='if(lt(t,1.2),0,if(lt(t,2.2),t-1.2,if(lt(t,4.6),1,max(0,5.4-t))))',"
          "drawtext=fontfile=/usr/share/fonts/opentype/inter/Inter-Light.otf:text='EP 00 · EL EXPERIMENTO':fontcolor=white@0.8:fontsize=30:"
          "x=(w-tw)/2:y=h*0.22+110:alpha='if(lt(t,1.8),0,if(lt(t,2.8),t-1.8,if(lt(t,4.6),1,max(0,5.4-t))))',"
          "drawtext=fontfile=/usr/share/fonts/opentype/inter/Inter-Light.otf:text='BySP Studios':fontcolor=white@0.7:fontsize=28:"
          "x=(w-tw)/2:y=h*0.88:enable='gt(t,73.2)':alpha='min(1,(t-73.2)/0.8)'")
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(OUT / "audio/EP00_mix.wav"), "-vf", vf,
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "24",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(FINAL)])
    p = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(FINAL)]))
    print(FINAL, p["format"]["duration"], [s["codec_name"] for s in p["streams"]])


if __name__ == "__main__":
    main()
