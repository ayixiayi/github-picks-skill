import sys
import json
import html
import re
from datetime import datetime
from urllib.parse import urlparse

def format_stars(count):
    try:
        c = int(count)
        if c >= 1000:
            return f"{c/1000:.1f}k"
        return str(c)
    except (ValueError, TypeError):
        return "0"

def get_lang_color(lang):
    if not lang:
        return "#8b949e"
    colors = {
        "Python": "#3572A5",
        "JavaScript": "#f1e05a",
        "TypeScript": "#3178c6",
        "Go": "#00ADD8",
        "Rust": "#dea584",
        "C++": "#f34b7d",
        "C": "#555555",
        "Java": "#b07219",
        "Ruby": "#701516",
        "PHP": "#4F5D95",
        "C#": "#178600",
        "Shell": "#89e051",
        "HTML": "#e34c26",
        "CSS": "#563d7c",
        "Vue": "#41b883",
        "React": "#61dafb",
        "Swift": "#F05138",
        "Kotlin": "#A97BFF",
        "Dart": "#00B4AB",
        "Lua": "#000080",
        "Jupyter Notebook": "#DA5B0B"
    }
    return colors.get(lang, "#8b949e")

def safe_escape(val):
    if val is None:
        return "N/A"
    return html.escape(str(val))


def safe_url(val):
    """Only allow https://github.com URLs. Block javascript:, data:, etc."""
    if val is None:
        return "#"
    url_str = str(val).strip()
    try:
        parsed = urlparse(url_str)
        if parsed.scheme not in ("http", "https"):
            return "#"
        if parsed.hostname and not parsed.hostname.endswith("github.com"):
            return "#"
        return html.escape(url_str, quote=True)
    except Exception:
        return "#"


_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')

def safe_lang_color(lang):
    """Return a validated hex color for the language dot."""
    color = get_lang_color(lang)
    if _COLOR_RE.match(color):
        return color
    return "#8b949e"


# Max field lengths to prevent DoS via huge inputs
_MAX_DESC = 500
_MAX_DETAIL = 5000
_MAX_TOPIC = 100
_MAX_NAME = 200

def main():
    input_data = sys.stdin.read()
    if not input_data.strip():
        print("Error: No input data provided.", file=sys.stderr)
        sys.exit(1)
        
    try:
        data = json.loads(input_data)
    except json.JSONDecodeError:
        print("Error: Invalid JSON input.", file=sys.stderr)
        sys.exit(1)

    date_str = safe_escape(data.get("date", datetime.now().strftime("%Y-%m-%d")))
    theme_str = safe_escape(data.get("theme", "GitHub 每日精选"))
    repos = data.get("repos", [])

    css = """
    :root {
        --bg-color: #0d1117;
        --card-bg: #161b22;
        --text-main: #e6edf3;
        --text-muted: #8b949e;
        --border-color: #30363d;
        --accent: #58a6ff;
        --hover-bg: #1f242c;
    }
    * { box-sizing: border-box; }
    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        background-color: var(--bg-color);
        color: var(--text-main);
        line-height: 1.5;
        margin: 0;
        padding: 20px 16px;
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .container {
        max-width: 900px;
        margin: 0 auto;
    }
    .header {
        text-align: center;
        margin-bottom: 40px;
        padding-bottom: 20px;
        border-bottom: 1px solid var(--border-color);
    }
    .header h1 { margin: 0 0 10px 0; font-size: 28px; }
    .header p { margin: 0; color: var(--text-muted); font-size: 16px; }
    
    .section-title {
        font-size: 20px;
        margin: 30px 0 15px 0;
        color: var(--text-main);
    }

    /* Table Styles */
    .table-wrapper {
        overflow-x: auto;
        margin-bottom: 40px;
        border: 1px solid var(--border-color);
        border-radius: 8px;
        background-color: var(--card-bg);
    }
    table {
        width: 100%;
        border-collapse: collapse;
        text-align: left;
        white-space: nowrap;
    }
    th, td {
        padding: 12px 16px;
        border-bottom: 1px solid var(--border-color);
    }
    th {
        background-color: rgba(255, 255, 255, 0.02);
        color: var(--text-muted);
        font-weight: 600;
        font-size: 14px;
    }
    tr:last-child td { border-bottom: none; }
    tr:hover td { background-color: var(--hover-bg); }
    .td-desc {
        white-space: normal;
        min-width: 200px;
        color: var(--text-muted);
        font-size: 14px;
    }
    .td-rank {
        color: var(--accent);
        font-weight: bold;
    }

    /* Card Styles */
    .card {
        background-color: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    }
    .card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.4);
        border-color: #8b949e;
    }
    .card-header {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        margin-bottom: 16px;
        flex-wrap: wrap;
        gap: 12px;
    }
    .card-title-group {
        display: flex;
        align-items: center;
        gap: 12px;
        flex-wrap: wrap;
    }
    .rank {
        font-size: 24px;
        font-weight: bold;
        color: var(--accent);
        min-width: 36px;
    }
    .repo-name {
        font-size: 20px;
        font-weight: 600;
        word-break: break-all;
    }
    .badges {
        display: flex;
        gap: 8px;
        align-items: center;
        flex-wrap: wrap;
    }
    .badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 2em;
        font-size: 12px;
        font-weight: 500;
        background-color: rgba(139, 148, 158, 0.15);
        color: var(--text-muted);
        border: 1px solid rgba(139, 148, 158, 0.2);
    }
    .lang-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        display: inline-block;
    }
    .desc {
        font-size: 15px;
        margin: 0 0 16px 0;
        color: var(--text-main);
    }
    .topics {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 16px;
    }
    .topic {
        font-size: 12px;
        color: var(--accent);
        background-color: rgba(88, 166, 255, 0.1);
        padding: 4px 10px;
        border-radius: 2em;
    }
    .detail {
        font-size: 14px;
        color: var(--text-muted);
        line-height: 1.6;
        padding-top: 16px;
        border-top: 1px solid var(--border-color);
        margin-bottom: 16px;
    }
    .detail p { margin: 0 0 10px 0; }
    .detail p:last-child { margin: 0; }
    .meta {
        display: flex;
        gap: 16px;
        font-size: 12px;
        color: var(--text-muted);
        flex-wrap: wrap;
    }
    .meta-item {
        display: flex;
        align-items: center;
        gap: 4px;
    }
    
    .footer {
        text-align: center;
        margin-top: 50px;
        padding-top: 20px;
        border-top: 1px solid var(--border-color);
        color: var(--text-muted);
        font-size: 12px;
    }

    @media (max-width: 600px) {
        .card-header { flex-direction: column; }
        .badges { margin-top: 8px; }
        .rank { font-size: 20px; }
        .repo-name { font-size: 18px; }
    }
    """

    html_parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>GitHub 精选 - {date_str}</title>",
        f"<style>{css}</style>",
        "</head>",
        "<body>",
        '<div class="container">',
        '<div class="header">',
        "<h1>GitHub 每日精选</h1>",
        f"<p>{date_str} · {theme_str}</p>",
        "</div>"
    ]

    if repos:
        html_parts.append('<h2 class="section-title">概览</h2>')
        html_parts.append('<div class="table-wrapper"><table>')
        html_parts.append('<thead><tr><th>排名</th><th>项目</th><th>星标</th><th>语言</th><th>简介</th></tr></thead><tbody>')
        
        for repo in repos:
            rank = safe_escape(repo.get("rank", "-"))
            name = safe_escape(repo.get("full_name", "Unknown")[:_MAX_NAME])
            url = safe_url(repo.get("html_url"))
            stars = format_stars(repo.get("stargazers_count", 0))
            lang = safe_escape(repo.get("language", "N/A"))
            desc = safe_escape(repo.get("description", "")[:_MAX_DESC])
            
            html_parts.append('<tr>')
            html_parts.append(f'<td class="td-rank">#{rank}</td>')
            html_parts.append(f'<td><a href="{url}" target="_blank" rel="noopener noreferrer">{name}</a></td>')
            html_parts.append(f'<td>⭐ {stars}</td>')
            html_parts.append(f'<td>{lang}</td>')
            html_parts.append(f'<td class="td-desc" title="{desc}">{desc[:50] + "..." if len(desc) > 50 else desc}</td>')
            html_parts.append('</tr>')
            
        html_parts.append('</tbody></table></div>')

        html_parts.append('<h2 class="section-title">详细介绍</h2>')
        for repo in repos:
            rank = safe_escape(repo.get("rank", "-"))
            name = safe_escape(repo.get("full_name", "Unknown")[:_MAX_NAME])
            url = safe_url(repo.get("html_url"))
            desc = safe_escape(repo.get("description", "暂无简介")[:_MAX_DESC])
            stars = format_stars(repo.get("stargazers_count", 0))
            lang = safe_escape(repo.get("language", "N/A"))
            lang_color = safe_lang_color(repo.get("language"))
            license_name = safe_escape(repo.get("license", "N/A"))
            created_at = safe_escape(repo.get("created_at", "N/A"))
            forks = format_stars(repo.get("forks_count", 0))
            detail = repo.get("detail", "")[:_MAX_DETAIL]
            topics = repo.get("topics", [])

            html_parts.append('<div class="card">')
            
            html_parts.append('<div class="card-header">')
            html_parts.append('<div class="card-title-group">')
            html_parts.append(f'<span class="rank">#{rank}</span>')
            html_parts.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="repo-name">{name}</a>')
            html_parts.append('</div>')
            
            html_parts.append('<div class="badges">')
            if lang != "N/A":
                html_parts.append(f'<span class="badge"><span class="lang-dot" style="background-color: {lang_color}"></span>{lang}</span>')
            html_parts.append(f'<span class="badge">⭐ {stars}</span>')
            if license_name and license_name != "N/A":
                html_parts.append(f'<span class="badge">⚖️ {license_name}</span>')
            html_parts.append('</div>')
            html_parts.append('</div>')

            html_parts.append(f'<p class="desc">{desc}</p>')

            if topics:
                html_parts.append('<div class="topics">')
                for t in topics[:20]:
                    html_parts.append(f'<span class="topic">{safe_escape(str(t)[:_MAX_TOPIC])}</span>')
                html_parts.append('</div>')

            if detail:
                html_parts.append('<div class="detail">')
                paragraphs = [p.strip() for p in detail.split('\\n') if p.strip()]
                if not paragraphs or len(paragraphs) == 1 and '\\n' not in detail:
                    paragraphs = [p.strip() for p in detail.split('\n') if p.strip()]
                for p in paragraphs:
                    html_parts.append(f'<p>{safe_escape(p)}</p>')
                html_parts.append('</div>')

            html_parts.append('<div class="meta">')
            if created_at != "N/A":
                html_parts.append(f'<div class="meta-item">📅 创建于 {created_at}</div>')
            html_parts.append(f'<div class="meta-item">🍴 {forks} Forks</div>')
            html_parts.append('</div>')

            html_parts.append('</div>')

    else:
        html_parts.append('<p style="text-align: center; color: var(--text-muted);">暂无数据</p>')

    gen_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    html_parts.append('<div class="footer">')
    html_parts.append(f'<p>Powered by github-picks-skill · 生成时间: {gen_time}</p>')
    html_parts.append('</div>')

    html_parts.append('</div>')
    html_parts.append('</body>')
    html_parts.append('</html>')

    print("\n".join(html_parts))

if __name__ == "__main__":
    main()