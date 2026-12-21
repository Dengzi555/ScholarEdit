"""Offline checks with disposable profiles and synthetic comment XML."""
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "scholaredit"
sys.path.insert(0, str(SKILL / "scripts"))
import preferences
import comments
from schedule import plan


class TestSkill(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.home = Path(td.name)
        self.env = dict(os.environ, HOME=td.name, USERPROFILE=td.name,
                        CODEX_HOME=str(self.home/"codex"), CLAUDE_CONFIG_DIR=str(self.home/"claude"))
        self.profile = self.home/".scholaredit"/"preferences.json"

    def cli(self, path, *args, stdin="", ok=True):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", str(path), *args],
                           input=stdin, env=self.env, capture_output=True, text=True,
                           encoding="utf-8", timeout=15)
        self.assertEqual(p.returncode == 0, ok, p.stderr + p.stdout)
        return p.stdout

    def test_fresh_install_reuse_and_reconfigure(self):
        pref = SKILL/"scripts"/"preferences.py"
        self.assertTrue(json.loads(self.cli(pref, "show"))["needs_setup"])
        installer = ROOT/"install.py"
        self.cli(installer, "--host", "codex", stdin="学生甲\n1\n导师甲，Teacher X\n2\n2\n3\n1\n1\n2\n1\n")
        d = json.loads(self.profile.read_text("utf8"))
        self.assertEqual(d, dict(reviewer="学生甲",identify=True,aliases=["导师甲","Teacher X"],
                                 reply="ask",workflow="plan",scope="custom",
                                 modules=["polish","natural"],time="actual"))
        self.cli(installer, "--host", "claude")
        for tool in ("codex","claude"):
            installed = self.home/tool/"skills"/SKILL.name
            self.assertEqual(json.loads(self.cli(installed/"scripts"/"preferences.py","show")),d)
            self.assertFalse(any(installed.rglob("preferences.json")))
        self.cli(installer, "--host", "codex","--setup",stdin="学生乙\n2\n1\n1\n1\n2\n")
        d = json.loads(self.cli(pref,"show"))
        self.assertEqual((d["reply"],d["workflow"],d["aliases"],d["time"]),("auto","direct",[],"demo"))
        self.cli(pref,"save",stdin="{}",ok=False)
        self.assertEqual(d,json.loads(self.cli(pref,"show")))
        d.update(reply="off",scope="academic")
        self.assertEqual(len(json.loads(self.cli(pref,"save",stdin=json.dumps(d)))["modules"]),3)

    def test_previous_preferences(self):
        previous = self.home/".word-revision-skill"/"preferences.json"
        previous.parent.mkdir()
        data = dict(reviewer="Writer", identify=False, aliases=[], reply="off",
                    workflow="plan", scope="word", modules=[], time="actual")
        previous.write_text(json.dumps(data), encoding="utf8")
        self.cli(ROOT/"install.py", "--host", "codex")
        script = self.home/"codex"/"skills"/"scholaredit"/"scripts"/"preferences.py"
        self.assertEqual(json.loads(self.cli(script, "show")), data)
        self.assertFalse(self.profile.exists())
        self.assertEqual(json.loads(previous.read_text("utf8")), data)

    def test_choices(self):
        for reply,flow,scope in itertools.product(preferences.OPTIONS["reply"],preferences.OPTIONS["workflow"],preferences.OPTIONS["scope"]):
            d = preferences.validate(dict(reviewer="Writer",identify=False,aliases=[],
                reply=reply,workflow=flow,scope=scope,modules=["polish"],time="actual"))
            self.assertEqual(len(d["modules"]),{"academic":3,"word":0,"custom":1}[scope])
            self.assertEqual((d["reply"],d["workflow"]),(reply,flow))

    def test_comments(self):
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"'
        doc = self.home/"fixture.docx"
        with ZipFile(doc,"w") as z:
            z.writestr("word/document.xml",f'<w:document {ns}><w:body><w:p><w:commentRangeStart w:id="0"/><w:r><w:t>选中句</w:t></w:r><w:commentRangeEnd w:id="0"/></w:p></w:body></w:document>')
            body = "".join(f'<w:comment w:id="{i}" w:author="{author}"><w:p w14:paraId="{i:08}"><w:r><w:t>批注{i}</w:t></w:r></w:p></w:comment>' for i,author in enumerate(["Teacher X","Writer","Teacher X","Teacher XY"]))
            z.writestr("word/comments.xml",f'<w:comments {ns}>{body}</w:comments>')
            z.writestr("word/commentsExtended.xml",'<w15:commentsEx xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"><w15:commentEx w15:paraId="00000001" w15:paraIdParent="00000000"/><w15:commentEx w15:paraId="00000002" w15:done="1"/></w15:commentsEx>')
        orig = doc.read_bytes()
        result = comments.inspect(doc, {"identify":True,"aliases":["teacher x"]})
        self.assertEqual(result["authors"],{"Teacher X":1,"Teacher XY":1})
        c = result["comments"]
        self.assertEqual(c[0]["anchor"],"选中句")
        self.assertTrue(c[0]["alias_match"])
        self.assertFalse(c[3]["alias_match"])
        self.assertEqual(c[1]["parent"],"0")
        self.assertTrue(c[2]["resolved"])
        self.assertEqual(doc.read_bytes(),orig)
        self.assertNotIn("comments",json.loads(self.cli(SKILL/"scripts"/"comments.py",str(doc),"--authors")))

    def test_revision_seconds(self):
        from revision_seconds import process, update_xml
        from copy import deepcopy
        w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        du = 'http://schemas.microsoft.com/office/word/2023/wordml/word16du'
        xml = (f'<w:document xmlns:w="{w}" xmlns:t="{du}"><w:body>'
               '<w:del w:id="1" w:date="2026-05-08T15:44:00Z" t:dateUtc="2026-05-08T07:44:00Z"/>'
               '<w:ins w:id="2" w:date="2026-05-08T07:44:00Z"/>'
               '<w:ins w:id="3" w:date="2026-05-08T07:44:00Z"/>'
               '</w:body></w:document>').encode()
        plan_data = {"simulated": True, "groups": [
            {"ids": ["1", "2"], "local": "2026-05-08T15:44:23+08:00", "utc": "2026-05-08T07:44:23Z"}]}
        source, out = self.home/"in.docx", self.home/"out.docx"
        with ZipFile(source, "w") as z:
            z.writestr("word/document.xml", xml)
            z.writestr("word/header1.xml", b"unchanged")
        original = source.read_bytes()
        self.assertEqual(process(source, plan_data), 2)
        self.assertEqual(process(source, plan_data, out), 2)
        self.assertEqual(process(out, plan_data), 0)
        self.assertEqual(source.read_bytes(), original)
        with ZipFile(out) as z:
            self.assertEqual(z.read("word/document.xml"), xml.replace(b":00Z", b":23Z", 3))
            self.assertEqual(z.read("word/header1.xml"), b"unchanged")
        with self.assertRaises(FileExistsError):
            process(source, plan_data, out)
        for ids in (["4"], ["1", "1"], []):
            invalid = deepcopy(plan_data)
            invalid["groups"][0]["ids"] = ids
            with self.assertRaises(ValueError):
                update_xml(xml, invalid)
        with self.assertRaises(ValueError):
            update_xml(xml.replace(b":44:", b":45:"), plan_data)
        with self.assertRaises(ValueError):
            update_xml(xml, dict(plan_data, simulated=False))

    def test_schedule(self):
        w = ["2026-05-08T15:00+08:00/2026-05-08T17:00+08:00","2026-05-09T09:00+08:00/2026-05-09T10:00+08:00"]
        t = plan(w, [1,3,5,2,7,1])
        self.assertTrue(t["simulated"])
        self.assertNotIn("author",t)
        self.assertEqual(len(t["groups"]),6)
        self.assertEqual(t["groups"][0]["utc"][:10],"2026-05-08")
        self.assertEqual(t["groups"][-1]["utc"][:10],"2026-05-09")
        with self.assertRaises(ValueError):
            plan(w[::-1],[1])
        with self.assertRaises(ValueError):
            plan(["2026-05-08T15:00/2026-05-08T17:00"],[1])


if __name__ == "__main__":
    unittest.main()
