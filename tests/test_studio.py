import datetime as dt
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO=Path(__file__).resolve().parents[1]
TOOLS=REPO/"skills/faceless-studio/scripts"
DAY=str(dt.date.today()+dt.timedelta(days=4))


class Studio(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=REPO)
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.ch=self.base/"alpha"
        self.cmd("init","alpha")
        self.job=self.ch/"episodes"/"one"
        self.master=self.job/"master.mp4"

    def cmd(self,*args,fail=False,tool="studio.py"):
        root=["--root",self.base] if tool=="studio.py" else []
        proc=subprocess.run([sys.executable,"-B",TOOLS/tool,*root,*args],text=True,capture_output=True,timeout=20)
        if fail:
            self.assertNotEqual(proc.returncode,0,args)
            return proc.stderr
        self.assertEqual(proc.returncode,0,proc.stderr)
        return json.loads(proc.stdout)

    def configure(self):
        p=self.ch/"profile.json"
        data=json.loads(p.read_text())
        data.update(style_version="owner-choice",route="owner-defined",weekdays=list(range(1,8)),local_time="14:10",
                    timezone="Etc/UTC",platforms={"first":"acct-a","second":"acct-b"})
        p.write_text(json.dumps(data))
        (self.ch/"STYLE.md").write_text("Test-only approved brief")
        self.cmd("plan","alpha",DAY)
        self.job.mkdir()
        self.master.write_bytes(b"synthetic ledger fixture")
        (self.job/"review.md").write_text("Test-only data")
        data={"destinations":{k:dict(account_id=v,title="test",caption="test",visibility="test")
                             for k,v in data["platforms"].items()}}
        (self.job/"release.json").write_text(json.dumps(data))

    def approve(self):
        staged=self.cmd("stage","alpha",DAY,"one")
        self.cmd("approve","alpha",DAY,staged["fingerprint"],"fixture")
        return staged

    def test_blank_and_isolated(self):
        profile=json.loads((self.ch/"profile.json").read_text())
        self.assertTrue(all(x is None or x==[] or x=={} for x in profile.values()))
        self.cmd("plan","alpha",DAY,fail=True)
        self.cmd("init","../bad",fail=True)
        self.cmd("init","alpha",fail=True)
        self.cmd("init","beta")
        self.configure()
        self.assertEqual(json.loads((self.base/"beta/profile.json").read_text()),profile)
        self.assertEqual(len(self.cmd("status")["calendar"]),30)
        self.assertEqual(self.cmd("plan","alpha",DAY)["added"],[])
        self.cmd("stage","beta",DAY,"one",fail=True)

    def test_pilot_starts_private_and_resumes_without_overwriting(self):
        self.cmd("pilot","alpha","--idea","Wrong channel",fail=True)
        self.cmd("pilot","new","--idea"," ",fail=True)
        pilot=self.cmd("pilot","new","--idea","Hidden machines")
        self.assertEqual(len(pilot["episodes"]),10)
        self.assertEqual(self.cmd("status")["calendar"],[])
        root=self.base/"new"
        self.assertEqual(sorted(p.name for p in (root/"episodes").iterdir()),
                         [r["episode"] for r in pilot["episodes"]])
        (root/"episodes"/"ep01-v1"/"master.mp4").write_bytes(b"private")
        self.cmd("pilot","new","--idea","Overwrite",fail=True)
        resumed=self.cmd("pilot","new")
        self.assertEqual(resumed["idea"],"Hidden machines")
        self.assertEqual(resumed["episodes"][0]["files"],["master.mp4"])
        self.assertEqual(resumed["episodes"][0]["state"],"local")
        self.assertEqual(resumed["results"],[])
        self.cmd("pilot","beta","--idea","Another test")
        pilots=self.cmd("status")["pilots"]
        self.assertEqual([(p["channel"],p["masters_present"],p["total"]) for p in pilots],
                         [("beta",0,10),("new",1,10)])
        (self.base/"beta"/"pilot.json").write_text("{}")
        pilots=self.cmd("status")["pilots"]
        self.assertIn("error",pilots[0])
        self.assertEqual(pilots[1]["idea"],"Hidden machines")

    def test_pilot_counts_each_live_episode_once_per_window_and_platform(self):
        self.configure()
        self.approve()
        self.cmd("record","alpha",DAY,"first","live","https://example.invalid/one")
        self.cmd("record","alpha",DAY,"second","scheduled","test-receipt")
        for hours,views in (("22","9"),("24","100"),("24","120"),("28","500"),("168","900")):
            self.cmd("metric","alpha",DAY,"first",hours,views)
        next_day=str(dt.date.fromisoformat(DAY)+dt.timedelta(days=1))
        shutil.copytree(self.job,self.job.parent/"two")
        (self.job.parent/"two"/"master.mp4").write_bytes(b"another fixture")
        two=self.cmd("stage","alpha",next_day,"two")
        self.cmd("approve","alpha",next_day,two["fingerprint"],"fixture")
        self.cmd("record","alpha",next_day,"first","live","https://example.invalid/two")
        self.cmd("record","alpha",next_day,"second","live","https://example.invalid/other")
        self.cmd("metric","alpha",next_day,"first","25","80","--shares","0")
        self.cmd("metric","alpha",next_day,"second","24","1000")
        (self.ch/"pilot.json").write_text(json.dumps(dict(idea="test",episodes=["one","two"])))
        report=self.cmd("pilot","alpha")
        self.assertEqual(report["episodes"][0]["posts"]["second"]["state"],"scheduled")
        self.assertEqual(self.cmd("status")["pilots"][0]["recorded_posts"],
                         {"first":{"live":2},"second":{"scheduled":1,"live":1}})
        self.assertEqual(report["episodes"][1]["missing_windows"]["first"],[168])
        daily,weekly,other=report["results"]
        self.assertEqual(daily["medians"]["views"],dict(value=100,n=2))
        self.assertEqual(daily["medians"]["shares_per_1000"],dict(value=0,n=1))
        self.assertEqual(weekly["medians"]["views"],dict(value=900,n=1))
        self.assertEqual(other["medians"]["views"],dict(value=1000,n=1))
        self.cmd("withdraw","alpha",DAY)
        self.assertEqual(self.cmd("pilot","alpha")["results"][0]["n"],1)

    def test_account_hash_and_approvals(self):
        self.configure()
        self.cmd("stage","alpha",DAY,"one")
        self.cmd("preflight","alpha",DAY,"first","acct-a",fail=True)
        self.cmd("approve","alpha",DAY,"bad","test",fail=True)
        self.approve()
        self.cmd("preflight","alpha",DAY,"first","acct-b",fail=True)
        self.cmd("preflight","alpha",DAY,"first","acct-a")
        for p in (self.master,self.job/"release.json",self.ch/"STYLE.md",self.ch/"profile.json"):
            original=p.read_bytes()
            p.write_bytes(original+b" ")
            self.cmd("preflight","alpha",DAY,"first","acct-a",fail=True)
            p.write_bytes(original)

    def test_two_destinations_and_withdrawal(self):
        self.configure()
        self.approve()
        self.cmd("record","alpha",DAY,"first","scheduled","receipt")
        self.cmd("preflight","alpha",DAY,"first","acct-a",fail=True)
        self.cmd("preflight","alpha",DAY,"second","acct-b")
        self.cmd("record","alpha",DAY,"first","scheduled","receipt",fail=True)
        self.cmd("metric","alpha",DAY,"first","24","1",fail=True)
        self.cmd("record","alpha",DAY,"first","live","https://example.invalid/verified")
        metric=self.cmd("metric","alpha",DAY,"first","24","250","--subs","2")
        self.assertEqual(metric["subs_per_1000"],8)
        self.assertEqual(self.cmd("withdraw","alpha",DAY)["reconcile_externally"],["first"])
        self.cmd("preflight","alpha",DAY,"second","acct-b",fail=True)
        self.cmd("stage","alpha",DAY,"one",fail=True)
        self.cmd("record","alpha",DAY,"first","removed","fixture")
        self.cmd("stage","alpha",DAY,"one",fail=True)
        self.master.write_bytes(b"replacement")
        self.cmd("stage","alpha",DAY,"one")
        self.cmd("preflight","alpha",DAY,"second","acct-b",fail=True)

    def test_studio_upload_needs_its_own_yes_and_runs_once(self):
        self.configure()
        up=("upload","alpha",DAY,"first","acct-a")
        self.cmd(*up,fail=True)
        self.approve()
        self.cmd(*up,fail=True)  # an ordinary approval leaves the upload to the owner
        self.assertEqual(self.cmd("status")["calendar"][0]["posts"],{})
        slots=json.loads((self.ch/"calendar.json").read_text())
        self.cmd("approve","alpha",DAY,slots[DAY]["package"]["fingerprint"],"fixture","--upload","studio")
        self.cmd("upload","alpha",DAY,"first","acct-b",fail=True)
        original=self.master.read_bytes()
        self.master.write_bytes(b"changed after the yes")
        self.cmd(*up,fail=True)
        self.master.write_bytes(original)
        self.cmd("record","alpha",DAY,"first","not-found","library",fail=True)
        self.assertEqual(self.cmd(*up)["state"],"upload started")
        self.cmd(*up,fail=True)  # a timeout cannot become a second post
        self.cmd("preflight","alpha",DAY,"first","acct-a",fail=True)
        self.cmd("record","alpha",DAY,"first","not-found","library checked")
        self.cmd(*up)
        self.cmd("record","alpha",DAY,"first","scheduled","receipt")
        self.cmd(*up,fail=True)
        self.cmd("upload","alpha",DAY,"second","acct-b")
        self.assertEqual(sorted(self.cmd("withdraw","alpha",DAY)["reconcile_externally"]),["first","second"])
        self.cmd("record","alpha",DAY,"second","not-found","library checked")
        self.cmd("upload","alpha",DAY,"second","acct-b",fail=True)

    def test_saves_and_shares(self):
        self.configure()
        self.approve()
        self.cmd("record","alpha",DAY,"first","live","https://example.invalid/verified")
        args=("metric","alpha",DAY,"first","24")
        empty=self.cmd(*args,"0","--shares","0")
        self.assertIsNone(empty["saves"])
        self.assertEqual(empty["shares"],0)
        self.assertIsNone(empty["shares_per_1000"])
        for flag in ("--shares","--saves"):
            self.cmd(*args,"100",flag,"-1",fail=True)
        row=self.cmd(*args,"300","--shares","1","--saves","0","--subs","-3")
        self.assertEqual(row["shares_per_1000"],3.333)
        self.assertEqual(row["saves_per_1000"],0)
        self.assertEqual(row["subs_per_1000"],-10)
        slots=json.loads((self.ch/"calendar.json").read_text())
        self.assertEqual(slots[DAY]["metrics"],[empty,row])

    def test_cleanup(self):
        self.configure()
        frame=self.job/"scratch/frames/f0001.png"
        frame.parent.mkdir(parents=True)
        frame.write_bytes(b"frame")
        source=frame.parent/"source.png"
        source.write_bytes(b"original")
        self.cmd("cleanup","alpha",DAY,"--apply",fail=True)
        self.approve()
        self.assertEqual(self.cmd("cleanup","alpha",DAY)["files"],1)
        for name in ("BUSY","KEEP_BUILD"):
            (self.job/name).touch()
            self.cmd("cleanup","alpha",DAY,"--apply",fail=True)
            (self.job/name).unlink()
        link=frame.parent/"f999.png"
        link.symlink_to(source)
        self.cmd("cleanup","alpha",DAY,"--apply",fail=True)
        link.unlink()
        self.assertTrue(frame.exists())
        self.cmd("cleanup","alpha",DAY,"--apply")
        self.assertTrue(source.exists() and self.master.exists() and not frame.exists())
        self.assertEqual(self.cmd("cleanup","alpha",DAY,"--apply")["files"],0)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"optional FFmpeg tools")
    def test_image_sequence(self):
        def generate(src,out):
            subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i",src,"-t","0.4",
                            *([] if out.endswith(".wav") else ["-frames:v","1"]),self.base/out],check=True)
        generate("color=red:s=64x48","a.png")
        generate("color=blue:s=48x64","b.png")
        generate("sine=frequency=330","audio.wav")
        spec=self.base/"timeline.json"
        for sound in (False,True):
            data=dict(width=96,height=64,fps=20,shots=[dict(image=name,seconds=.5) for name in ("a.png","b.png")])
            if sound:
                data["audio"]="audio.wav"
            spec.write_text(json.dumps(data))
            out=self.base/f"sample-{sound}.mp4"
            self.cmd(spec,out,tool="compose.py")
            raw=subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",out])
            streams=json.loads(raw)["streams"]
            self.assertEqual(len(streams),1+int(sound))
            self.assertEqual(int(streams[0]["nb_frames"]),20)
            self.cmd(spec,out,tool="compose.py",fail=True)


if __name__=="__main__":
    unittest.main()
