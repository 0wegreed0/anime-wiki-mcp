"""
Anime & Manga Wiki - MCP Server
FastMCP 기반 Wiki Tool 6종 제공
"""

import os
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

from mcp.server.fastmcp import FastMCP

# ── 설정 ──────────────────────────────────────────────────────────────────────
mcp = FastMCP("Anime Wiki MCP Server")

WIKI_DIR = Path(__file__).parent.parent / "wiki"
WORKS = ["원피스", "나루토", "코드기어스", "귀멸의칼날", "데스노트", "장송의프리렌"]

# ── 내부 유틸 ─────────────────────────────────────────────────────────────────

def _resolve_path(path: str) -> Path:
    """경로 문자열을 안전한 절대 경로로 변환"""
    safe = path.strip("/").replace("..", "")
    full = (WIKI_DIR / safe).with_suffix(".md")
    return full


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Markdown 파일에서 YAML frontmatter와 본문 분리"""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta: dict = {}
    for line in parts[1].splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            raw = v.strip()
            # 리스트 처리: [a, b, c]
            if raw.startswith("[") and raw.endswith("]"):
                meta[k.strip()] = [x.strip().strip("'\"") for x in raw[1:-1].split(",") if x.strip()]
            else:
                meta[k.strip()] = raw.strip("'\"")
    return meta, parts[2].strip()


def _build_frontmatter(meta: dict) -> str:
    lines = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            lines.append(f"{k}: [{', '.join(v)}]")
        else:
            lines.append(f"{k}: {v}")
    lines.append("---")
    return "\n".join(lines)


def _update_index(article_path: Path, title: str, action: str = "add"):
    """wiki/index.md의 목차를 자동으로 업데이트"""
    index_path = WIKI_DIR / "index.md"
    relative = article_path.relative_to(WIKI_DIR).with_suffix("").as_posix()
    link = f"- [{title}]({relative}.md)"

    if not index_path.exists():
        index_path.write_text("# Anime Wiki - 목차\n", encoding="utf-8")

    content = index_path.read_text(encoding="utf-8")

    if action == "add" and link not in content:
        content += f"\n{link}"
        index_path.write_text(content, encoding="utf-8")
    elif action == "remove":
        lines = [l for l in content.splitlines() if relative not in l]
        index_path.write_text("\n".join(lines), encoding="utf-8")


# ── Tool 1: search_wiki ───────────────────────────────────────────────────────

@mcp.tool()
def search_wiki(query: str, work: Optional[str] = None) -> dict:
    """
    전체 Wiki에서 키워드를 검색합니다.

    Args:
        query: 검색할 키워드 (자연어 가능)
        work: 특정 작품으로 검색 범위 제한 (선택)
              ["원피스", "나루토", "코드기어스", "귀멸의칼날", "데스노트", "장송의프리렌"]

    Returns:
        results: 매칭된 문서 목록 [{title, path, excerpt, tags}]
        total: 총 결과 수
    """
    search_root = WIKI_DIR / work if work else WIKI_DIR
    if not search_root.exists():
        return {"results": [], "total": 0, "error": f"작품 '{work}'을 찾을 수 없습니다."}

    keywords = query.lower().split()
    results = []

    for md_file in sorted(search_root.rglob("*.md")):
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue

        meta, body = _parse_frontmatter(text)
        title = meta.get("title", md_file.stem)
        searchable = (title + " " + body + " " + " ".join(meta.get("tags", []))).lower()

        score = sum(1 for kw in keywords if kw in searchable)
        if score == 0:
            continue

        # excerpt: 첫 번째 키워드 주변 100자
        excerpt = ""
        for kw in keywords:
            idx = searchable.find(kw)
            if idx != -1:
                start = max(0, idx - 40)
                end = min(len(body), idx + 60)
                excerpt = "..." + body[start:end].replace("\n", " ") + "..."
                break

        relative = md_file.relative_to(WIKI_DIR).with_suffix("").as_posix()
        results.append({
            "title": title,
            "path": relative,
            "excerpt": excerpt,
            "tags": meta.get("tags", []),
            "work": meta.get("work", ""),
            "score": score,
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    # score 필드는 내부용이므로 제거
    for r in results:
        r.pop("score")

    return {"results": results, "total": len(results)}


# ── Tool 2: get_article ───────────────────────────────────────────────────────

@mcp.tool()
def get_article(path: str) -> dict:
    """
    특정 Wiki 문서의 전체 내용을 반환합니다.

    Args:
        path: 문서 경로 (예: "원피스/characters/루피", 확장자 불필요)

    Returns:
        title, content, metadata, exists
    """
    file_path = _resolve_path(path)

    if not file_path.exists():
        return {
            "exists": False,
            "title": "",
            "content": "",
            "metadata": {},
            "error": f"문서를 찾을 수 없습니다: {path}",
        }

    text = file_path.read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(text)

    return {
        "exists": True,
        "title": meta.get("title", file_path.stem),
        "content": body,
        "metadata": meta,
        "path": path,
    }


# ── Tool 3: list_articles ─────────────────────────────────────────────────────

@mcp.tool()
def list_articles(
    work: Optional[str] = None,
    tag: Optional[str] = None,
    category: Optional[str] = None,
) -> dict:
    """
    Wiki 문서 목록을 조회합니다.

    Args:
        work: 작품명 필터 (선택)
        tag: 태그 필터 - character, power, story, world, rules 등 (선택)
        category: 카테고리 필터 (선택)

    Returns:
        articles: [{title, path, tags, work, date}]
        count: 총 문서 수
    """
    search_root = WIKI_DIR / work if work else WIKI_DIR
    if not search_root.exists():
        return {"articles": [], "count": 0, "error": f"작품 '{work}'을 찾을 수 없습니다."}

    articles = []
    for md_file in sorted(search_root.rglob("*.md")):
        # index.md는 목록에서 제외
        if md_file.name == "index.md":
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue

        meta, _ = _parse_frontmatter(text)
        tags = meta.get("tags", [])
        art_category = meta.get("category", "")
        art_work = meta.get("work", "")

        # 태그 필터
        if tag and tag not in tags:
            continue
        # 카테고리 필터
        if category and art_category != category:
            continue

        relative = md_file.relative_to(WIKI_DIR).with_suffix("").as_posix()
        articles.append({
            "title": meta.get("title", md_file.stem),
            "path": relative,
            "tags": tags,
            "work": art_work,
            "category": art_category,
            "date": meta.get("date", ""),
        })

    return {"articles": articles, "count": len(articles)}


# ── Tool 4: create_article ────────────────────────────────────────────────────

@mcp.tool()
def create_article(
    path: str,
    title: str,
    content: str,
    tags: Optional[list] = None,
    work: Optional[str] = None,
    source: Optional[str] = None,
    spoiler: bool = False,
) -> dict:
    """
    새 Wiki 문서를 생성합니다.

    Args:
        path: 생성할 경로 (예: "원피스/characters/에이스")
        title: 문서 제목
        content: Markdown 본문
        tags: 태그 목록 (선택)
        work: 작품명 (선택)
        source: 정보 출처 (예: "원피스 570화") (선택)
        spoiler: 스포일러 포함 여부 (기본값: false)

    Returns:
        success, path, message
    """
    file_path = _resolve_path(path)

    if file_path.exists():
        return {
            "success": False,
            "path": path,
            "message": f"이미 존재하는 문서입니다: {path}. update_article을 사용하세요.",
        }

    file_path.parent.mkdir(parents=True, exist_ok=True)

    meta = {
        "title": title,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "tags": tags or [],
        "work": work or "",
        "source": source or "",
        "spoiler": str(spoiler).lower(),
    }

    full_text = _build_frontmatter(meta) + "\n\n# " + title + "\n\n" + content
    file_path.write_text(full_text, encoding="utf-8")
    _update_index(file_path, title, action="add")

    return {
        "success": True,
        "path": path,
        "message": f"문서 생성 완료: {file_path.name}",
    }


# ── Tool 5: update_article ────────────────────────────────────────────────────

@mcp.tool()
def update_article(
    path: str,
    content: Optional[str] = None,
    append: Optional[str] = None,
    title: Optional[str] = None,
    tags: Optional[list] = None,
    source: Optional[str] = None,
) -> dict:
    """
    기존 Wiki 문서를 수정합니다.

    Args:
        path: 수정할 문서 경로
        content: 새로운 본문 (전체 교체, 선택)
        append: 기존 내용 뒤에 추가할 내용 (선택)
        title: 새 제목 (선택)
        tags: 새 태그 목록 (선택)
        source: 새 출처 (선택)

    Returns:
        success, message
    """
    file_path = _resolve_path(path)

    if not file_path.exists():
        return {"success": False, "message": f"문서를 찾을 수 없습니다: {path}"}

    text = file_path.read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(text)

    if title:
        meta["title"] = title
    if tags is not None:
        meta["tags"] = tags
    if source:
        meta["source"] = source
    meta["date"] = datetime.now().strftime("%Y-%m-%d")

    if content is not None:
        body = content
    if append:
        body = body + "\n\n" + append

    full_text = _build_frontmatter(meta) + "\n\n" + body
    file_path.write_text(full_text, encoding="utf-8")

    return {"success": True, "message": f"문서 수정 완료: {file_path.name}"}


# ── Tool 6: delete_article ────────────────────────────────────────────────────

@mcp.tool()
def delete_article(path: str, confirm: bool = False) -> dict:
    """
    Wiki 문서를 삭제합니다.

    Args:
        path: 삭제할 문서 경로
        confirm: 반드시 true로 설정해야 삭제됩니다 (안전장치)

    Returns:
        success, message
    """
    if not confirm:
        return {
            "success": False,
            "message": "삭제하려면 confirm=true 를 명시적으로 전달해야 합니다.",
        }

    file_path = _resolve_path(path)

    if not file_path.exists():
        return {"success": False, "message": f"문서를 찾을 수 없습니다: {path}"}

    text = file_path.read_text(encoding="utf-8")
    meta, _ = _parse_frontmatter(text)
    title = meta.get("title", file_path.stem)

    file_path.unlink()
    _update_index(file_path, title, action="remove")

    return {"success": True, "message": f"문서 삭제 완료: {file_path.name}"}


# ── 실행 ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
