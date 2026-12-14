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
