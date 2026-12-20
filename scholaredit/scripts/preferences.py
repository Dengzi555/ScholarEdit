"""Local per-user preferences. Standard library only, Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

PROFILE = Path.home() / ".scholaredit" / "preferences.json"
LEGACY_PROFILE = Path.home() / ".word-revision-skill" / "preferences.json"
if not PROFILE.exists() and LEGACY_PROFILE.is_file():
    PROFILE = LEGACY_PROFILE
OPTIONS = {
    "reply": {"auto": "完成后自动在原批注下回复", "ask": "每份文档先问是否回复", "off": "只修改，不回复"},
    "workflow": {"direct": "直接修订可处理项", "plan": "先看逐条方案，确认后修改"},
    "scope": {"word": "仅 Word 修订", "academic": "全部学术辅助", "custom": "自选学术功能"},
    "time": {"actual": "用实际时间", "demo": "演示模式，每次询问起止时间"},
}
MODULES = {"polish": "学术润色", "natural": "减少模板化与 AI 腔", "references": "核查参考文献"}
YESNO = {"y": "是", "n": "否"}


def clean(value):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError("姓名或昵称需要非空单行文本")
    return value.strip()


def validate(data):
    keys = {"reviewer", "identify", "aliases", "modules", *OPTIONS}
    if not isinstance(data, dict) or set(data) != keys:
        raise ValueError("配置字段应为 " + ", ".join(sorted(keys)))
    d = dict(data)
    d["reviewer"] = clean(d["reviewer"])
    if not isinstance(d["identify"], bool) or not isinstance(d["aliases"], list):
        raise ValueError("identify 必须是布尔值，aliases 必须是列表")
    d["aliases"] = list(dict.fromkeys(clean(a) for a in d["aliases"]))
    if d["aliases"] and not d["identify"]:
        raise ValueError("关闭识别时请清空昵称")
    if any(a.casefold() == d["reviewer"].casefold() for a in d["aliases"]):
        raise ValueError("审阅者和导师重名，请不填昵称，在文档中逐条确认")
    for k, allowed in OPTIONS.items():
        if not isinstance(d[k], str) or d[k] not in allowed:
            raise ValueError(k + " 应选 " + "/".join(allowed))
    if not isinstance(d["modules"], list) or any(not isinstance(m, str) or m not in MODULES for m in d["modules"]):
        raise ValueError("modules 必须是有效的功能列表")
    d["modules"] = list(dict.fromkeys(d["modules"]))
    if d["scope"] == "custom" and not d["modules"]:
        raise ValueError("自选范围需选至少一项")
    if d["scope"] != "custom":
        d["modules"] = list(MODULES) if d["scope"] == "academic" else []
    return d


def load():
    if not PROFILE.exists():
        return None
    return validate(json.loads(PROFILE.read_text(encoding="utf-8-sig")))


def save(data):
    d = validate(data)
    PROFILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=PROFILE.parent, encoding="utf-8", delete=False) as out:
        json.dump(d, out, ensure_ascii=False, indent=2)
        out.write("\n")
    os.replace(out.name, PROFILE)
    return d


def choose(label, choices):
    print("\n" + label)
    for i, text in enumerate(choices.values(), 1):
        print(f"  {i}. {text}")
    while True:
        n = input("请输入选项编号 > ").strip()
        if n in map(str, range(1, len(choices)+1)):
            return list(choices)[int(n)-1]
        print("请选择列表中的编号。")


def wizard():
    print("ScholarEdit · 个人设置（仅保存在本机）")
    while True:
        name = input("Word 中显示的审阅者姓名 > ").strip()
        try:
            name = clean(name)
            break
        except ValueError as e:
            print(e)
    identify = choose("是否按导师姓名或昵称筛选批注？", YESNO) == "y"
    aliases = []
    if identify:
        while True:
            raw = input("导师署名用逗号分隔，也可留空，首次读文档时选择 > ")
            aliases = [a.strip() for a in raw.replace("，", ",").split(",") if a.strip()]
            if all(a.casefold() != name.casefold() for a in aliases):
                break
            print("与自己重名时请留空，改为逐条确认。")
    reply = choose("如何回复导师批注？", OPTIONS["reply"])
    workflow = choose("批注如何处理？", OPTIONS["workflow"])
    scope = choose("启用哪些功能？全部学术辅助包含润色、减少 AI 腔和参考文献核查。", OPTIONS["scope"])
    modules = []
    if scope == "custom":
        while not modules:
            modules = [k for k, v in MODULES.items() if choose("启用" + v + "？", YESNO) == "y"]
            if not modules:
                print("至少选择一项。")
    time = choose("如何记录修订时间？", OPTIONS["time"])
    return validate(dict(reviewer=name, identify=identify, aliases=aliases, reply=reply,
                         workflow=workflow, scope=scope, modules=modules, time=time))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("show", "setup", "save"))
    action = parser.parse_args().action
    if action == "show":
        d = load()
    elif action == "setup":
        d = save(wizard())
    else:
        d = save(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    print(json.dumps(d if d else {"needs_setup": True}, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as e:
        sys.exit("配置未完成。 " + str(e))
