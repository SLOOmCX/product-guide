# 올릿 제품 가이드 (SKU 응대 가이드 웹사이트)

전 브랜드 제품별 **키포인트 · 사용법/유의사항 · 자주 묻는 질문**을 한곳에서 찾는 정적 사이트.
원본: [CX팀] 올릿 전 브랜드 SKU 응대 가이드 구글 시트.

## 폴더 구조
```
index.html          화면 틀
assets/style.css    디자인
assets/app.js       화면 그리기 · 검색 · 주소(링크) 처리
data/config.js      사이트 설정 (외부 공개 전 내부용 표시 끄기)
data/catalog.js     제품 데이터 (브랜드 → 분류 → 제품)
images/             제품 이미지 (images/브랜드/파일명)
```
빌드 과정 없음. `index.html`을 더블클릭해도 열리고, GitHub Pages에 그대로 올려도 동작함.

## 주소 규칙
| 주소 | 화면 |
|---|---|
| `#/` | 홈 |
| `#/common` | 전 브랜드 공통 FAQ |
| `#/b/slm` | 브랜드 페이지 (브랜드 `code`) |
| `#/p/slm-18` | 제품 페이지 전체 (제품 `id`) |
| `#/p/slm-18/usage` | 사용법·유의사항만 (`kp` 키포인트 / `faq` FAQ) |
| `#/search/완충` | 검색 결과 |
| `#/changelog` | 업데이트 내역 |

브랜드 `code`·제품 `id`는 `data/catalog.js`에 고정값으로 들어 있음. 이름을 바꿔도 링크 유지, **id를 바꾸면 기존 링크가 깨짐**.
새 제품은 그 브랜드 마지막 번호 다음 id를 붙임 (예: 슬룸 43번째 → `slm-43`). 옛 한글 주소는 새 주소로 바뀌어 열림.

## 배포
- `main`에 push하면 GitHub Actions(`.github/workflows/deploy-pages.yml`)가 업데이트 내역을 만들고 배포. 1~2분 뒤 반영.
- 커밋 메시지 = 업데이트 내역 문구. **한글 제목 + 본문 `- ` 글머리표**로 작성.
- `data/changelog.js`는 자동 생성 파일(레포에 없음). 로컬 확인용: `node .github/scripts/build-changelog.js`
- 레포에 올라가는 것: `index.html`, `assets/`, `data/`, `images/`, `.github/`, `README.md`, `WRITING_RULES.md`, `tools/` (`.gitignore` 화이트리스트). `source/`(채널톡 원본)·검수 리포트·`CLAUDE.md`는 로컬 전용.
- 사이트에 배포되는 것은 `index.html`, `assets/`, `data/`, `images/`뿐. 레포는 Public이라 나머지 파일도 GitHub에서는 누구나 볼 수 있음.

## 데이터 형식 (data/catalog.js)
```js
{ name:'목편한케어 플라잉',
  kp:`키포인트 문장`,
  staffNote:`내부 메모 (config에서 끄면 숨김)`,
  images:[{src:'images/슬룸/flying-01.jpg', caption:'설명'}],
  usage:[{title:'유의사항', when:'불량 문의 시', body:`고객 발송 문구`, images:[...]}],
  faq:[{q:'질문', a:`답변`, images:[...]}] }
```

## 외부 공개 전 체크
- `data/config.js` → `showStaffNotes:false`, `showStatus:false`
- 내부 정책 문구(무상 A/S 기준 등) 노출 범위 확인
- GitHub Pages는 레포가 비공개여도 사이트 주소를 아는 사람은 접근 가능 (접근 제한은 별도 플랜 필요 — 확인 필요)
