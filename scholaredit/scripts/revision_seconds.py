"""Check or restore planned seconds in explicitly selected demo revisions."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from xml.parsers import expat
from zipfile import ZipFile, BadZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
UTC = "{http://schemas.microsoft.com/office/word/2023/wordml/word16du}dateUtc"
PART = "word/document.xml"
STAMP = re.compile(rb"""(?:^|\s)(?:[\w.-]+:)?(?:date|dateUtc)\s*=\s*["'](\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)["']""")


def expected(plan):
    if plan.get("simulated") is not True or not plan.get("groups"):
        raise ValueError("Use a nonempty simulated plan")
    by_id = {}
    for group in plan["groups"]:
        local = datetime.fromisoformat(group["local"].replace("Z", "+00:00"))
        if local.tzinfo is None or local.microsecond:
            raise ValueError("Expected local time with whole seconds and a UTC offset")
        utc = local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if group["utc"] != utc or not isinstance(group.get("ids"), list) or not group["ids"]:
            raise ValueError("Check group utc and ids")
        for key in group["ids"]:
            key = str(key)
            if not key.isdecimal() or key in by_id:
                raise ValueError("Each revision ID must occur exactly once")
            by_id[key] = (local.strftime("%Y-%m-%dT%H:%M:%SZ"), utc)
    return by_id


def update_xml(raw, plan):
    """Patch only the two second digits. Preserve prefixes, offsets and all other bytes."""
    if b"<!DOCTYPE" in raw.upper() or b"\x00" in raw:
        raise ValueError("Expected standard UTF-8 Word XML without DTD")
    targets = expected(plan)
    found, changed = set(), set()
    result = bytearray(raw)
    parser = expat.ParserCreate(namespace_separator="}")

    def inspect(name, attrs):
        key = attrs.get(W[1:] + "id")
        if key not in targets or name not in (W[1:] + "ins", W[1:] + "del"):
            return
        if key in found:
            raise ValueError("Ambiguous revision ID " + key)
        found.add(key)
        start = parser.CurrentByteIndex
        end = raw.index(b">", start)
        matches = list(STAMP.finditer(raw, start, end))
        fields = [attrs[W[1:] + "date"]]
        if UTC[1:] in attrs:
            fields.append(attrs[UTC[1:]])
        if sorted(m[1].decode() for m in matches) != sorted(fields):
            raise ValueError("Unsupported timestamp in revision " + key)
        local, utc = targets[key]
        if len(fields) == 2 and fields[1][:17] != utc[:17]:
            raise ValueError("UTC minute mismatch for revision " + key)
        for match in matches:
            stamp = match[1].decode()
            if stamp[:17] not in (local[:17], utc[:17]):
                raise ValueError("Minute mismatch for revision " + key)
            if stamp[17:19] != utc[17:19]:
                changed.add(key)
                pos = match.start(1) + 17
                result[pos:pos + 2] = utc[17:19].encode()

    parser.StartElementHandler = inspect
    parser.Parse(raw, True)
    if found != set(targets):
        raise ValueError("Missing revision IDs. Recheck IDs after saving in Word.")
    return bytes(result), len(changed)


def process(source, plan, output=None):
    with ZipFile(source) as src:
        if src.namelist().count(PART) != 1 or src.getinfo(PART).file_size > 64 * 1024 * 1024:
            raise ValueError("Expected one standard document.xml up to 64 MiB")
        data, n = update_xml(src.read(PART), plan)
        if output is not None:
            if any(p.startswith("_xmlsignatures/") for p in src.namelist()):
                raise ValueError("Cannot edit a signed package")
            with ZipFile(output, "x") as dst:
                for info in src.infolist():
                    dst.writestr(info, data if info.filename == PART else src.read(info))
    if output is not None:
        with ZipFile(output) as check:
            if check.testzip() or update_xml(check.read(PART), plan)[1]:
                raise ValueError("Output verification failed")
    return n


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("document", type=Path)
    cli.add_argument("plan", type=Path)
    cli.add_argument("--output", type=Path, help="Write a new copy. Default: check only.")
    args = cli.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        n = process(args.document, plan, args.output)
    except (BadZipFile, OSError, KeyError, ValueError, TypeError, AttributeError, expat.ExpatError) as exc:
        cli.error(str(exc))
    print(json.dumps({"simulated": True, "revisions": len(expected(plan)),
                      "mismatched": n if args.output is None else 0,
                      "updated": n if args.output is not None else 0}))
    if n and args.output is None:
        raise SystemExit(1)
