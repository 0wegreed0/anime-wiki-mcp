# CLAUDE.md — Anime Wiki MCP 운영 지침

## 이 프로젝트란?
Anime & Manga 지식을 축적하는 **LLM Wiki**입니다.  
`wiki/` 폴더에 .md 파일로 지식을 관리하며, `tools/wiki_mcp_server.py`가 MCP Tool을 제공합니다.

---

## 새 소스가 주어졌을 때 (LLM Maintenance)

1. 소스(텍스트, URL 등)를 읽고 핵심 내용을 추출한다
2. `wiki/<작품명>/` 아래 적절한 경로로 `.md` 파일을 생성한다
   - 캐릭터: `<작품>/characters/<이름>.md`
   - 능력/기술: `<작품>/power-system/<이름>.md`
   - 스토리: `<작품>/story/<에피소드>.md`
3. 파일 상단에 아래 메타데이터를 반드시 포함한다

```
---
title: 문서 제목
date: YYYY-MM-DD
tags: [character, power, story, world, rules]
work: 작품명
source: 정보 출처
spoiler: false
---
```

4. `wiki/index.md`를 업데이트한다

---

## 사용자 질문에 답할 때 (User Query)

1. 먼저 `search_wiki` MCP Tool로 키워드를 검색한다
2. 결과가 있으면 `get_article`로 상세 내용을 가져온다
3. Wiki에 없는 내용이면 솔직하게 "Wiki에 없는 내용입니다"라고 말한다
4. 필요하면 새 정보를 Wiki에 추가할지 물어본다

---

## 절대 하지 말 것

- `wiki/` 폴더 외부에 지식 파일을 만들지 않는다
- `wiki/index.md` 업데이트를 빠뜨리지 않는다
- 확인되지 않은 내용을 Wiki에 추가하지 않는다
- 스포일러 포함 문서는 반드시 `spoiler: true`를 표시한다
