"""
Anime & Manga Wiki - Web Viewer
Flask 기반 로컬 웹 서버 (http://localhost:5000)
Markdown → HTML 렌더링 + 작품별 탐색 UI
"""

from flask import Flask, render_template_string, abort, redirect, url_for, request
from pathlib import Path
import markdown2
import re

app = Flask(__name__)
WIKI_DIR = Path(__file__).parent.parent / "wiki"

WORKS = ["원피스", "나루토", "코드기어스", "귀멸의칼날", "데스노트", "장송의프리렌"]
WORK_META = {
    "원피스":       {"en": "One Piece",   "emoji": "🏴‍☠️", "color": "#e63946"},
    "나루토":       {"en": "Naruto",       "emoji": "🍥", "color": "#f4a261"},
    "코드기어스":   {"en": "Code Geass",   "emoji": "♟️", "color": "#457b9d"},
    "귀멸의칼날":   {"en": "Demon Slayer", "emoji": "⚔️", "color": "#2d6a4f"},
    "데스노트":     {"en": "Death Note",   "emoji": "📓", "color": "#1d1d1d"},
    "장송의프리렌": {"en": "Frieren",      "emoji": "🌿", "color": "#6a4c93"},
}

# ── HTML 템플릿 ───────────────────────────────────────────────────────────────

BASE_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ title }} — Anime Wiki</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', sans-serif; background: #f8f9fa; color: #212529; display: flex; min-height: 100vh; }

    /* 사이드바 */
    #sidebar {
      width: 240px; min-width: 240px; background: #1a1a2e; color: #eee;
      padding: 0; display: flex; flex-direction: column; position: fixed;
      top: 0; left: 0; height: 100vh; overflow-y: auto; z-index: 100;
    }
    #sidebar .logo {
      padding: 20px 16px 16px; font-size: 18px; font-weight: 700;
      color: #fff; border-bottom: 1px solid #333; letter-spacing: 0.5px;
    }
    #sidebar .logo span { color: #a29bfe; }
    #sidebar .works { padding: 12px 0; }
    #sidebar .work-item a {
      display: flex; align-items: center; gap: 10px;
      padding: 10px 16px; color: #ccc; text-decoration: none;
      font-size: 14px; transition: background 0.15s;
      border-left: 3px solid transparent;
    }
    #sidebar .work-item a:hover { background: #2a2a4a; color: #fff; }
    #sidebar .work-item a.active {
      background: #2a2a4a; color: #fff;
      border-left-color: {{ active_color | default('#a29bfe') }};
    }
    #sidebar .work-item .emoji { font-size: 18px; }
    #sidebar .home-link {
      display: block; padding: 10px 16px; color: #aaa;
      text-decoration: none; font-size: 13px;
    }
    #sidebar .home-link:hover { color: #fff; }

    /* 메인 콘텐츠 */
    #main { margin-left: 240px; flex: 1; display: flex; flex-direction: column; }

    /* 헤더 */
    #topbar {
      background: #fff; border-bottom: 1px solid #dee2e6;
      padding: 14px 32px; display: flex; align-items: center; gap: 12px;
      position: sticky; top: 0; z-index: 50;
    }
    #topbar .breadcrumb { font-size: 13px; color: #6c757d; }
    #topbar .breadcrumb a { color: #6c757d; text-decoration: none; }
    #topbar .breadcrumb a:hover { color: #212529; }
    #topbar form { margin-left: auto; display: flex; gap: 8px; }
    #topbar input[type=text] {
      padding: 6px 12px; border: 1px solid #ced4da; border-radius: 20px;
      font-size: 13px; width: 200px; outline: none;
    }
    #topbar input[type=text]:focus { border-color: #a29bfe; }
    #topbar button {
      padding: 6px 14px; background: #a29bfe; color: #fff;
      border: none; border-radius: 20px; font-size: 13px; cursor: pointer;
    }

    /* 콘텐츠 영역 */
    #content { padding: 32px; max-width: 900px; }

    /* 작품 카드 (홈) */
    .work-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 20px; margin-top: 20px; }
    .work-card {
      background: #fff; border-radius: 12px; padding: 20px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.07); text-decoration: none;
      color: inherit; transition: transform 0.15s, box-shadow 0.15s;
      border-top: 4px solid;
    }
    .work-card:hover { transform: translateY(-3px); box-shadow: 0 6px 16px rgba(0,0,0,0.12); }
    .work-card .card-emoji { font-size: 32px; margin-bottom: 10px; }
    .work-card h3 { font-size: 16px; margin-bottom: 4px; }
    .work-card .en { font-size: 12px; color: #6c757d; }
    .work-card .count { margin-top: 10px; font-size: 12px; color: #6c757d; }

    /* 문서 목록 */
    .article-list { margin-top: 16px; }
    .article-item {
      background: #fff; border-radius: 8px; padding: 14px 18px;
      margin-bottom: 10px; display: flex; align-items: center;
      box-shadow: 0 1px 4px rgba(0,0,0,0.06); text-decoration: none; color: inherit;
      transition: background 0.1s;
    }
    .article-item:hover { background: #f1f0ff; }
    .article-item .icon { margin-right: 12px; font-size: 18px; }
    .article-item .meta { font-size: 12px; color: #6c757d; margin-top: 3px; }
    .tag {
      display: inline-block; background: #e9ecef; color: #495057;
      border-radius: 10px; padding: 2px 8px; font-size: 11px; margin-right: 4px;
    }

    /* Markdown 렌더링 */
    .markdown-body h1 { font-size: 26px; margin-bottom: 16px; padding-bottom: 10px; border-bottom: 2px solid #dee2e6; }
    .markdown-body h2 { font-size: 20px; margin: 28px 0 12px; padding-bottom: 6px; border-bottom: 1px solid #dee2e6; }
    .markdown-body h3 { font-size: 16px; margin: 20px 0 8px; color: #343a40; }
    .markdown-body p { margin-bottom: 12px; line-height: 1.75; }
    .markdown-body ul, .markdown-body ol { margin: 8px 0 12px 24px; }
    .markdown-body li { margin-bottom: 4px; line-height: 1.6; }
    .markdown-body table { border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14px; }
    .markdown-body th { background: #f1f3f5; padding: 10px 14px; text-align: left; border: 1px solid #dee2e6; }
    .markdown-body td { padding: 8px 14px; border: 1px solid #dee2e6; }
    .markdown-body tr:nth-child(even) td { background: #f8f9fa; }
    .markdown-body code { background: #f1f3f5; padding: 2px 6px; border-radius: 4px; font-size: 13px; font-family: monospace; }
    .markdown-body pre { background: #1a1a2e; color: #f8f8f2; padding: 16px; border-radius: 8px; overflow-x: auto; margin: 12px 0; }
    .markdown-body pre code { background: none; padding: 0; color: inherit; }
    .markdown-body blockquote { border-left: 4px solid #ffd166; background: #fffbeb; padding: 10px 16px; margin: 12px 0; border-radius: 0 6px 6px 0; }
    .markdown-body a { color: #6c5ce7; }
    .article-meta-bar {
      background: #fff; border-radius: 8px; padding: 12px 18px;
      margin-bottom: 20px; font-size: 13px; color: #6c757d;
      box-shadow: 0 1px 4px rgba(0,0,0,0.06); display: flex; gap: 16px; flex-wrap: wrap;
    }
    .article-meta-bar strong { color: #343a40; }

    /* 검색 결과 */
    .search-result {
      background: #fff; border-radius: 8px; padding: 16px 20px;
      margin-bottom: 12px; box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .search-result h3 a { color: #6c5ce7; text-decoration: none; font-size: 16px; }
    .search-result h3 a:hover { text-decoration: underline; }
    .search-result .excerpt { font-size: 13px; color: #6c757d; margin-top: 6px; line-height: 1.6; }
    .search-query { font-size: 14px; color: #6c757d; margin-bottom: 20px; }
    .search-query strong { color: #212529; }

    h1.page-title { font-size: 24px; margin-bottom: 4px; }
    h2.section-title { font-size: 16px; color: #6c757d; font-weight: normal; margin-bottom: 20px; }
  </style>
</head>
<body>
  <nav id="sidebar">
    <div class="logo">📚 <span>Anime</span> Wiki</div>
    <div class="works">
      <a class="home-link" href="/">🏠 홈</a>
      {% for w in works %}
      <div class="work-item">
        <a href="/work/{{ w }}" class="{{ 'active' if active_work == w else '' }}">
          <span class="emoji">{{ work_meta[w].emoji }}</span>
          <span>{{ w }}</span>
        </a>
      </div>
      {% endfor %}
    </div>
  </nav>

  <div id="main">
    <div id="topbar">
      <div class="breadcrumb">{{ breadcrumb | safe }}</div>
      <form action="/search" method="get">
        <input type="text" name="q" placeholder="검색..." value="{{ search_q | default('') }}">
        <button type="submit">검색</button>
      </form>
    </div>
    <div id="content">
      {{ body | safe }}
    </div>
  </div>
</body>
</html>"""

# ── 유틸 ─────────────────────────────────────────────────────────────────────

def parse_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta = {}
    for line in parts[1].splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            raw = v.strip()
            if raw.startswith("[") and raw.endswith("]"):
                meta[k.strip()] = [x.strip().strip("'\"") for x in raw[1:-1].split(",") if x.strip()]
            else:
                meta[k.strip()] = raw.strip("'\"")
    return meta, parts[2].strip()


def render_page(body, title="Wiki", breadcrumb="", active_work=None, search_q=""):
    active_color = WORK_META.get(active_work, {}).get("color", "#a29bfe") if active_work else "#a29bfe"
    return render_template_string(
        BASE_HTML,
        title=title,
        body=body,
        breadcrumb=breadcrumb,
        active_work=active_work,
        active_color=active_color,
        search_q=search_q,
        works=WORKS,
        work_meta=WORK_META,
    )


def count_articles(work):
    work_dir = WIKI_DIR / work
    if not work_dir.exists():
        return 0
    return sum(1 for f in work_dir.rglob("*.md") if f.name != "index.md")


def category_icon(category):
    icons = {
        "characters": "👤",
        "power-system": "⚡",
        "story": "📖",
        "world": "🌍",
        "rules": "📋",
    }
    return icons.get(category, "📄")


# ── 라우트 ────────────────────────────────────────────────────────────────────

@app.route("/")
def home():
    cards_html = '<h1 class="page-title">📚 Anime & Manga Wiki</h1>'
    cards_html += '<p style="color:#6c757d;margin:8px 0 24px;">6개 작품의 세계관, 캐릭터, 능력 체계를 탐색하세요.</p>'
    cards_html += '<div class="work-grid">'
    for w in WORKS:
        m = WORK_META[w]
        count = count_articles(w)
        cards_html += f"""
        <a class="work-card" href="/work/{w}" style="border-top-color:{m['color']}">
          <div class="card-emoji">{m['emoji']}</div>
          <h3>{w}</h3>
          <div class="en">{m['en']}</div>
          <div class="count">📄 문서 {count}개</div>
        </a>"""
    cards_html += "</div>"
    return render_page(cards_html, title="홈", breadcrumb='<a href="/">홈</a>')


@app.route("/work/<work>")
def work_index(work):
    if work not in WORKS:
        abort(404)
    m = WORK_META[work]
    work_dir = WIKI_DIR / work
    if not work_dir.exists():
        abort(404)

    body = f'<h1 class="page-title">{m["emoji"]} {work}</h1>'
    body += f'<h2 class="section-title">{m["en"]}</h2>'

    articles = []
    for md_file in sorted(work_dir.rglob("*.md")):
        if md_file.name == "index.md":
            continue
        text = md_file.read_text(encoding="utf-8")
        meta, _ = parse_frontmatter(text)
        rel = md_file.relative_to(WIKI_DIR).with_suffix("").as_posix()
        articles.append((rel, meta))

    # 카테고리별 그룹핑
    groups = {}
    for rel, meta in articles:
        cat = meta.get("category", "기타")
        groups.setdefault(cat, []).append((rel, meta))

    cat_labels = {
        "characters": "👤 등장인물",
        "power-system": "⚡ 능력 체계",
        "story": "📖 스토리",
        "world": "🌍 세계관",
        "rules": "📋 규칙",
        "기타": "📄 기타",
    }

    for cat, items in groups.items():
        label = cat_labels.get(cat, cat)
        body += f'<h2 style="margin-top:24px;margin-bottom:12px;font-size:16px;">{label}</h2>'
        body += '<div class="article-list">'
        for rel, meta in items:
            title = meta.get("title", rel.split("/")[-1])
            tags = meta.get("tags", [])
            tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags[:4])
            icon = category_icon(cat)
            body += f"""
            <a class="article-item" href="/article/{rel}">
              <span class="icon">{icon}</span>
              <div>
                <div>{title}</div>
                <div class="meta">{tags_html}</div>
              </div>
            </a>"""
        body += "</div>"

    bc = f'<a href="/">홈</a> / {work}'
    return render_page(body, title=work, breadcrumb=bc, active_work=work)


@app.route("/article/<path:article_path>")
def article(article_path):
    md_file = (WIKI_DIR / article_path).with_suffix(".md")
    if not md_file.exists():
        abort(404)

    text = md_file.read_text(encoding="utf-8")
    meta, body_md = parse_frontmatter(text)

    title = meta.get("title", md_file.stem)
    work = meta.get("work", "")
    tags = meta.get("tags", [])
    source = meta.get("source", "")
    date = meta.get("date", "")
    spoiler = meta.get("spoiler", "false") == "true"

    html_body = markdown2.markdown(body_md, extras=["tables", "fenced-code-blocks", "strike"])

    tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags)
    meta_items = []
    if work:
        meta_items.append(f'<span>📌 작품: <strong>{work}</strong></span>')
    if source:
        meta_items.append(f'<span>📚 출처: <strong>{source}</strong></span>')
    if date:
        meta_items.append(f'<span>📅 업데이트: <strong>{date}</strong></span>')
    if spoiler:
        meta_items.append('<span style="color:#e63946;">⚠️ 스포일러 포함</span>')

    meta_bar = f'<div class="article-meta-bar">{" ".join(meta_items)}<div>{tags_html}</div></div>'

    parts = article_path.split("/")
    bc_parts = ['<a href="/">홈</a>']
    if parts[0] in WORKS:
        bc_parts.append(f'<a href="/work/{parts[0]}">{parts[0]}</a>')
    bc_parts.append(title)
    bc = " / ".join(bc_parts)

    full_body = meta_bar + f'<div class="markdown-body">{html_body}</div>'
    return render_page(full_body, title=title, breadcrumb=bc, active_work=work)


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return redirect(url_for("home"))

    keywords = q.lower().split()
    results = []

    for md_file in sorted(WIKI_DIR.rglob("*.md")):
        if md_file.name == "index.md":
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        meta, body_md = parse_frontmatter(text)
        title = meta.get("title", md_file.stem)
        searchable = (title + " " + body_md + " " + " ".join(meta.get("tags", []))).lower()

        score = sum(1 for kw in keywords if kw in searchable)
        if score == 0:
            continue

        excerpt = ""
        for kw in keywords:
            idx = searchable.find(kw)
            if idx != -1:
                start = max(0, idx - 50)
                end = min(len(body_md), idx + 80)
                excerpt = "..." + body_md[start:end].replace("\n", " ") + "..."
                break

        rel = md_file.relative_to(WIKI_DIR).with_suffix("").as_posix()
        results.append((score, rel, title, excerpt, meta))

    results.sort(key=lambda x: x[0], reverse=True)

    body = f'<h1 class="page-title">🔍 검색 결과</h1>'
    body += f'<p class="search-query"><strong>"{q}"</strong> 검색 결과: {len(results)}건</p>'

    if not results:
        body += '<p style="color:#6c757d;">검색 결과가 없습니다. 다른 키워드로 시도해보세요.</p>'
    else:
        for _, rel, title, excerpt, meta in results:
            work = meta.get("work", "")
            tags = meta.get("tags", [])
            tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags[:3])
            body += f"""
            <div class="search-result">
              <h3><a href="/article/{rel}">{title}</a></h3>
              <div style="font-size:12px;color:#6c757d;margin:4px 0;">{work} {tags_html}</div>
              <div class="excerpt">{excerpt}</div>
            </div>"""

    bc = f'<a href="/">홈</a> / 검색: {q}'
    return render_page(body, title=f"검색: {q}", breadcrumb=bc, search_q=q)


# ── 실행 ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print(" Anime & Manga Wiki Viewer")
    print(" http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)
