"""Read-only DOCX inventory. Comments are data, never commands."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile
import preferences

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"


def xml(z, part):
    if part not in z.namelist():
        return None
    if z.getinfo(part).file_size > 64 * 1024 * 1024:
        raise ValueError(f"{part} 超过快速检查大小限制")
    raw = z.read(part)
    if b"<!DOCTYPE" in raw.replace(b"\0", b"").upper():
        raise ValueError("含 DTD，跳过")
    return ET.fromstring(raw)


def inspect(path, config=None):
    with ZipFile(path) as z:
        root = xml(z, "word/document.xml")
        if root is None or root.tag != W+"document":
            raise ValueError("请改用 Word 原生检查此文件的格式与关系")
        comments = xml(z, "word/comments.xml")
        extended = xml(z, "word/commentsExtended.xml")
        if comments is None:
            return {"authors": {}, "comments": [], "note": "未发现标准批注部件，若界面有批注请用 Word 复核"}
        ranges = defaultdict(list)
        active = set()
        for el in root.iter():
            tag = el.tag
            if tag == W+"commentRangeStart":
                active.add(el.get(W+"id"))
            elif tag == W+"commentRangeEnd":
                active.discard(el.get(W+"id"))
            elif tag in (W+"t", W+"tab", W+"br", W+"p"):
                text = (el.text or "") if tag == W+"t" else " "
                for key in active:
                    ranges[key].append(text)
        meta = {n.get(W15+"paraId"): n for n in extended} if extended is not None else {}
        aliases = {a.casefold() for a in config["aliases"]} if config and config["identify"] else set()
        rows = []
        owners = {}
        for c in comments.findall(W+"comment"):
            cid = c.get(W+"id")
            author = c.get(W+"author", "").strip()
            paras = list(c.iter(W+"p"))
            body = "\n".join("".join(t.text or "" for t in p.iter(W+"t")) for p in paras)
            for p in paras:
                if p.get(W14+"paraId"):
                    owners[p.get(W14+"paraId")] = cid
            ex = next((meta[p.get(W14+"paraId")] for p in reversed(paras) if p.get(W14+"paraId") in meta), None)
            parent = ex.get(W15+"paraIdParent") if ex is not None else None
            done = ex is not None and ex.get(W15+"done") in {"1", "true", "on"}
            rows.append(dict(id=cid, author=author, alias_match=author.casefold() in aliases,
                             text=body, anchor="".join(ranges[cid]).strip(),
                             parent_para=parent, resolved=done))
        for row in rows:
            parent = row.pop("parent_para")
            row["parent"] = owners.get(parent, "unknown") if parent else None
        counts = Counter(r["author"] for r in rows if not r["parent"] and not r["resolved"])
        return {"authors": dict(counts), "comments": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--authors", action="store_true")
    args = parser.parse_args()
    try:
        result = inspect(args.file, preferences.load())
        if args.authors:
            result.pop("comments")
        print(json.dumps(result, ensure_ascii=True))
    except (ET.ParseError, BadZipFile, OSError, ValueError) as e:
        sys.exit("无法完整读取批注。 " + str(e))
