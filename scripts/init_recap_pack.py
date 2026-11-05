#!/usr/bin/env python3
"""Create a non-destructive Mingyuan meeting recap publishing package."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from typing import Any


class PackError(RuntimeError):
    pass


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\x00-\x1f]", "-", value).strip().strip(".")
    cleaned = re.sub(r"\s+", "", cleaned)
    if not cleaned:
        raise PackError("主题不能只包含空白或文件名非法字符")
    return cleaned


def write_missing(path: Path, content: str, *, merge: bool) -> bool:
    if path.exists():
        if merge:
            return False
        raise PackError(f"文件已存在，拒绝覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def json_text(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def templates(issue: str, date: str, theme: str, club_name: str = "Super AI Lab") -> dict[str, str]:
    metadata = {"issue": issue, "date": date, "theme": theme, "club_name": club_name}
    return {
        "00-输入清单/source-manifest.json": json_text(
            {
                **metadata,
                "sources": [],
                "missing_sources": [],
                "notes": "Availability values: available, unread, missing, partial, inaccessible. Record evidence scope, optional sha256, and notes.",
            }
        ),
        "00-输入清单/user-corrections.md": "# 当期用户纠正\n\n- 暂无；收到纠正后逐条记录，注明影响范围。\n",
        "01-原始资料/transcript-links.md": "# 逐字稿入口\n\n- 待填写 URL、page ID、分段范围与读取状态。\n",
        "02-事实与选题/meeting-facts.md": (
            f"# {club_name}第{issue}期事实底稿\n\n"
            f"- 日期：{date}\n- 主题：{theme}\n- 状态：事实整理中\n\n"
            "## 已确认事实\n\n## 计划与实际差异\n\n## 来源冲突\n\n## 不进入公开稿的背景\n"
        ),
        "02-事实与选题/person-map.tsv": (
            "canonical_name\taliases\tspeaker_id\troles\tevidence\tconfidence\tpublic_name\tprivacy_status\tnotes\n"
        ),
        "02-事实与选题/actual-run-of-show.tsv": (
            "actual_order\tplanned_order\tsegment\tperson_or_role\ttitle_or_prompt\tactual_evidence\tconfidence\tnotes\n"
        ),
        "02-事实与选题/source-ledger.tsv": (
            "claim_id\tarticle_claim\tsource_id\tlocation_or_time\tevidence_or_quote\tconfidence\tpublic_safe\tnotes\n"
        ),
        "02-事实与选题/unresolved.md": "# 未决问题\n\n- 暂无。写明问题、已有证据、影响和默认安全处理。\n",
        "02-事实与选题/structure-plan.md": (
            "# 写作结构\n\n"
            "- writing_mode: routine_timeline\n"
            "- 触发依据：常规例会默认；只有 Felix 当前明确要求深度特稿、人物故事或单一观点时才改为 feature_story\n"
            "- 标题方向：期次 / 主题 / 真实内容\n\n"
            "## 实际时间线\n\n"
            "1. 开场与角色宣言\n2. 来宾或新会员欢迎\n3. 备稿演讲\n4. 即兴演讲\n"
            "5. 点评与功能角色报告\n6. 真情分享、总点评、颁奖与闭会\n\n"
            "## 重点呈现\n\n- 发生了什么：\n- 分享了什么：\n- 观察到什么：\n\n"
            "## 详略安排\n\n- 重点展开：\n- 简洁交代：\n\n"
            "## 隐私与不写事项\n\n- \n"
        ),
        "03-图片处理/photo-person-map.md": "# 照片人物与环节映射\n\n> 不做人脸硬猜；每项填写证据、置信度和公开标签。\n",
        "03-图片处理/photo-selection.tsv": (
            "order\tphoto_id\tplacement_job\tpeople_public_label\tevidence\tprivacy_edits\tcaption\tstatus\n"
        ),
        "03-图片处理/image-treatment-plan.tsv": (
            "photo_id\tsource_path\tplacement_job\tprivacy_risk\tedit_action\toutput_path\tcover_use\tstatus\tnotes\n"
        ),
        "03-图片处理/privacy-checklist.md": (
            "# 图片隐私检查\n\n- [ ] 人物公开权限\n- [ ] 二维码/会议号/名单\n"
            "- [ ] 浏览器栏/通知/内部信息\n- [ ] 残缺人脸与不佳表情\n- [ ] 封面 2.35:1 与 1:1 裁切\n"
        ),
        "04-文章/draft-v1.md": (
            f"---\nartifact_role: 正文草稿\nissue: 第{issue}期\ndate: {date}\ntheme: {theme}\nstatus: 正文待审\n---\n\n# 待定标题\n"
        ),
        "04-文章/critic-report.md": (
            "# 三轮自审\n\n## 1. 事实与归因\n\n## 2. 时间线、分享与观察\n\n## 3. 公开与隐私\n\n## 必须修改\n"
        ),
        "04-文章/final.md": (
            f"---\nartifact_role: 发布包\nissue: 第{issue}期\ndate: {date}\ntheme: {theme}\nstatus: 待发布校验\n---\n\n# 待定标题\n"
        ),
        "04-文章/layout-input.md": (
            "# 排版输入\n\n> 仅在 final.md 经 Felix 确认并冻结后填写；只允许加入已验证图片路径与 caption，不得改写可见正文。\n"
        ),
        "05-排版输出/layout-brief.md": (
            "# 排版方案\n\n"
            "- 状态：待授权 / 待确认\n"
            "- 视觉概念：\n- 适配理由：\n- 色彩角色与权重：\n- 字体与留白：\n"
            "- 图片处理方式：\n- 强组件上限：\n- 开场策略：\n- 高密度/人物段落策略：\n- 结尾策略：\n"
            "- 明确避免：组件堆叠、高频下划线、纪实照片卡片化、品牌色等权争抢\n- Felix 反馈：\n"
        ),
        "05-排版输出/layout-qa.md": (
            "# 排版 QA\n\n"
            "- [ ] 可见文字（含原标点）与冻结稿逐字一致\n"
            "- [ ] 公众号 HTML 校验 0 ERROR；仅原文已有且逐字比对通过的标点 WARNING 可保留并在交付时说明，新增标点差异须修复，其他 WARNING 按 gzh-design 原规则处理\n"
            "- [ ] 开场、最高密度段、人物/照片段、结尾已逐段视觉检查\n"
            "- [ ] 桌面与 390px 手机宽度通过\n- [ ] 全部正文图片实际加载\n"
            "- [ ] HTML 合规与审美质量已分别记录\n- [ ] 如进入草稿箱，压缩 HTML 目标不超过 18500 字符\n\n"
            "## 尚存风险\n"
        ),
        "workflow-state.json": json_text(
            {
                **metadata,
                "stages": {
                    "sources": "pending",
                    "facts": "pending",
                    "photos": "pending",
                    "image_processing": "pending",
                    "structure": "routine_timeline_pending",
                    "draft": "pending",
                    "review": "pending",
                    "copy_freeze": "pending",
                    "layout_direction": "not_authorized",
                    "layout": "not_authorized",
                    "wechat_draft": "not_authorized",
                    "publication": "not_authorized",
                },
                "source_hashes": {},
            }
        ),
        "QA.md": (
            "# QA\n\n"
            "- [ ] 来源与缺失项已登记\n- [ ] 人名、角色、引语和流程可追溯\n"
            "- [ ] 每张选图有时间线位置/证据任务、证据与隐私结论\n- [ ] 图片编辑只发生在 upload-ready 副本且可复现\n"
            "- [ ] 写作模式已记录；常规例会按实际时间线呈现发生、分享与观察\n"
            "- [ ] 重点演讲写清题目、内容与具体记忆点，没有强行主角、故事闭环或宏大升华\n"
            "- [ ] 标题、摘要、正文、图片和封面共同准确呈现本期例会\n"
            "- [ ] Felix 已确认正文且排版输入可见文字被冻结\n- [ ] 排版方向确认与全篇视觉 QA 分开完成\n"
            "- [ ] 公众号 HTML 合规、移动端观感和图片加载分别通过\n"
            "- [ ] 草稿箱交付与正式发布状态没有混淆\n"
        ),
        "HANDOFF.md": "# HANDOFF\n\n- 当前状态：事实整理中\n- 已完成：\n- 仍不确定：\n- 等待 Felix 审批：\n- 下一步：\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a Mingyuan Toastmasters WeChat recap package.")
    parser.add_argument("--issue", required=True, help="期数，如 237")
    parser.add_argument("--date", required=True, help="例会日期，YYYY-MM-DD")
    parser.add_argument("--theme", required=True, help="例会主题")
    parser.add_argument("--out-root", type=Path, required=True, help="发布包父目录")
    parser.add_argument("--name", help="自定义包目录名；默认由期数和主题生成")
    parser.add_argument("--club-name", default="Super AI Lab", help="本次材料使用的俱乐部名；历史期次可显式填写当时名称")
    parser.add_argument("--merge", action="store_true", help="仅补齐缺失目录/文件，不覆盖已有内容")
    args = parser.parse_args()

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        raise PackError("日期必须使用 YYYY-MM-DD 格式")
    try:
        datetime.strptime(args.date, "%Y-%m-%d")
    except ValueError as exc:
        raise PackError("日期不是有效的公历日期") from exc
    issue = args.issue.strip().removeprefix("第").removesuffix("期")
    if not issue or not re.fullmatch(r"[0-9A-Za-z_-]+", issue):
        raise PackError("期数只能包含数字、字母、下划线或连字符")
    theme = args.theme.strip()
    if not theme:
        raise PackError("主题不能为空")
    package_name = args.name or f"{safe_name(args.club_name)}{issue}期{safe_name(theme)}-公众号发布"
    package_dir = (args.out_root.expanduser().resolve() / safe_name(package_name)).resolve()

    if package_dir.exists() and any(package_dir.iterdir()) and not args.merge:
        raise PackError(f"发布包已存在且非空：{package_dir}；只补缺失文件可使用 --merge")
    package_dir.mkdir(parents=True, exist_ok=True)
    for directory in (
        "01-原始资料/transcript-exports",
        "01-原始资料/agenda-and-ppt",
        "03-图片处理/upload-ready",
        "05-排版输出",
        "06-公众号草稿",
    ):
        (package_dir / directory).mkdir(parents=True, exist_ok=True)

    created = 0
    skipped = 0
    for relative, content in templates(issue, args.date, theme, args.club_name).items():
        if write_missing(package_dir / relative, content, merge=args.merge):
            created += 1
        else:
            skipped += 1

    print(f"Package: {package_dir}")
    print(f"Created files: {created}")
    print(f"Existing files preserved: {skipped}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except PackError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
