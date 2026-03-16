# GitHub Picks — 数据文件 Schema

本文档定义了 `data/` 目录下各文件的 JSON 结构，供 agent 在处理数据时参考。

---

## `preferences.json`

用户偏好模型。由 `feedback` 子命令自动维护。

```json
{
  "liked_languages": {
    "<language>": "<count: int>"
  },
  "disliked_languages": {
    "<language>": "<count: int>"
  },
  "liked_topics": {
    "<topic>": "<count: int>"
  },
  "disliked_topics": {
    "<topic>": "<count: int>"
  },
  "liked_features": {
    "<feature_bucket>": "<count: int>"
  },
  "disliked_features": {
    "<feature_bucket>": "<count: int>"
  },
  "total_recommendations": "<int — 推荐总次数>",
  "total_feedback": "<int — 用户反馈总次数>"
}
```

### Feature Buckets

`liked_features` / `disliked_features` 中的 key 是基于 star 数量的分桶：

| Bucket | Star 范围 |
|---|---|
| `stars:<100` | 0 – 99 |
| `stars:100-1k` | 100 – 999 |
| `stars:1k-10k` | 1,000 – 9,999 |
| `stars:10k+` | 10,000+ |

### 示例

```json
{
  "liked_languages": {"Python": 5, "Rust": 3, "TypeScript": 2},
  "disliked_languages": {"Java": 2},
  "liked_topics": {"ai": 4, "cli": 3, "machine-learning": 2},
  "disliked_topics": {"blockchain": 1},
  "liked_features": {"stars:1k-10k": 6, "stars:10k+": 2},
  "disliked_features": {"stars:<100": 1},
  "total_recommendations": 12,
  "total_feedback": 8
}
```

---

## `history.json`

推荐历史记录。每次推荐生成一个条目，反馈追加到对应条目中。

```json
[
  {
    "date": "<YYYY-MM-DD>",
    "repos": [
      "<owner/repo>",
      "<owner/repo>",
      "..."
    ],
    "feedback": {
      "liked": ["<owner/repo>", "..."],
      "disliked": ["<owner/repo>", "..."]
    }
  }
]
```

### 字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| `date` | string | 推荐日期，格式 YYYY-MM-DD |
| `repos` | string[] | 本次推荐的仓库列表（full_name 格式） |
| `feedback.liked` | string[] | 用户标记为喜欢的仓库 |
| `feedback.disliked` | string[] | 用户标记为不喜欢的仓库 |

### 示例

```json
[
  {
    "date": "2026-03-16",
    "repos": [
      "astral-sh/uv",
      "pydantic/pydantic-ai",
      "anthropics/claude-code",
      "oven-sh/bun",
      "biomejs/biome"
    ],
    "feedback": {
      "liked": ["astral-sh/uv", "pydantic/pydantic-ai"],
      "disliked": ["oven-sh/bun"]
    }
  },
  {
    "date": "2026-03-17",
    "repos": [
      "vercel/ai",
      "jj-vcs/jj",
      "tauri-apps/tauri",
      "zed-industries/zed",
      "deno/fresh"
    ],
    "feedback": {
      "liked": [],
      "disliked": []
    }
  }
]
```

---

## `recommended_repos.txt`

已推荐仓库的去重列表。纯文本，每行一个 `owner/repo`。

```
anthropics/claude-code
astral-sh/uv
biomejs/biome
deno/fresh
jj-vcs/jj
oven-sh/bun
pydantic/pydantic-ai
tauri-apps/tauri
vercel/ai
zed-industries/zed
```

此文件由 `record` 子命令自动追加维护，`status` 子命令读取用于去重判断。

---

## `--repo-meta` 参数格式 (feedback 命令)

`feedback` 子命令的可选参数，为偏好学习提供项目元数据。JSON 格式：

```json
{
  "<owner/repo>": {
    "language": "<主要语言>",
    "topics": ["<topic1>", "<topic2>"],
    "stars": "<star 数量: int>"
  }
}
```

### 示例

```json
{
  "astral-sh/uv": {
    "language": "Rust",
    "topics": ["python", "package-manager", "cli"],
    "stars": 35200
  },
  "oven-sh/bun": {
    "language": "Zig",
    "topics": ["javascript", "runtime", "bundler"],
    "stars": 78500
  }
}
```

Agent 在调用 feedback 时应尽量附加此参数，以增强偏好学习效果。如不提供，仅记录反馈到历史，不更新偏好权重。
