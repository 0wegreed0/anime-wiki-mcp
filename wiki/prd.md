---
title: PRD (Product Requirements Document)
date: 2026-06-14
tags: [PRD, MCP, wiki, specification]
author: 12223723 김준태
---

# PRD — Anime & Manga Wiki Tool (MCP 기반)

## 1. 프로젝트 개요

### 1.1 한 줄 정의
> **자연어로 대화하듯이 애니메이션/만화 지식을 검색·편집할 수 있는 MCP 서버 기반 Wiki Tool**

### 1.2 배경 및 문제 정의

애니메이션/만화 팬이 작품 정보를 찾을 때 겪는 불편함:

| 기존 방식 | 문제점 |
|-----------|--------|
| 나무위키 직접 검색 | 광고, 스포일러 노출, 원하는 정보까지 많은 클릭 필요 |
| LLM에게 직접 질문 | 학습 데이터 기준이라 최신 정보 부정확, 할루시네이션 |
| 구글 검색 | 여러 페이지를 직접 읽어야 하고 출처 신뢰도 불균일 |

**해결책**: 사용자가 직접 관리하는 Wiki를 MCP 서버로 노출하여, AI Agent가 Wiki를 도구로 활용해 정확한 정보를 제공한다.

---

## 2. 목표 (Goals)

### 2.1 핵심 목표
1. **Wiki 조회**: 자연어 질문 → MCP Tool 호출 → Wiki 검색 → 정확한 답변
2. **Wiki 편집**: Agent를 통해 새 문서 작성 및 기존 문서 수정
3. **Wiki 시각화**: 웹 브라우저에서 Wiki 문서를 읽기 편하게 렌더링

### 2.2 비목표 (Non-Goals)
- 실시간 크롤링 또는 외부 데이터 자동 수집
- 다중 사용자 동시 편집 (협업 기능)
- 모바일 앱 제공
- 위 6개 작품 외 자동 확장

---

## 3. 사용자 시나리오 (User Stories)

| # | 시나리오 | 기대 동작 |
|---|----------|-----------|
| US-01 | "원피스에서 루피의 기어 종류 알려줘" | Agent → `search_wiki("루피 기어")` → 결과 반환 |
| US-02 | "귀멸의 칼날 호흡법 전부 나열해줘" | Agent → `get_article("귀멸의칼날/호흡법")` → 목록 출력 |
| US-03 | "데스노트 규칙 중에 방해 규칙 찾아줘" | Agent → `search_wiki("데스노트 규칙 방해")` → 해당 항목 반환 |
| US-04 | "장송의 프리렌 캐릭터 목록 보여줘" | Agent → `list_articles("장송의프리렌", tag="character")` → 목록 |
| US-05 | "나루토에 미나토 정보 추가해줘" | Agent → `create_article(...)` → 새 문서 생성 |
| US-06 | "코드기어스 wiki에 있는 내용 수정해줘" | Agent → `update_article(...)` → 문서 업데이트 |

---

## 4. 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────┐
│                        사용자                            │
│            (Claude Code CLI 또는 웹 채팅)               │
└──────────────────────┬──────────────────────────────────┘
                       │ 자연어 질문
                       ▼
┌─────────────────────────────────────────────────────────┐
│                   AI Agent (Claude)                      │
│         - 질문 분석 및 Tool 선택                         │
│         - MCP Client로 Tool 호출                        │
│         - 결과를 자연어로 변환                           │
└──────────────────────┬──────────────────────────────────┘
                       │ MCP Protocol (JSON-RPC)
                       ▼
┌─────────────────────────────────────────────────────────┐
│               MCP 서버 (wiki_mcp_server.py)              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐  │
│  │  search  │ │   get    │ │  create  │ │  update   │  │
│  │  _wiki   │ │ _article │ │ _article │ │ _article  │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────┘  │
│  ┌──────────┐ ┌──────────┐                              │
│  │   list   │ │  delete  │                              │
│  │ _articles│ │ _article │                              │
│  └──────────┘ └──────────┘                              │
└──────────────────────┬──────────────────────────────────┘
                       │ 파일 읽기/쓰기
                       ▼
┌─────────────────────────────────────────────────────────┐
│                  Wiki 저장소 (wiki/)                      │
│  wiki/                                                   │
│  ├── index.md                                            │
│  ├── domain-definition.md                               │
│  ├── 원피스/                                             │
│  │   ├── index.md                                        │
│  │   ├── characters/루피.md                              │
│  │   └── power-system/악마의열매.md                      │
│  ├── 나루토/                                             │
│  ├── 코드기어스/                                         │
│  ├── 귀멸의칼날/                                         │
│  ├── 데스노트/                                           │
│  └── 장송의프리렌/                                       │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│              Wiki Web Viewer (wiki_viewer.py)            │
│         - Flask 기반 로컬 웹 서버                        │
│         - Markdown → HTML 렌더링                        │
│         - 작품별 탐색 UI                                 │
│         - http://localhost:5000                          │
└─────────────────────────────────────────────────────────┘
```

---

## 5. MCP Tool 사양 (Tool Specification)

### Tool 1: `search_wiki`
```
설명: 전체 Wiki에서 키워드 검색
입력:
  - query (str, 필수): 검색 키워드 (자연어 가능)
  - work (str, 선택): 특정 작품으로 범위 제한
    ["원피스", "나루토", "코드기어스", "귀멸의칼날", "데스노트", "장송의프리렌"]
출력:
  - results (list): 매칭된 문서 목록 [{title, path, excerpt, score}]
  - total (int): 총 결과 수
```

### Tool 2: `get_article`
```
설명: 특정 Wiki 문서 전체 내용 반환
입력:
  - path (str, 필수): 문서 경로 (예: "원피스/characters/루피")
출력:
  - title (str): 문서 제목
  - content (str): Markdown 전체 내용
  - metadata (dict): tags, date, source 등
  - exists (bool): 문서 존재 여부
```

### Tool 3: `list_articles`
```
설명: 작품별 또는 태그별 문서 목록 조회
입력:
  - work (str, 선택): 작품명 필터
  - tag (str, 선택): 태그 필터 (character, power, story, world 등)
  - category (str, 선택): 카테고리 필터
출력:
  - articles (list): [{title, path, tags, date}]
  - count (int): 총 문서 수
```

### Tool 4: `create_article`
```
설명: 새 Wiki 문서 생성
입력:
  - path (str, 필수): 생성할 경로 (예: "원피스/characters/에이스")
  - title (str, 필수): 문서 제목
  - content (str, 필수): Markdown 본문
  - tags (list, 선택): 태그 목록
  - source (str, 선택): 정보 출처
출력:
  - success (bool)
  - path (str): 생성된 파일 경로
  - message (str)
```

### Tool 5: `update_article`
```
설명: 기존 Wiki 문서 수정
입력:
  - path (str, 필수): 수정할 문서 경로
  - content (str, 선택): 새로운 전체 내용 (전체 교체)
  - append (str, 선택): 기존 내용 뒤에 추가할 내용
  - metadata (dict, 선택): 업데이트할 메타데이터
출력:
  - success (bool)
  - message (str)
```

### Tool 6: `delete_article`
```
설명: Wiki 문서 삭제
입력:
  - path (str, 필수): 삭제할 문서 경로
  - confirm (bool, 필수): true여야만 실행 (안전장치)
출력:
  - success (bool)
  - message (str)
```

---

## 6. Wiki 문서 구조 (Schema)

모든 Wiki 문서는 아래 메타데이터 형식을 따른다:

```markdown
---
title: 문서 제목
date: YYYY-MM-DD
tags: [태그1, 태그2]
work: 작품명
category: characters | power-system | story | world | rules
source: 작품 내 근거 (예: "원피스 1000화", "공식 설정집")
spoiler: false | true
---

# 제목

본문 내용...
```

---

## 7. 기술 스택

| 구성 요소 | 기술 | 선택 이유 |
|-----------|------|-----------|
| MCP 서버 | Python + `mcp` 라이브러리 (FastMCP) | 공식 Python SDK, 간결한 Tool 선언 방식 |
| Wiki 저장소 | Markdown 파일 (.md) | 사람이 직접 편집 가능, Git 친화적 |
| 검색 엔진 | Python `re` + 파일 시스템 탐색 | 외부 의존성 없이 경량 구현 |
| Web Viewer | Flask + markdown2 | 로컬 실행 간단, Markdown 렌더링 라이브러리 풍부 |
| Agent | Claude (Claude Code CLI) | MCP 프로토콜 기본 지원 |

---

## 8. MVP 정의 (Minimum Viable Product)

MVP 범위에 포함되는 기능:

| 기능 | MVP 포함 | 비고 |
|------|----------|------|
| search_wiki Tool | ✅ | 키워드 기반 전문 검색 |
| get_article Tool | ✅ | 문서 전체 읽기 |
| list_articles Tool | ✅ | 목록 조회 |
| create_article Tool | ✅ | 새 문서 생성 |
| update_article Tool | ✅ | 문서 수정 |
| delete_article Tool | ✅ | 문서 삭제 (confirm 필요) |
| Web Viewer (Flask) | ✅ | 로컬 http://localhost:5000 |
| 6개 작품 초기 문서 | ✅ | 작품당 최소 3개 문서 |
| 다국어 지원 | ❌ | 한국어 전용 |
| 사용자 인증 | ❌ | 로컬 단독 사용 가정 |

---

## 9. 구현 우선순위

```
Phase 1 (Core)
├── MCP 서버 기본 구조 설계
├── search_wiki, get_article, list_articles 구현
└── 초기 Wiki 문서 작성 (6개 작품 × 3개 이상)

Phase 2 (Edit)
├── create_article, update_article, delete_article 구현
└── index.md 자동 업데이트 연동

Phase 3 (Viewer)
├── Flask 기반 Web Viewer 구현
└── Markdown 렌더링 + 작품별 사이드바 UI

Phase 4 (Docs)
└── README.md, 의사결정 문서 정리 및 제출 준비
```

---

## 10. 성공 기준 (Success Criteria)

1. Claude Code에서 MCP 서버 연결 후 자연어로 Wiki 조회가 동작한다
2. `search_wiki("루피")` 호출 시 원피스 관련 문서가 반환된다
3. 새 문서를 생성하면 실제 `.md` 파일이 생성되고 index가 업데이트된다
4. Flask 웹 뷰어에서 모든 Wiki 문서가 렌더링된다
5. 제출 요구 산출물 5종이 모두 완성된다
