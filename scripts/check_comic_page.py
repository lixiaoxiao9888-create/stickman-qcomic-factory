#!/usr/bin/env python3
"""Deterministic 3-gate QC checker for stickman-qcomic-factory outputs."""

import argparse
import re
import sys
from pathlib import Path

STYLE_FORBIDDEN_LEAK = {
    "modern-romance": ["步摇", "仙袍", "炼丹", "渡劫", "玉冠", "罗裙", "玄袍"],
    "ancient-romance": ["校服", "民政局", "霓虹", "摩托车", "手机屏幕", "渡劫", "灵石"],
    "xianxia": ["校服", "民政局", "手机屏幕", "霓虹灯", "写字楼"],
    "general": [],
}


def split_pages(output_text: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"(?m)^###\s+(?:第\s*\d+\s*页|P\d{3})", output_text))
    if len(matches) <= 1:
        return [("第1页", output_text)]
    blocks: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(output_text)
        blocks.append((f"第{i+1}页", output_text[start:end]))
    return blocks


def check_signature(output_text: str, signatures: list[str]) -> tuple[bool, str]:
    if not signatures or [s.lower() for s in signatures] == ["none"]:
        return True, "PASS（无署名预览模式，跳过署名校验）"
    all_pages = []
    for sig in signatures:
        all_pages.extend(re.findall(rf"《{re.escape(sig)}》?\s*(\d{{1,3}})》?", output_text))
    if not all_pages:
        return False, f"FAIL（未找到右下角署名格式 《{'/'.join(signatures)}》1-100）"
    invalid = [m for m in all_pages if not (1 <= int(m) <= 100)]
    if invalid:
        return False, f"FAIL（署名页码越界：{invalid}）"
    return True, f"PASS（检测到署名页码：{sorted(set(int(m) for m in all_pages))}）"


def check_style_isolation(output_text: str, style: str) -> tuple[bool, str]:
    leaked = [w for w in STYLE_FORBIDDEN_LEAK.get(style, []) if w in output_text]
    if leaked:
        return False, f"WARN（选定风格 {style} 中出现疑似跨风格词：{', '.join(leaked)}）"
    return True, f"PASS（风格隔离检查通过：{style}）"


def check_asset_mounts(output_text: str) -> tuple[bool, str]:
    blocks = split_pages(output_text)
    issues = []
    for label, block in blocks:
        has_header = (
            "【绑定参考图自动挂载表" in block
            or "【绑定参考图挂载表" in block
            or "挂载参考图顺序" in block
        )
        chars = re.findall(r"(?:CHAR|PET)-[A-Za-z0-9]+-[^\s`）)]+", block)
        scenes = re.findall(r"SCENE-[A-Za-z0-9]+-[^\s`）)]+", block)
        if not has_header:
            issues.append(f"{label}缺少参考图挂载表")
        elif not scenes and not chars:
            issues.append(f"{label}未挂载任何人物或场景参考图")
        elif len(chars) + len(scenes) > 4:
            issues.append(f"{label}参考图超过4张（共{len(chars)+len(scenes)}张）")
    if issues:
        return False, "FAIL（" + "；".join(issues) + "）"
    return True, f"PASS（全部 {len(blocks)} 页参考图挂载合规）"


def main() -> int:
    parser = argparse.ArgumentParser(description="QC checker for stickman-qcomic-factory.")
    parser.add_argument("--output", required=True)
    parser.add_argument("--style", required=True, choices=["modern-romance", "ancient-romance", "xianxia", "general"])
    parser.add_argument("--signature", required=True, help="署名，或传 none 表示无署名预览")
    args = parser.parse_args()

    output_text = Path(args.output).read_text(encoding="utf-8")
    checks = [
        ("右下角署名", check_signature(output_text, [s.strip() for s in args.signature.split(",") if s.strip()])),
        ("风格隔离锁", check_style_isolation(output_text, args.style)),
        ("参考图挂载与上限", check_asset_mounts(output_text)),
    ]
    all_ok = True
    for name, (ok, msg) in checks:
        print(f"[{'OK' if ok else 'ERR'}] {name}: {msg}")
        if not ok:
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
