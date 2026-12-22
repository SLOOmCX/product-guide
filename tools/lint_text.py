#!/usr/bin/env python3
"""제품 가이드 문구 검수 (WRITING_RULES.md 규칙 구현)

사용법
  node tools/catalog_io.js export work/catalog.json
  python3 tools/lint_text.py work/catalog.json --report "검수리포트.md"        # 확인용 (변경 없음)
  python3 tools/lint_text.py work/catalog.json --fix work/catalog.fixed.json  # 자동 수정본 생성
  node tools/catalog_io.js import work/catalog.fixed.json

검수 대상: 키포인트, 사용법·유의사항 본문, FAQ 질문·답변, 공통 FAQ, 부록
검수 대상: FAQ '같은 질문 다른 표현'(aka)도 질문과 같은 규칙 (2026-12-17 혜정: 사이트는 내부·업체용이라 바른 표현이 우선)
검수 제외: URL
"""
import json, re, sys, argparse, difflib, html

# ───────── 규칙 데이터 ─────────
# R6 제품명 공식 표기 (변형 → 공식). 공식 = 사이트 제품명(공식몰 표기)
PRODUCT_ALIASES = {
    '목마사지베개V2': '목 마사지 베개 V2', '목마사지베개 V2': '목 마사지 베개 V2', '목 마사지베개 V2': '목 마사지 베개 V2', '목 마사지 베게 V2': '목 마사지 베개 V2', '목마사지베게 V2': '목 마사지 베개 V2', '목마사지베게V2': '목 마사지 베개 V2',
    '넥숄더힐링케어V2': '넥숄더 힐링케어 V2', '넥숄더힐링케어 V2': '넥숄더 힐링케어 V2', '넥숄더힐링케어V1': '넥숄더 힐링케어 V1', '넥숄더힐링케어': '넥숄더 힐링케어',
    '목베개플러스': '목베개 플러스', '허리베개프로': '허리베개 프로', '목베개프로': '목베개 프로',
    '허리편한케어V1': '허리편한케어 V1', '허리편한케어V2': '허리편한케어 V2', '허리편한케어V2+': '허리편한케어 V2+',
    '발편한케어V1': '발편한케어 V1', '발편한케어V2': '발편한케어 V2', '넥숄더힐링케어V2': '넥숄더 힐링케어 V2',
    '바디풀고컷': '바디 풀고컷', '블루아가베 바디 워시': '블루아가베 바디워시', '마사지기 연장 벨트': '마사지기 연장벨트', '복부 순환 마스터': '복부순환마스터', '종아리 편한케어': '종아리편한케어',
}
# R8 오탈자 사전 (틀림 → 맞음). 문맥상 확실한 것만 등록
TYPOS = {'제품 은 ': '제품은 ', 'LED 가 ': 'LED가 ', 
    '겅증': '검증', '모델병 :': '모델명 :', '모델병:': '모델명:', 'made in chine': 'made in china',
    '간현하게': '간편하게', '덜여주고': '덜어주고', '도롤': '도록', '안심사고': '안심하고', '달다리즌': '달라지는',
    '정세수': '정제수', '6시간 이속': '6시간 이상', '민간해진': '민감해진', '고주마': '고주파', '바리브레이션': '바이브레이션',
    '향균': '항균', '안되요': '안 돼요', '되요.': '돼요.', '할께요': '할게요', '몇일': '며칠', '금새': '금세',
    '앨·뒷면': '앞·뒷면', '가벼게': '가볍게', '해주시면냄새': '해주시면 냄새',
}
# R10 팀 표기 규칙 (CS 템플릿 '작성 규칙' 메뉴와 동일)
TERMS = {'사은품': '증정품', '(브랜드명)': '{브랜드명}', '(제품명)': '{제품명}', '투엘브어클락': "12 o'clock",
         '망그러진곰': '망그러진 곰', '핑구피규어': '핑구 피규어', '올인원 립밥': '올인원 립밤',
         'EMS기기': 'EMS 기기', '증기배출구': '증기 배출구', '끓는 점': '끓는점', '브러시': '브러쉬'}
# 정규식 표기 통일 (시트 정비 규칙 2026-12-11)
TERMS_RE = [
    (r'(\d(?:\.\d+)?(?:mm|cm|m)?)\s*[x×*]\s*(?=\d)', r'\1 X '),                 # 곱셈 기호는 대문자 X, 앞뒤 한 칸
    (r'(\d(?:\.\d+)?(?:mm|cm|m)?) ?X ?(?=\d)', r'\1 X '),
    (r'(\d(?:\.\d+)?(?:mm|cm|m))\s*[x×]\s*(?=[가-힣(])', r'\1 X '),   # 42cm x 세로 → 42cm X 세로
    (r'(\d(?:\.\d+)?)xm\b', r'\1cm'),                                  # 15.5xm 오타
    (r'5V\s*[/,]?\s*2A', '5V 2A'), (r'5V\s*[/,]?\s*1A', '5V 1A'), (r'5V\s*[/,]?\s*1\.5A', '5V 1.5A'),
    (r'(?i)\bC\s*타입|타입\s*-?\s*C\b|\btype[\s-]?c\b', 'Type-C'),
    (r'(\d) 단계', r'\1단계'),
    (r'(?<=\S) +:(?=\s|$)', ':'),                                                     # 콜론 앞 공백 없음
    (r'(말씀|부탁|감사) (드리|드립|드려|드릴|드렸)', r'\1\2'),                           # 사전 등재 합성어
    # '안심하고'는 불량 아님 설명에서만 — 안전성·효능 보증 문맥의 정형 문장은 걷어냄
    (r'(타이머 기능이 내장되어 있)어,? 안심하고 사용하실 수 있습니다\.', r'\1습니다.'),
    (r'자동 종료되기에 안심하고 사용하실 수 있습니다\.', '자동 종료됩니다.'),
    (r'피부가 민감하신 분들도 보다 안심하고 사용 가능하며, ', ''),
    (r'민감한 피부에도 안심하고 사용할 수 있습니다', '민감한 피부에도 사용할 수 있습니다'),
    (r'자동 종료되어, 안심하고 사용하실 수 있습니다\.', '자동 종료됩니다.'),
    (r'까다로운 기준을 통과한 안전한 제품으로 (?:온 가족이 )?안심하고 사용할 수 있습니다\.', '아래 기준의 검사를 거친 제품입니다.'),
    (r'사용\s*전\s*CHECK', '사용 전 확인'),   # 소제목 안 CHECK 단어는 한글로 (라벨 [CHECK n]은 유지)
    (r'Type-C(을|은|이|과)(?![가-힣])', lambda m: 'Type-C' + {'을': '를', '은': '는', '이': '가', '과': '와'}[m.group(1)]),
]
# 기호 통일 (웹 CS 템플릿 실사용 기준, 2026-12-11)
#  · 링크 안내 화살표는 👉 (☞ 금지) · 번호는 ①②③ (➊❶ 계열 금지) · 줄머리 글머리표는 · (• 금지)
#  · 체크·경고 등 이모지형이 있는 기호는 컬러 이모지로 표시(✔→✔️, ☑→☑️, ⚠→⚠️ …)
#  · ※ ▶ ■ ● ○ ◎ ◼ ◻ 는 CS 템플릿에서도 쓰는 표기라 유지(●○◎ 등은 표시등 의미)
_NEG = {**{chr(0x278A + i): chr(0x2460 + i) for i in range(10)}, **{chr(0x2776 + i): chr(0x2460 + i) for i in range(10)}}
SYMBOL_RE = [
    (r'☞\uFE0F?', '👉'),
    (r'👉(?=[^\s])', '👉 '),
    (r'[\u278A-\u2793\u2776-\u277F]', lambda m: _NEG[m.group()]),
    (r'(?m)^([ \t]*)•', r'\1·'),
    (r'([✔☑⚠❄✈☀❤✂☎✉✏])(?!\uFE0F)', '\\1\uFE0F'),
]
# 같은 제품 괄호 병기 — 두 이름을 함께 설명하는 문장(이름 변경 안내 등)이 있는 글은 건드리지 않음
PAIR_NAMES = [   # (현재 이름, 옛 이름 정규식) — 2026-12-11 혜정 확정: 본문·질문엔 현재 이름만, 옛 이름은 제품 페이지 제목에만 '(구 …)'
    ('목베개', r'목편한베개'),
    ('복부순환마스터', r'허리편한케어 ?마스터'),
]

BOJO = r'([가-힣](?:해|어|아|여|워|와|쳐|켜|려|겨|내|봐|놔|줘|써|러|가|서|눠|꿔|둬|뤄|춰))'
BOJO_NEXT = r'(주세요|주시|주셔|주십|주실|주신|주고|주면|주는|줍니|준다|줄 |드리|드릴|드립|드려|드렸|드린)'
EMOJI = r'[\U0001F300-\U0001FAFF☀-➿]'
JONGSEONG_DIGIT = set('013678')   # 영·일·삼·육·칠·팔 → 받침 있음

EMOJI_START = re.compile(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]|:\)|\^\^|;\)')
def split_sentences(t):
    out = []
    for line in t.split('\n'):
        # 표·※·*·글머리(· - •) 줄은 한 줄로 둠 — 나누면 둘째 문장이 기호를 잃고 목록 밖으로 떨어짐 (2026-12-16 발견)
        if re.match(r'[ \t]*(?:[|※*·•]|-\s)', line): out.append(line); continue
        depth, buf, i = 0, [], 0
        while i < len(line):
            ch = line[i]; buf.append(ch)
            if ch in '([{（': depth += 1
            elif ch in ')]}）': depth = max(0, depth - 1)
            elif ch in '.?!' and depth == 0 and i > 0 and re.match(r'[가-힣]', line[i - 1]):
                j = i + 1
                while j < len(line) and line[j] in '.?!~': buf.append(line[j]); j += 1
                k = j
                while k < len(line) and line[k] in ' \t': k += 1
                if k > j and k < len(line) and not EMOJI_START.match(line, k) and line[k] not in ')]}"\'”’':
                    indent = re.match(r'[ \t]*', line).group(0)
                    out.append(''.join(buf)); buf = [indent]; i = k; continue
                i = j; continue
            i += 1
        out.append(''.join(buf))
    return '\n'.join(out)

# 문장 끝 마침표: 서술형(…니다/…요/…다) 문장이 문장부호 없이 끝나면 '.' (의문형은 '?'), 명사형(…임/…함)은 그대로
END_FORMAL = r'(?:니다|[었았였했겠]다|[한된있없같는]다|(?<![필중주소개수요])요|죠|니까)'
END_TAIL = r'((?:\s*(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]\uFE0F?|:\)|\^\^|;\)))*)\s*$'
QUESTION = re.compile(r'(?:나요|까요|가요|니까|는지요|던가요)$')
def end_period(t):
    out = []
    for line in t.split('\n'):
        m = re.match(r'^(.*[가-힣])' + END_TAIL, line)
        if m and re.search(END_FORMAL + r'$', m.group(1)) and line.count('(') <= line.count(')'):
            body, tail = m.group(1), m.group(2)
            line = body + ('?' if QUESTION.search(body) else '.') + tail
        out.append(line)
    return '\n'.join(out)

# 본문 소제목: ■ 대신 주제 이모지 (CS 템플릿 방식: 🚚 회수 안내, 💸 입금 안내 …)
def pick(label):
    if re.search(r'사용\s*방법|방법$', label): return '📍'
    if re.search(r'사용\s*전|CHECK|확인|주의|유의', label, re.I): return '✅'
    if re.search(r'참고|TIP', label, re.I): return '💡'
    return '🔹'
def heading_marker(t):
    t = re.sub(r'(?m)^([ \t]*)\[(?!(?:STEP|CHECK) \d)([^\]\n]{1,40})\][ \t]*$', lambda m: m.group(1) + pick(m.group(2)) + ' ' + m.group(2), t)   # '[충전 상태 확인 방법]'만 있는 줄도 소제목
    return re.sub(r'(?m)^([ \t]*)■\uFE0F?\s*(.+)$', lambda m: m.group(1) + pick(m.group(2)) + ' ' + m.group(2), t)

# 단계·확인 라벨 표기 (2026-12-11 확정): 순서대로 하는 사용 절차 = [STEP n], 순서 없는 확인·주의 항목 = [CHECK n]
#  'STEP 1.', '☑️ STEP 1.', 'Step 01', 'STEP1' → '[STEP 1]' / 라벨만 있는 줄은 다음 줄과 합침
def step_label(t):
    t = re.sub(r'(?mi)^([ \t]*)(?:[☑✅✔]\uFE0F?[ \t]*)?\[?[ \t]*(STEP|CHECK)[ \t]*0*(\d+)[ \t]*\]?[ \t]*[.:)]?[ \t]*(?=\S|$)',
               lambda m: f"{m.group(1)}[{m.group(2).upper()} {int(m.group(3))}] ", t)
    t = re.sub(r'(?m)^([ \t]*\[(?:STEP|CHECK) \d+\]) *\n(?=[ \t]*[^\s·\-•※①-⑳])', r'\1 ', t)   # 라벨만 있는 줄 + 다음 줄(글머리 목록이면 합치지 않음)
    t = re.sub(r'(?m)^([ \t]*\[(?:STEP|CHECK) \d+\]) +$', r'\1', t)
    return t


# 2026-12-16 혜정 요청 — 전체 통일 규칙
#  링크 안내 줄: '👉 짧은 제목: 주소' 하나로 (▶ 🔗 📍 ※ 앞머리, [제목](주소) 표기, 콜론 없는 줄 모두)
def link_line(t):
    U = r'(\u0000\d+\u0000)'
    t = re.sub(r'(?m)^[ \t]*(?:[▶🔗📍※👉]\uFE0F?[ \t]*|[·\-][ \t]+)?\[([^\]\n]+)\]\(' + U + r'\)[ \t]*$', r'👉 \1: \2', t)
    t = re.sub(r'(?m)^[ \t]*(?:[▶🔗📍※👉]\uFE0F?[ \t]*|[·\-][ \t]+)?(?!👉)([^\s\u0000:][^\n\u0000:]{1,40}?)[ \t]*(?::[ \t]*|[ \t]+)' + U + r'[ \t]*$', r'👉 \1: \2', t)
    return t
#  추천 대상 목록: '이런 분들께 … 추천드립니다' 아래 줄은 '· ' 글머리, 상태 표현은 간결하게(뻐근하신 분 → 뻐근한 분)
REC_PLAIN = {'뻐근하신': '뻐근한', '찌릿하신': '찌릿한', '불편하신': '불편한', '피곤하신': '피곤한', '힘드신': '힘든',
             '저리신': '저린', '약해지신': '약해진', '무거우신': '무거운', '지치신': '지친', '뭉치신': '뭉친'}
def rec_list(t):
    lines = t.split('\n'); out = []; i = 0
    while i < len(lines):
        l = lines[i]; out.append(l); i += 1
        if not re.search(r'(이런|다음과 같은) 분(들)?(께|에게)', l): continue
        out[-1] = l.replace('추천드립니다', '추천합니다')
        while i < len(lines) and lines[i].strip() and re.search(r'(분|직장인|학생|수험생|사무직|종사자|운동인|중장년층|직업군|사람들?|청소년\))[.]?$', lines[i]):
            item = re.sub(r'^[ \t]*(?:[·\-•][ \t]*)?', '', lines[i])
            for k, v in REC_PLAIN.items(): item = re.sub(k + r'(?= 분)', v, item)
            out.append('· ' + item); i += 1
    return '\n'.join(out)

# 나열 항목 글머리표 (2026-12-11 윤선님 의견): '항목: 값' 줄이 2줄 이상 이어지면 앞에 '· '
LIST_LINE = re.compile(r'^(?![ \t]*(?:[·\-•※*|]|\[|[①-⑳]|\(|[\U0001F000-\U0001FAFF\u2600-\u27BF]))[ \t]*[^\s:：][^:：\n]{0,17}[:：][ \t]*\S')
def list_bullets(t):
    lines = t.split('\n'); out = []; i = 0
    while i < len(lines):
        j = i
        while j < len(lines) and LIST_LINE.match(lines[j]) and not re.match(r'^\s*https?:', lines[j]): j += 1
        if j - i >= 2:
            if out and out[-1].strip(): out.append('')              # 목록 앞 문단 띄움
            out += ['· ' + l.lstrip() for l in lines[i:j]]; i = j
            if i < len(lines) and lines[i].strip(): out.append('')   # 목록 뒤 문단 띄움
        else:
            out.append(lines[i]); i += 1
    return '\n'.join(out)

# ※·* 보충 줄 (2026-12-16): 기호가 이미 '보충'을 뜻하므로 줄 전체를 감싼 괄호는 뺌
#  '(※ 완충 후 …)' → '※ 완충 후 …' / '(*어댑터 별도 구매)' → '* 어댑터 별도 구매' / 기호 뒤 한 칸
#  기호 없는 괄호 줄('(왕복 배송비 제외)')은 앞 줄 보충이라 그대로 둠
def note_paren(t):
    def strip(m):
        inner = m.group(3)
        return m.group(0) if inner.count('(') != inner.count(')') else f'{m.group(1)}{m.group(2)} {inner}'
    t = re.sub(r'(?m)^([ \t]*)\([ \t]*([※*])[ \t]*(.*?)[ \t]*\)[ \t]*$', strip, t)
    return re.sub(r'(?m)^([ \t]*)([※*])(?=[가-힣])', r'\1\2 ', t)   # '*TIP' 같은 라벨은 건드리지 않음

# 문장 중간 줄바꿈 (2026-12-16): 쉼표로 끝난 줄 다음에 문장이 이어지면 한 줄로 합침
#  '…약 2.5~3시간이며,⏎하루 1회 …' → '…약 2.5~3시간이며, 하루 1회 …'
#  다음 줄이 글머리·기호·번호·라벨·이모지·표로 시작하면 합치지 않음
NO_JOIN = re.compile(r'[ \t]*(?:[·\-•※*①-⑳|\[(\u0000]|\d+[.)]|[\U0001F000-\U0001FAFF☀-➿⬀-⯿])')
#  예외: 합친 줄이 본문 폭(LINE_PX)을 넘으면 원래 줄바꿈 유지 — 어차피 화면에서 꺾이므로 쉼표에서 꺾는 게 읽기 좋음
# 본문 폭 (2026-12-16 실측): 카드 본문 880px · 키포인트 870px, Pretendard 15px 기준 글자 폭(px)
LINE_PX = 870
def px(s):
    t = 0
    for ch in s:
        o = ord(ch)
        if 0xAC00 <= o <= 0xD7A3 or 0x3130 <= o <= 0x318F or 0x2460 <= o <= 0x2473 or ch == '※': t += 12.81
        elif ch == ' ': t += 3.61
        elif ch.isdigit(): t += 8.79
        elif 'a' <= ch <= 'z': t += 7.43
        elif 'A' <= ch <= 'Z': t += 9.46
        elif o >= 0x1F000 or 0x2600 <= o <= 0x27BF: t += 20.45
        else: t += 5.0
    return t

def join_wrapped(t):
    out = []
    for l in t.split('\n'):
        if out and l.strip() and re.search(r'[가-힣A-Za-z0-9)],$', out[-1]) and not out[-1].lstrip().startswith('|') and not NO_JOIN.match(l) \
                and px(out[-1] + ' ' + l.strip()) <= LINE_PX:
            out[-1] += ' ' + l.strip()
        else:
            out.append(l)
    return '\n'.join(out)

# 긴 문장 쉼표 줄갈이 (2026-12-16): 본문 폭을 넘는 일반 문장 줄은 연결어미 뒤 쉼표에서 꺾음
#  · 앞부분이 폭 안에 들어가는 마지막 쉼표, 단 앞부분이 폭의 30% 이상일 때만 (짧은 토막 방지)
#  · '땀, 분비물'처럼 단어 나열 쉼표·괄호 안 쉼표에서는 꺾지 않음
#  · 글머리·※·*·번호·라벨·표 줄은 꺾지 않음 (다음 줄이 기호를 잃음)
# 연결어미·부사격으로 끝난 말 뒤 쉼표만 (명사 나열 '온도, 습도' '무게, 크기' '설명서, 보증서'는 제외)
CLAUSE_END = re.compile(r'(?:며|고|나|만|데|여|어|아|해|돼|되|니|로|후|뒤|시|때|경우|듯|[어아해여면니워와져러려겨돼셔에]서|(?<![측정후전단표양평이화])면)$')
def split_long(t):
    out = []
    for line in t.split('\n'):
        while px(line) > LINE_PX and not re.match(r'[ \t]*(?:[·\-•※*①-⑳|\[(\u0000]|\d+[.)]|[\U0001F000-\U0001FAFF☀-➿])', line):
            depth, cand, total = 0, [], px(line)
            for i, ch in enumerate(line):
                depth += ch in '([{'; depth -= ch in ')]}'
                if ch == ',' and depth == 0 and line[i + 1:i + 2] == ' ' and CLAUSE_END.search(line[:i]):
                    head = px(line[:i + 1])
                    if head > LINE_PX: break
                    if head >= LINE_PX * 0.3: cand.append((i, head))
            if not cand: break
            fit = [c for c in cand if total - c[1] <= LINE_PX]   # 두 줄로 끝나면 길이가 가장 고른 쉼표, 아니면 폭 안 마지막 쉼표
            cut = min(fit, key=lambda c: abs(total / 2 - c[1]))[0] if fit else cand[-1][0]
            out.append(line[:cut + 1]); line = line[cut + 2:]
        out.append(line)
    return '\n'.join(out)

# 목록에서 떨어진 문장 복구 (2026-12-16): 같은 글머리 항목 사이에 낀 맨 문장은 앞 항목의 둘째 문장
#  '· 충격… 주의해주세요.⏎⏎화기에 가까이하지 마세요.⏎⏎· 젖은 손…' → '· 충격… 주의해주세요. 화기에 가까이하지 마세요.⏎· 젖은 손…'
#  소제목('무게:', '● 배터리 잔량 표시')처럼 문장부호로 끝나지 않는 줄은 그대로
BULLET = re.compile(r'^([ \t]*)([·•]|-)\s')
def rejoin_bullet(t):
    L = t.split('\n')
    nb = [i for i, l in enumerate(L) if l.strip()]
    drop = set()
    for k in range(1, len(nb) - 1):
        p, c, x = nb[k - 1], nb[k], nb[k + 1]
        mp, mx = BULLET.match(L[p]), BULLET.match(L[x])
        if p in drop or not (mp and mx) or mp.group(2) != mx.group(2) or BULLET.match(L[c]): continue
        if NO_JOIN.match(L[c]) or re.match(r'\s*[→=]', L[c]) or not re.search(r'[.?!]\s*(?:[\U0001F000-\U0001FAFF]|:\))?\s*$', L[c]) or not re.search(r'[.?!]\s*$', L[p]): continue
        L[p] = L[p].rstrip() + ' ' + L[c].strip(); drop.update(range(p + 1, x))
    return '\n'.join(l for i, l in enumerate(L) if i not in drop)

# 문단 띄움 (2026-12-11 가영님 의견): ※ 안내 줄 묶음과 · 목록 묶음 앞뒤에 빈 줄
#  예외 (2026-12-16): 앞 문장 바로 밑 ※·* 한 줄은 그 문장의 보충이라 붙여 둠
INTRO = re.compile(r'[:：]\s*$|(?:이런|다음과 같은) 분|(?:다음|아래)과 같습니다\.?\s*$|^\s*\[(?:STEP|CHECK) \d+\][^.?!\n]*$|^\s*(?:[\U0001F000-\U0001FAFF\u2600-\u27BF]\uFE0F?|[①-⑳])\s*[^.?!\n]{1,28}$')
def block_spacing(t):
    lines = t.split('\n'); out = []
    # '* ' 줄은 ※ 밑 각주이기도 하고 목록 글머리이기도 해서 띄움 기준에서 뺌
    kind = lambda l: 'star' if re.match(r'^\s*\*\s', l) else 'note' if re.match(r'^\s*(※|\(\*)', l) else ('list' if re.match(r'^\s*[·\-•]\s', l) else ('blank' if not l.strip() else 'text'))
    for idx, l in enumerate(lines):
        k = kind(l)
        if k == 'list' and out and not out[-1].strip():   # 목록은 소개 줄(…: / 소제목 / 이런 분들께…)에 붙임
            j = len(out)
            while j and not out[j - 1].strip(): j -= 1
            if j and INTRO.search(out[j - 1]): del out[j:]
        single_note = k == 'note' and (idx + 1 == len(lines) or kind(lines[idx + 1]) != 'note')
        if out and k in ('note', 'list') and kind(out[-1]) == 'text' and not single_note and not (k == 'list' and INTRO.search(out[-1])): out.append('')
        if out and k == 'text' and kind(out[-1]) in ('note', 'list'): out.append('')
        out.append(l)
    return '\n'.join(out)

def rules_for(field):
    """(이름, 함수) 목록. field: kp/usage/q/a/appendix"""
    R = []
    def sub(name, pat, rep, flags=0):
        R.append((name, lambda t, p=pat, r=rep, f=flags: re.sub(p, r, t, flags=f)))
    # R8 오탈자 / R10 표기
    for k, v in TYPOS.items(): sub('오탈자', re.escape(k), v)
    for k, v in TERMS.items(): sub('표기 규칙', re.escape(k), v)
    for pat, rep in TERMS_RE: sub('표기 규칙', pat, rep)
    for pat, rep in SYMBOL_RE: sub('기호 통일', pat, rep)
    def pair(t):
        for new, old in PAIR_NAMES:
            t = re.sub(re.escape(new) + r'\s*\(\s*(?:구\s*)?' + old + r'\s*\)', new, t)   # 새이름(옛이름) → 새이름
            t = re.sub(old + r'\s*\(\s*' + re.escape(new) + r'\s*\)', new, t)            # 옛이름(새이름) → 새이름
            if re.search(old, t) and not re.search(re.escape(new) + r'(?!\s?(?:플러스|프로))', t):
                t = re.sub(old, new, t)                                                    # 옛 이름만 단독으로 쓴 글 → 새 이름
        return t
    R.append(('표기 규칙(옛 제품명 정리)', pair))
    # R6 제품명 표기 (긴 것부터)
    for k in sorted(PRODUCT_ALIASES, key=len, reverse=True):
        sub('제품명 표기', re.escape(k) + r'(?![A-Za-z0-9+])(?!(?![은는이가을를의와과도로으에만께랑요까처보])[가-힣])' if k[-1].isalnum() else re.escape(k), PRODUCT_ALIASES[k])
    sub('제품명 표기', r'([가-힣])(V\d\+?)(?=[\s가-힣.,)!?]|$)', r'\1 \2')
    # R7 영문·숫자 뒤 조사
    def josa(t):
        def fix(m):
            word, d, plus, j = m.group(0), m.group(1), m.group(2), m.group(3)
            has = (d in JONGSEONG_DIGIT) and not plus
            pairs = {'은': '는', '이': '가', '을': '를', '과': '와', '으로': '로', '이에요': '예요'}
            inv = {v: k for k, v in pairs.items()}
            want = j
            if has and j in inv: want = inv[j]
            if not has and j in pairs: want = pairs[j]
            if d == '8' and not plus and j == '으로': want = '로'  # 팔로
            return word[:-len(j)] + want
        return re.sub(r'V(\d)(\+?)(은|는|이에요|예요|이|가|을|를|과|와|으로|로)(?![가-힣])', fix, t)
    sub('조사 받침', r'(V\d\+?) (은|는|이|가|을|를|과|와|의|로|으로)(?=\s)', r'\1\2')  # 'V1 와' 처럼 띄운 조사 붙임
    R.append(('조사 받침', josa))
    # 2026-12-16 통일 규칙: 이모티콘 :) 삭제, 경고는 ⚠️ 하나, 줄머리 글머리표는 ·(하위 항목은 들여쓴 -), 쉼표 뒤 한 칸, 되/돼
    sub('기호 통일(:) 삭제)', r'[ \t]*:\)', '')
    sub('기호 통일(경고 ⚠️)', r'🚨\uFE0F?[ \t]*', '⚠️ ')
    if field != 'q':
        sub('기호 통일(글머리표 ·)', r'(?m)^-[ \t]+(?=\S)', '· ')
        sub('기호 통일(하위 글머리 -)', r'(?m)^--[ \t]+(?=\S)', '  - ')
        R.append(('링크 안내 👉 제목: 주소', link_line))
        R.append(('추천 대상 목록', rec_list))
    sub('띄어쓰기(쉼표 뒤)', r'(?<=[가-힣A-Za-z)]),(?=[가-힣A-Za-z(])', ', ')
    sub('오탈자(되/돼)', r'되요(?=[.?!~\s]|$)', '돼요')
    sub('오탈자(되/돼)', r'돼죠', '되죠')
    sub('오탈자(되/돼)', r'됬', '됐')
    sub('띄어쓰기(안 되다)', r'(?<![가-힣])안되(?=[는나니고서어요지면며죠])', '안 되')
    sub('띄어쓰기(어떻게 되다)', r'어떻게(?=되|돼)', '어떻게 ')
    # 의존명사·보조용언 띄어쓰기 (2026-12-17, 질문 다른 표현까지 검사하며 추가)
    rieul = lambda c: '가' <= c <= '힣' and (ord(c) - 0xAC00) % 28 == 8
    R.append(('띄어쓰기(ㄹ 수 있다)', lambda t: re.sub(r'([가-힣])수 ?(있|없)', lambda m: m.group(1) + ' 수 ' + m.group(2) if rieul(m.group(1)) else m.group(0), t)))
    sub('띄어쓰기(의존명사 것)', r'(?<=[가-힣][는은던])(거|건|게|걸)(?=[\s?.!,]|요|$)', r' \1')
    sub('띄어쓰기(보조용언 싶다)', r'(?<=[가-힣]고)(싶)', r' \1')
    sub('띄어쓰기(단위 명사)', r'(?<![가-힣])(?<!다시 )(몇|한|두|세|네)(개|번|가지|분|시간|달)(?=[\s?.!,이인을를은는도만에씩]|$)', r'\1 \2')
    sub('띄어쓰기(어느 쪽)', r'어느(쪽|정도|것|게)', r'어느 \1')
    sub('오탈자(뭐예요)', r'뭐에요', '뭐예요')
    # R1 보조용언 붙여쓰기
    sub('붙여쓰기(보조용언)', BOJO + ' ' + BOJO_NEXT, r'\1\2')
    # R2 문장부호 뒤 이모지 띄움
    sub('띄어쓰기(이모지)', r'([.?!])(' + EMOJI + ')', r'\1 \2')
    # R4 쉼표·마침표 앞 공백
    sub('띄어쓰기(문장부호)', r'(?<=\S) +([,.])(?=\s|$)', r'\1', re.M)
    sub('띄어쓰기(괄호 안쪽)', r'\( +| +\)', lambda m: m.group(0).strip())
    # R5 중복 공백 / 줄 끝 공백
    sub('띄어쓰기(중복 공백)', r'(?<=\S) {2,}(?=\S)', ' ')
    sub('띄어쓰기(줄 끝 공백)', r'[ \t]+$', '', re.M)
    sub('띄어쓰기(줄 앞 공백)', r'^ (?=[^\s·\-└•※▶①-⑳])', '', re.M)  # 들여쓰기(2칸 이상·글머리)는 유지
    # R11 문장 단위 줄바꿈 (본문만: 키포인트·사용법·답변·부록) — 2026-12-11 혜정 요청
    #  한글 뒤 . ? ! 로 끝나고 띄어쓰기 후 다음 문장이 이어지면 줄을 바꿈
    #  괄호 안, 문장부호 뒤 이모지·':)' 앞, 숫자 소수점(2.5 등)은 건드리지 않음
    if field in ('kp', 'usage', 'a', 'appendix'):
        R.append(('※·* 보충 줄 괄호', note_paren))
        R.append(('문장 중간 줄바꿈 합침', join_wrapped))
        R.append(('목록에서 떨어진 문장 복구', rejoin_bullet))
        R.append(('문장 줄바꿈', split_sentences))
        R.append(('긴 문장 쉼표 줄갈이', split_long))
    # R12 문장 끝 마침표 (본문·질문) / R13 ■ 소제목 → 주제 이모지
    if field in ('kp', 'usage', 'a', 'appendix', 'q'):
        R.append(('문장 끝 마침표', end_period))
    R.append(('기호 통일(■ 소제목)', heading_marker))
    if field != 'q':
        R.append(('단계·확인 라벨 표기', step_label))
        R.append(('나열 항목 글머리표', list_bullets))
        if field == 'a':
            R.append(('문단 띄움', block_spacing))
    # R9 같은 구절 연속 반복
    R.append(('중복 구절', lambda t: '\n'.join(l if l.lstrip().startswith('|') else re.sub(r'((?:[^\s]+\s+){2,6}?[^\s]+)\s+\1(?=\s|$)', r'\1', l) for l in t.split('\n'))))   # 표 줄은 같은 값이 이웃 칸에 올 수 있어 제외
    return R

# 자동 수정하지 않고 '확인 필요'로만 표시하는 규칙
CHECKS = [
    ('가운뎃점 앞뒤 띄움', re.compile(r'(?<=[^\s])( · | ·|· )(?=\S)')),
    ('내부 부서·채널 노출(외부 공개 전 정리)', re.compile(r'슬랙|ask_|어드민|상품팀|상품 ?채널|마케팅팀|물류팀|SCM|경영지원|품질팀')),
    ('"안심하고" 문맥(불량 아님 설명일 때만 허용)', lambda t: any('안심하고' in x and not re.search(r'불량|정상|이상이 아니|이상 아니|자연스러운|현상|검수|이염', x)
                                                         for x in re.split(r'(?<=[.!?])\s+|\n', t))),   # 단어 나열이면 붙임, 구절 구분이면 ' / ' 권장
    # 발편한케어 제품명(2026-12-22): 고객 문구는 데일리/프로. 상자 인쇄 표기 안내·V1/V2 구분 질문만 예외
    ('발편한케어 V1·V2 본문 노출(데일리/프로로)', lambda t: any(re.search(r'발편한케어 ?V[12]', x) and not re.search(r"'발편한케어 V[12]'|V1, V2 구분|V1인지 V2인지", x)
                                                        for x in t.split('\n'))),
]
URL = re.compile(r'https?://[^\s)]+')   # 닫는 괄호는 주소에서 뺌([제목](주소)·(주소) 표기)
def lint(text, field):
    if not text: return text, []
    # URL 보호
    urls = URL.findall(text); keep = text
    for i, u in enumerate(urls): keep = keep.replace(u, f'\u0000{i}\u0000', 1)
    hits = []
    for _ in range(3):   # 규칙끼리 맞물리는 경우가 있어 변화가 없을 때까지 반복
        changed = False
        for name, fn in rules_for(field):
            new = fn(keep)
            if new != keep: hits.append(name); keep = new; changed = True
        if not changed: break
    for name, rx in CHECKS:
        if (rx(keep) if callable(rx) else rx.search(keep)): hits.append('확인 필요: ' + name)
    for i, u in enumerate(urls): keep = keep.replace(f'\u0000{i}\u0000', u, 1)
    return keep, hits

# ───────── FAQ 질문 정리 (구조 규칙) ─────────
# Q1 같은 질문의 여러 표현이 '/'로 붙어 있으면 나눔 — 문장이 끝나는 자리(?·요·까·다 등) 뒤의 '/'만 나눔. '유선/무선' 같은 단어 나열은 그대로
SPLIT = re.compile(r'(?<=[?？.!요까다죠])\s*/\s*')
def split_variants(q):
    return [x.strip() for x in SPLIT.split(q) if x.strip()]

def fill_version(q, pname):
    """버전 있는 제품(…V1 등) 페이지에서 질문에 버전이 빠진 제품명을 채움"""
    m = re.match(r'^(.*?) (V\d\+?)$', pname)
    if not m: return q
    base, ver = m.groups()
    return re.sub(re.escape(base) + r'(?! ?V\d)', base + ' ' + ver, q)

def normalize_faq(f, pname):
    """노출 질문 1개 + 나머지 표현(aka). 노출 질문은 제품명이 온전히 들어간 문장 우선"""
    before = (f['q'], list(f.get('aka', [])))
    variants = split_variants(f['q']) + [v for a in f.get('aka', []) for v in split_variants(a)]
    key = lambda v: re.sub(r'[\s?.!]', '', v)
    seen = []; keys = set()
    for v in variants:
        k = key(fill_version(v, pname) if pname else v)
        if k not in keys: keys.add(k); seen.append(v)
    FRAGMENT = re.compile(r'(은요|는요)\??$')   # '배터리 사용기간은요' 같은 조각 질문
    def score(i_v):
        i, v = i_v; vv = fill_version(v, pname) if pname else v
        return (1 if pname and pname.replace(' ', '') in vv.replace(' ', '') else 0,   # 제품명이 온전히 들어간 문장 우선 (띄어쓰기 무시)
                0 if (FRAGMENT.search(vv) or len(vv) < 8) else 1,  # 조각 질문은 뒤로
                -i)                                              # 나머지는 원래 첫 질문 유지
    primary = max(enumerate(seen), key=score)[1] if seen else f['q']
    rest = [v for v in seen if v != primary]
    q = fill_version(primary, pname) if pname else primary
    q = re.sub(r'\s*/\s*', '/', q) if not re.search(r'\d\s*/\s*\d', q) else q   # 단어 나열 슬래시는 붙임
    if re.search(r'(나요|까요|은요|는요|가요|죠|니까|을까|ㄹ까)$', q): q += '?'   # 의문형인데 물음표 빠진 경우만
    f['q'] = q
    if rest: f['aka'] = rest
    elif 'aka' in f: del f['aka']
    return (f['q'], list(f.get('aka', []))) != before

def walk(G):
    """(위치, 필드종류, dict, key) 를 순회"""
    for ap in G.get('appendix', []):
        for s in ap.get('sections', []): yield (f"부록 › {ap['title']} › {s.get('brand','')} › {s['title']}", 'appendix', s, 'body')
    for f in G.get('common', {}).get('faq', []):
        yield ('전 브랜드 공통 FAQ', 'q', f, 'q'); yield ('전 브랜드 공통 FAQ', 'a', f, 'a')
    for b in G['brands']:
        for f in b.get('commonFaq', []):
            yield (f"{b['name']} 공통 FAQ", 'q', f, 'q'); yield (f"{b['name']} 공통 FAQ", 'a', f, 'a')
        for c in b['cats']:
            for p in c['products']:
                w = f"{b['name']} › {p['name']}"
                if p.get('kp'): yield (w + ' › 키포인트', 'kp', p, 'kp')
                for u in p.get('usage', []): yield (w + f" › 사용법 '{u['title']}'", 'usage', u, 'body')
                for f in p.get('faq', []):
                    yield (w + ' › FAQ', 'q', f, 'q'); yield (w + ' › FAQ', 'a', f, 'a')

def mark(old, new):
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False); o = []; n = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        a, b = html.escape(old[i1:i2]), html.escape(new[j1:j2])
        if op == 'equal': o.append(a); n.append(b)
        else:
            if a: o.append(f'<del>{a.replace(" ", "␣") if not a.strip() else a}</del>')
            if b: n.append(f'<ins>{b.replace(" ", "␣") if not b.strip() else b}</ins>')
    return ''.join(o), ''.join(n)

def html_report(changes, counts):
    label = {'q': '질문', 'a': '답변', 'kp': '키포인트', 'usage': '사용법', 'appendix': '부록'}
    rows = []
    for where, field, obj, key, old, new, hits in changes:
        o, n = mark(old, new)
        q = f"<div class='q'>{html.escape(obj.get('q',''))}</div>" if field == 'a' else ''
        tags = ''.join(f"<span class='tag{' chk' if h.startswith('확인') else ''}'>{html.escape(h)}</span>" for h in dict.fromkeys(hits))
        rows.append(f"<section data-rules='{html.escape(' '.join(hits))}'><h3>{html.escape(where)} <small>{label[field]}</small></h3>{q}<div>{tags}</div><div class='g'><div><b>Before</b><pre>{o}</pre></div><div><b>After</b><pre>{n}</pre></div></div></section>")
    filt = ''.join(f"<button onclick=\"f('{html.escape(k)}')\">{html.escape(k)} {v}</button>" for k, v in sorted(counts.items(), key=lambda x: -x[1]))
    return f'''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>문구 검수 리포트</title>
<style>body{{font-family:'Pretendard','Malgun Gothic',sans-serif;margin:24px;color:#0d253d;font-size:13px}}h1{{font-size:20px}}
section{{border:1px solid #e3e8ee;border-radius:10px;padding:12px 14px;margin:10px 0}}h3{{font-size:14px;margin:0 0 6px}}h3 small{{color:#64748d;font-weight:500}}
.q{{color:#234A86;font-weight:700;margin-bottom:4px}}.g{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}pre{{white-space:pre-wrap;background:#fafbfd;border:1px solid #eef1f5;border-radius:8px;padding:8px;margin:4px 0 0;font-family:inherit}}
del{{background:#ffd9d9;text-decoration:line-through}}ins{{background:#c9f2d5;text-decoration:none}}.tag{{display:inline-block;font-size:11px;background:#eef4fb;color:#234A86;border-radius:99px;padding:1px 8px;margin:0 4px 6px 0}}.tag.chk{{background:#fff3e0;color:#b45309}}
button{{border:1px solid #c7daf2;background:#fff;border-radius:99px;padding:3px 10px;margin:2px;cursor:pointer;font-size:12px}}</style>
<h1>문구 검수 리포트 · 변경 대상 {len(changes)}건</h1><p>빨간 취소선 = 빠지는 부분, 초록 = 바뀌는 부분, ␣ = 띄어쓰기. 주황 태그(확인 필요)는 자동 수정하지 않고 표시만 함.</p>
<div><button onclick="f('')">전체</button>{filt}</div>{''.join(rows)}
<script>function f(r){{document.querySelectorAll('section').forEach(s=>s.style.display=!r||s.dataset.rules.includes(r)?'':'none')}}</script></html>'''

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--report'); ap.add_argument('--fix')
    a = ap.parse_args()
    G = json.load(open(a.src, encoding='utf8'))
    changes = []; counts = {}
    # FAQ 질문 정리 먼저
    def faqs():
        for f in G.get('common', {}).get('faq', []): yield '전 브랜드 공통 FAQ', None, f
        for b in G['brands']:
            for f in b.get('commonFaq', []): yield f"{b['name']} 공통 FAQ", None, f
            for c in b['cats']:
                for p in c['products']:
                    for f in p.get('faq', []): yield f"{b['name']} › {p['name']} › FAQ", p['name'], f
    for where, pname, f in faqs():
        old = f['q'] + ('\n(다른 표현) ' + ' | '.join(f['aka']) if f.get('aka') else '')
        tgt = f if a.fix else json.loads(json.dumps(f))
        if normalize_faq(tgt, pname):
            new = tgt['q'] + ('\n(다른 표현) ' + ' | '.join(tgt['aka']) if tgt.get('aka') else '')
            changes.append((where, 'q', tgt, 'q', old, new, ['질문 정리(노출 질문·버전·슬래시)']))
            counts['질문 정리(노출 질문·버전·슬래시)'] = counts.get('질문 정리(노출 질문·버전·슬래시)', 0) + 1
    for where, _, f in faqs():
        for i, v in enumerate(f.get('aka', [])):
            nv, hits = lint(v, 'q')
            if hits:
                changes.append((where, 'q', f['aka'], i, v, nv, hits))
                for h in set(hits): counts[h] = counts.get(h, 0) + 1
                if a.fix: f['aka'][i] = nv
    for where, field, obj, key in walk(G):
        new, hits = lint(obj[key], field)
        if hits:
            changes.append((where, field, obj, key, obj[key], new, hits))
            for h in set(hits): counts[h] = counts.get(h, 0) + 1
            if a.fix: obj[key] = new
    print('변경 대상', len(changes), '건'); [print(' ', k, v) for k, v in sorted(counts.items(), key=lambda x: -x[1])]
    if a.report and a.report.endswith('.html'):
        open(a.report, 'w', encoding='utf8').write(html_report(changes, counts))
    elif a.report:
        L = ['# 문구 검수 리포트', '', f'변경 대상 {len(changes)}건', '', '| 규칙 | 건수 |', '|---|---|'] + [f'| {k} | {v} |' for k, v in sorted(counts.items(), key=lambda x: -x[1])] + ['']
        for where, field, obj, key, old, new, hits in changes:
            label = {'q': '질문', 'a': '답변', 'kp': '키포인트', 'usage': '사용법', 'appendix': '부록'}[field]
            qtitle = f" — {obj.get('q','')}" if field == 'a' else ''
            L += [f'## {where} ({label}){qtitle}', f"적용 규칙: {', '.join(dict.fromkeys(hits))}", '', '**Before**', '```', old, '```', '**After**', '```', new, '```', '']
        open(a.report, 'w', encoding='utf8').write('\n'.join(L))
    if a.fix: json.dump(G, open(a.fix, 'w', encoding='utf8'), ensure_ascii=False)

if __name__ == '__main__': main()
