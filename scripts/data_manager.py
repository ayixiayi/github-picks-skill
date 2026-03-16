#!/usr/bin/env python3
"""GitHub Picks — 数据管理脚本

提供三个子命令:
  status   — 加载并展示当前状态（偏好、历史、统计）
  record   — 记录一次推荐到历史
  feedback — 处理用户反馈，更新偏好模型
"""

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path


# ---------------------------------------------------------------------------
# Security: repo name validation
# ---------------------------------------------------------------------------

_REPO_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+$')


def _validate_repo_name(name: str) -> str:
    name = name.strip()
    if not _REPO_NAME_RE.match(name):
        print(f"错误: 非法仓库名 '{name}'，必须为 owner/repo 格式", file=sys.stderr)
        sys.exit(1)
    return name


# ---------------------------------------------------------------------------
# Data file helpers
# ---------------------------------------------------------------------------

def _ensure_dir(data_dir: str) -> Path:
    p = Path(data_dir).resolve()
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


def _load_json(path: Path, default):
    path = path.resolve()
    if path.is_symlink():
        print(f"错误: 检测到符号链接 '{path}'，拒绝读取", file=sys.stderr)
        sys.exit(1)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def _save_json(path: Path, data):
    path = path.resolve()
    if path.exists() and path.is_symlink():
        print(f"错误: 检测到符号链接 '{path}'，拒绝写入", file=sys.stderr)
        sys.exit(1)
    parent = path.parent
    fd, tmp_path = tempfile.mkstemp(dir=str(parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, str(path))
    except Exception:
        os.unlink(tmp_path)
        raise


def _load_recommended_set(path: Path) -> set:
    path = path.resolve()
    if path.is_symlink():
        print(f"错误: 检测到符号链接 '{path}'，拒绝读取", file=sys.stderr)
        sys.exit(1)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip()}
    return set()


def _save_recommended_set(path: Path, repos: set):
    path = path.resolve()
    if path.exists() and path.is_symlink():
        print(f"错误: 检测到符号链接 '{path}'，拒绝写入", file=sys.stderr)
        sys.exit(1)
    parent = path.parent
    fd, tmp_path = tempfile.mkstemp(dir=str(parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(sorted(repos)) + "\n")
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, str(path))
    except Exception:
        os.unlink(tmp_path)
        raise


# ---------------------------------------------------------------------------
# Default structures
# ---------------------------------------------------------------------------

def _empty_preferences() -> dict:
    return {
        "liked_languages": {},
        "disliked_languages": {},
        "liked_topics": {},
        "disliked_topics": {},
        "liked_features": {},
        "disliked_features": {},
        "total_recommendations": 0,
        "total_feedback": 0,
    }


def _empty_history() -> list:
    """History is a list of records, each shaped like:
    {
      "date": "2026-03-16",
      "repos": ["owner/repo", ...],
      "feedback": {"liked": [...], "disliked": [...]}
    }
    """
    return []


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def _paths(data_dir: str):
    d = _ensure_dir(data_dir)
    return {
        "preferences": d / "preferences.json",
        "history": d / "history.json",
        "recommended": d / "recommended_repos.txt",
    }


# ---------------------------------------------------------------------------
# Sub-command: status
# ---------------------------------------------------------------------------

def cmd_status(args):
    p = _paths(args.data_dir)
    prefs = _load_json(p["preferences"], _empty_preferences())
    history = _load_json(p["history"], _empty_history())
    recommended = _load_recommended_set(p["recommended"])

    total_recs = prefs.get("total_recommendations", len(history))
    total_fb = prefs.get("total_feedback", 0)

    print("=== GitHub Picks 状态 ===\n")

    print("## 用户偏好\n")
    if total_fb == 0:
        print("暂无反馈数据，将按默认热度推荐。\n")
    else:
        print(f"累计推荐 {total_recs} 次，收到 {total_fb} 次反馈。\n")

        liked_langs = prefs.get("liked_languages", {})
        if liked_langs:
            top = sorted(liked_langs.items(), key=lambda x: x[1], reverse=True)[:5]
            print("偏好语言: " + ", ".join(f"{k}({v})" for k, v in top))

        disliked_langs = prefs.get("disliked_languages", {})
        if disliked_langs:
            top = sorted(disliked_langs.items(), key=lambda x: x[1], reverse=True)[:5]
            print("不喜欢的语言: " + ", ".join(f"{k}({v})" for k, v in top))

        liked_topics = prefs.get("liked_topics", {})
        if liked_topics:
            top = sorted(liked_topics.items(), key=lambda x: x[1], reverse=True)[:8]
            print("偏好领域: " + ", ".join(f"{k}({v})" for k, v in top))

        disliked_topics = prefs.get("disliked_topics", {})
        if disliked_topics:
            top = sorted(disliked_topics.items(), key=lambda x: x[1], reverse=True)[:8]
            print("不喜欢的领域: " + ", ".join(f"{k}({v})" for k, v in top))

        liked_feats = prefs.get("liked_features", {})
        if liked_feats:
            top = sorted(liked_feats.items(), key=lambda x: x[1], reverse=True)[:5]
            print("偏好特征: " + ", ".join(f"{k}({v})" for k, v in top))

        disliked_feats = prefs.get("disliked_features", {})
        if disliked_feats:
            top = sorted(disliked_feats.items(), key=lambda x: x[1], reverse=True)[:5]
            print("不喜欢的特征: " + ", ".join(f"{k}({v})" for k, v in top))

        print()

    print(f"## 去重列表\n")
    print(f"已推荐过 {len(recommended)} 个不同项目。\n")

    print(f"## 最近推荐历史\n")
    if not history:
        print("暂无推荐历史。\n")
    else:
        recent = history[-5:]
        for entry in reversed(recent):
            date = entry.get("date", "?")
            repos = entry.get("repos", [])
            fb = entry.get("feedback", {})
            liked = fb.get("liked", [])
            disliked = fb.get("disliked", [])
            fb_status = ""
            if liked or disliked:
                fb_status = f" [反馈: 👍{len(liked)} 👎{len(disliked)}]"
            else:
                fb_status = " [未反馈]"
            print(f"- {date}: {', '.join(repos)}{fb_status}")
        print()

    if recommended:
        print("## 已推荐项目完整列表（用于去重）\n")
        for repo in sorted(recommended):
            print(f"  {repo}")
        print()


# ---------------------------------------------------------------------------
# Sub-command: record
# ---------------------------------------------------------------------------

def cmd_record(args):
    p = _paths(args.data_dir)
    history = _load_json(p["history"], _empty_history())
    prefs = _load_json(p["preferences"], _empty_preferences())
    recommended = _load_recommended_set(p["recommended"])

    repos = [_validate_repo_name(r) for r in args.repos.split(",") if r.strip()]
    if not repos:
        print("错误: --repos 不能为空", file=sys.stderr)
        sys.exit(1)

    date = args.date or datetime.now().strftime("%Y-%m-%d")

    existing = None
    for entry in history:
        if entry.get("date") == date:
            existing = entry
            break

    if existing:
        existing_set = set(existing.get("repos", []))
        for r in repos:
            existing_set.add(r)
        existing["repos"] = list(existing_set)
    else:
        history.append({
            "date": date,
            "repos": repos,
            "feedback": {"liked": [], "disliked": []},
        })

    for r in repos:
        recommended.add(r)

    prefs["total_recommendations"] = len(history)

    _save_json(p["history"], history)
    _save_json(p["preferences"], prefs)
    _save_recommended_set(p["recommended"], recommended)

    print(f"已记录 {date} 的推荐: {', '.join(repos)}")
    print(f"去重列表现有 {len(recommended)} 个项目。")


# ---------------------------------------------------------------------------
# Sub-command: feedback
# ---------------------------------------------------------------------------

def _star_bucket(stars: int) -> str:
    """Categorise star count into a feature bucket."""
    if stars < 100:
        return "stars:<100"
    elif stars < 1000:
        return "stars:100-1k"
    elif stars < 10000:
        return "stars:1k-10k"
    else:
        return "stars:10k+"


def cmd_feedback(args):
    p = _paths(args.data_dir)
    history = _load_json(p["history"], _empty_history())
    prefs_raw = _load_json(p["preferences"], _empty_preferences())
    # Ensure all expected keys exist (handles files written before feedback keys were added)
    prefs = _empty_preferences()
    prefs.update(prefs_raw)

    date = args.date
    if not date:
        if history:
            date = history[-1]["date"]
        else:
            print("错误: 没有推荐历史，无法记录反馈", file=sys.stderr)
            sys.exit(1)

    liked = [_validate_repo_name(r) for r in (args.liked or "").split(",") if r.strip()]
    disliked = [_validate_repo_name(r) for r in (args.disliked or "").split(",") if r.strip()]

    if not liked and not disliked:
        print("错误: --liked 和 --disliked 至少需要提供一个", file=sys.stderr)
        sys.exit(1)

    entry = None
    for e in history:
        if e.get("date") == date:
            entry = e
            break

    if entry is None:
        print(f"警告: 未找到 {date} 的推荐记录，将创建一个仅含反馈的条目")
        entry = {"date": date, "repos": liked + disliked, "feedback": {"liked": [], "disliked": []}}
        history.append(entry)

    existing_liked = set(entry.get("feedback", {}).get("liked", []))
    existing_disliked = set(entry.get("feedback", {}).get("disliked", []))
    existing_liked.update(liked)
    existing_disliked.update(disliked)
    for r in liked:
        existing_disliked.discard(r)
    for r in disliked:
        existing_liked.discard(r)
    entry["feedback"] = {
        "liked": sorted(existing_liked),
        "disliked": sorted(existing_disliked),
    }

    repo_meta = {}
    if args.repo_meta:
        if len(args.repo_meta) > 100_000:
            print("错误: --repo-meta 超过 100KB 限制", file=sys.stderr)
            sys.exit(1)
        try:
            repo_meta = json.loads(args.repo_meta)
        except json.JSONDecodeError:
            print("警告: --repo-meta JSON 解析失败，跳过偏好学习", file=sys.stderr)

    def _increment(d: dict, key: str, amount: int = 1):
        if key:
            d[key] = d.get(key, 0) + amount

    for repo in liked:
        meta = repo_meta.get(repo, {})
        lang = meta.get("language", "")
        _increment(prefs["liked_languages"], lang)
        for topic in meta.get("topics", []):
            _increment(prefs["liked_topics"], topic)
        stars = meta.get("stars", 0)
        if stars:
            _increment(prefs["liked_features"], _star_bucket(stars))

    for repo in disliked:
        meta = repo_meta.get(repo, {})
        lang = meta.get("language", "")
        _increment(prefs["disliked_languages"], lang)
        for topic in meta.get("topics", []):
            _increment(prefs["disliked_topics"], topic)
        stars = meta.get("stars", 0)
        if stars:
            _increment(prefs["disliked_features"], _star_bucket(stars))

    prefs["total_feedback"] = prefs.get("total_feedback", 0) + 1

    _save_json(p["history"], history)
    _save_json(p["preferences"], prefs)

    liked_str = ", ".join(liked) if liked else "无"
    disliked_str = ", ".join(disliked) if disliked else "无"
    print(f"已记录 {date} 的反馈: 喜欢 [{liked_str}], 不喜欢 [{disliked_str}]")
    if repo_meta:
        print("偏好模型已更新。")
    else:
        print("提示: 未提供 --repo-meta，仅记录了反馈，偏好模型未深度更新。")
        print("下次可附加 --repo-meta '{\"owner/repo\": {\"language\": \"Python\", \"topics\": [\"ai\"], \"stars\": 1200}}' 以增强偏好学习。")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="GitHub Picks 数据管理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", help="子命令")

    sp_status = sub.add_parser("status", help="显示当前状态（偏好、历史、去重列表）")
    sp_status.add_argument("--data-dir", required=True, help="数据目录路径")

    sp_record = sub.add_parser("record", help="记录一次推荐")
    sp_record.add_argument("--data-dir", required=True, help="数据目录路径")
    sp_record.add_argument("--date", default=None, help="推荐日期 (YYYY-MM-DD)，默认今天")
    sp_record.add_argument("--repos", required=True, help="推荐的仓库，逗号分隔 (owner/repo,...)")

    sp_feedback = sub.add_parser("feedback", help="处理用户反馈")
    sp_feedback.add_argument("--data-dir", required=True, help="数据目录路径")
    sp_feedback.add_argument("--date", default=None, help="反馈对应的推荐日期，默认最近一次")
    sp_feedback.add_argument("--liked", default="", help="喜欢的仓库，逗号分隔")
    sp_feedback.add_argument("--disliked", default="", help="不喜欢的仓库，逗号分隔")
    sp_feedback.add_argument("--repo-meta", default=None,
                             help='可选 JSON: {"owner/repo": {"language": "...", "topics": [...], "stars": N}}')

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "status":
        cmd_status(args)
    elif args.command == "record":
        cmd_record(args)
    elif args.command == "feedback":
        cmd_feedback(args)


if __name__ == "__main__":
    main()
