# Anime Wiki MCP Agent

> AI Agent가 MCP(Model Context Protocol)를 통해 Anime & Manga 지식을 검색·편집할 수 있는 Wiki 시스템

![demo](demo/screenshot.png)

---

## 30분 온보딩 가이드

이 가이드를 따라하면 30분 안에 시스템을 직접 실행해볼 수 있습니다.

---

### 시스템 구성

```
anime-wiki-mcp/
├── CLAUDE.md              # LLM 하네스 — LLM이 지켜야 할 운영 지침
├── RULES.md               # Agent 행동 규칙
├── .claude/
│   └── settings.json      # Hook 설정 (파일 편집 시 자동 로그)
├── wiki/                  # Wiki 문서 (Markdown)
│   ├── index.md           # 전체 목차
│   ├── 원피스/
│   ├── 나루토/
│   └── ...
├── raw/                   # 원본 소스 파일 (읽기 전용)
├── tools/
│   ├── wiki_mcp_server.py # MCP 서버 (Tool 6종)
│   └── wiki_viewer.py     # Flask 웹 뷰어
└── demo/
    └── screenshot.png     # 실행 화면
```

**데이터 흐름:**
```
사용자 (자연어)
    ↓
Claude Code (AI Agent)
    ↓  MCP Protocol
tools/wiki_mcp_server.py
    ↓  파일 I/O
wiki/*.md
```

---

### Step 1 — 환경 설치 (5분)

Python 3.10+ 필요

```bash
# 1. 레포 클론
git clone https://github.com/<your-username>/anime-wiki-mcp.git
cd anime-wiki-mcp

# 2. 의존성 설치
pip install -r requirements.txt

# 3. Claude Code CLI 설치 (미설치 시)
npm install -g @anthropic-ai/claude-code
```

---

### Step 2 — MCP 서버 등록 (5분)

Claude Code에 MCP 서버를 등록합니다.

```bash
claude mcp add wiki-server -- python tools/wiki_mcp_server.py
```

등록 확인:
```bash
claude mcp list
# wiki-server: python tools/wiki_mcp_server.py
```

---

### Step 3 — Claude Code로 Wiki 사용하기 (10분)

```bash
# 이 레포 폴더에서 Claude Code 실행
claude
```

**검색 예시:**
```
루피의 기어 5에 대해 알려줘
```

**문서 추가 예시:**
```
나루토의 구미 차크라 모드에 대한 Wiki 문서를 만들어줘
```

**목록 조회 예시:**
```
원피스 관련 Wiki 문서 목록을 보여줘
```

---

### Step 4 — 웹 뷰어로 확인 (5분)

```bash
python tools/wiki_viewer.py
```

브라우저에서 `http://localhost:5000` 접속 → 사이드바에서 작품별로 문서를 탐색할 수 있습니다.

---

### MCP Tool 목록

| Tool | 설명 |
|------|------|
| `search_wiki` | 키워드로 Wiki 전체 검색 |
| `get_article` | 특정 문서 내용 조회 |
| `list_articles` | 작품/태그별 문서 목록 |
| `create_article` | 새 문서 생성 |
| `update_article` | 기존 문서 수정 |
| `delete_article` | 문서 삭제 (confirm=true 필요) |

---

### Wiki 문서 형식

모든 문서는 상단에 frontmatter를 포함합니다:

```markdown
---
title: 몽키 D. 루피
date: 2025-06-01
tags: [character, main]
work: 원피스
source: 원피스 1화~
spoiler: false
---

# 몽키 D. 루피

...본문...
```

---

### Hook 동작 방식

`.claude/settings.json`에 PostToolUse Hook이 설정되어 있습니다.  
파일이 편집될 때마다 `wiki/edit-log.txt`에 타임스탬프와 파일 경로가 자동으로 기록됩니다.

```
[2025-06-01 14:30:00] File modified: wiki/원피스/characters/루피.md
```

---

### 현재 Wiki 수록 작품

- 원피스 (One Piece)
- 나루토 (Naruto)
- 코드기어스 (Code Geass)
- 귀멸의 칼날 (Demon Slayer)
- 데스노트 (Death Note)
- 장송의 프리렌 (Frieren)

---

### 문제 해결

**MCP 서버가 연결되지 않을 때:**
```bash
# mcp 패키지 재설치
pip install --upgrade mcp
# 서버 재등록
claude mcp remove wiki-server
claude mcp add wiki-server -- python tools/wiki_mcp_server.py
```

**웹 뷰어 포트 충돌 시:**
```bash
# 포트 변경해서 실행
python tools/wiki_viewer.py --port 5001
```
