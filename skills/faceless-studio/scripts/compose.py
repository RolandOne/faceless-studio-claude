#!/usr/bin/env python3
"""Timed edit of stills and local clips, with optional slow moves and a mixed audio track."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from decimal import Decimal


def check(ok, message):
    if not ok:
        raise ValueError(message)


def compose(spec, output):
    data=json.loads(spec.read_text())
    width,height,fps=(data[k] for k in ("width","height","fps"))
    check(all(type(n) is int and n>0 for n in (width,height,fps)) and width%2==height%2==0,
          "Choose positive even dimensions and an integer frame rate")
    check(output.suffix.lower()==".mp4" and not output.exists(), "Choose a new MP4 path")
    check(isinstance(data["shots"],list) and data["shots"],"Provide at least one shot")

    def media(name):
        path=(spec.resolve().parent/name).resolve()
        check(path.is_file() and path.is_relative_to(spec.resolve().parent),"Use local media beside the timeline")
        return str(path)

    cmd=["ffmpeg","-v","error","-nostdin","-n"]
    filters=[]
    frames=0
    moves={"zoom-in":("1+0.12*on/{n}",None,None),"zoom-out":("1.12-0.12*on/{n}",None,None),
           "pan-right":("1.12","(iw-iw/zoom)*on/{n}",None),"pan-left":("1.12","(iw-iw/zoom)*(1-on/{n})",None),
           "pan-down":("1.12",None,"(ih-ih/zoom)*on/{n}"),"pan-up":("1.12",None,"(ih-ih/zoom)*(1-on/{n})")}
    for i,shot in enumerate(data["shots"]):
        check(("image" in shot) != ("clip" in shot) and not shot.get("uses"),
              "Stills only. Each shot is one image or one clip. Use a renderer for layered shots.")
        check(("frames" in shot) != ("seconds" in shot), "Choose either frames or seconds per shot")
        length=Decimal(str(shot["frames"])) if "frames" in shot else Decimal(str(shot["seconds"]))*fps
        check(length.is_finite() and length>=1 and length==int(length),"Use whole frames for each duration")
        count=int(length)
        frames+=count
        fit=(f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
             f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p")
        if "clip" in shot:
            clip=media(shot["clip"])
            check(Path(clip).suffix.lower() in (".mp4",".mov",".m4v",".mkv",".webm"),"Unsupported clip")
            start=float(shot.get("start",0))
            check(start>=0,"Clip start must not be negative")
            cmd+=["-ss",f"{start:.3f}","-i",clip]
            filters.append(f"[{i}:v:0]fps={fps},{fit},tpad=stop_mode=clone:stop=-1,"
                           f"trim=end_frame={count},setpts=PTS-STARTPTS[v{i}]")
            continue
        image=media(shot["image"])
        check(Path(image).suffix.lower() in (".png",".jpg",".jpeg",".webp"),"Unsupported still image")
        move=shot.get("motion")
        if move:
            check(move in moves,"Unknown motion. Use "+", ".join(sorted(moves)))
            z,x,y=(part.format(n=count) if part else None for part in moves[move])
            cmd+=["-i",image]
            filters.append(f"[{i}:v]scale={width*2}:{height*2}:force_original_aspect_ratio=increase,"
                           f"crop={width*2}:{height*2},zoompan=z='{z}':x='{x or 'iw/2-(iw/zoom/2)'}':"
                           f"y='{y or 'ih/2-(ih/zoom/2)'}':d={count}:s={width}x{height}:fps={fps},"
                           f"setsar=1,format=yuv420p,trim=end_frame={count},setpts=PTS-STARTPTS[v{i}]")
            continue
        cmd+=["-loop","1","-framerate",str(fps),"-i",image]
        filters.append(f"[{i}:v]{fit},trim=end_frame={count},setpts=PTS-STARTPTS[v{i}]")
    n=len(data["shots"])
    filters.append("".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0[v]")
    duration=frames/fps
    if data.get("audio"):
        audio=media(data["audio"])
        seconds=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                           "-of","default=nw=1:nk=1",audio],text=True))
        check(seconds<=duration+1/fps,"Audio would be cut off. Extend the timeline.")
        cmd+=["-i",audio]
    cmd+=["-filter_complex",";".join(filters),"-map","[v]","-c:v","libx264","-pix_fmt","yuv420p","-r",str(fps)]
    if data.get("audio"):
        cmd+=["-map",f"{n}:a:0","-af","apad","-c:a","aac","-ar","48000","-ac","2"]
    cmd+=["-t",str(duration),"-movflags","+faststart",str(output.resolve())]
    subprocess.run(cmd,check=True)
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(output.resolve()),"-f","null","-"],check=True)
    return {"output":str(output),"seconds":duration,"frames":frames}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timeline",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(compose(args.timeline,args.output)))
    except (KeyError,ValueError,TypeError,ArithmeticError,OSError,subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
