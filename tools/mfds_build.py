"""식약처 자료(제품 목록·허가사항·DUR)를 두 약국이(클로드 약국이 index.html, 새 약국이 board/index.html)에 넣을 자료로 바꿉니다.

식약처 자료는 사용자 컴퓨터(한국)에서 tools/mfds_local_request.md대로 받아 GitHub `mfds-data` 가지의
data/mfds/에 올린 것입니다(이 작업 환경은 해외라 의약품안전나라가 접속을 끊음).

쓰는 법:
  git fetch origin mfds-data
  mkdir -p /tmp/mfds && git archive origin/mfds-data data/mfds | tar -x -C /tmp/mfds
  python3 tools/mfds_build.py /tmp/mfds/data/mfds

두 파일의 `/* @@mfds-begin` 줄부터 `/* @@mfds-end */` 줄까지를 새로 만든 같은 자료로 바꿉니다.
그 구간은 직접 고치지 말고 이 도구로 다시 만듭니다. 처음(2026-11-29)에는 클로드 약국이에만 넣었고,
2026-12-01 사용자 요청("넣어줘")으로 새 약국이에도 넣었습니다. 두 약국이는 코드를 함께 쓰지 않으므로
자료를 읽어 쓰는 코드는 각 파일에 따로 있습니다.

만드는 것:
  MFDS_LABEL  성분 id → [품목기준코드, 제품명, 업체명, 허가사항 변경일, 효능효과 원문, 비고]  (대표 품목)
  MFDS_DUR    성분 id → {p: 임부금기 [[등급, 사유]], o: 노인주의, a: 노인 나이 금기 [[나이, 사유]],
                         d: 용량주의 문장, t: 투여기간주의 문장, g: 효능군중복 ["효능군|번호"]}
  MFDS_PAIR   DUR 병용금기 [성분 id, 성분 id, 사유]  (두 쪽 모두 단일 성분인 줄, 두 성분 모두 약국이가 아는 것)
  MFDS_NAMES  "성분id+성분id" → "제품명 제품명 …"  (식약처 품목명에서 제형·함량을 뗀 이름.
              주성분이 모두 약국이가 아는 성분인 품목만. 성분명이 이미 다 들어 있는 이름은 뺌)
성분 id는 tools/mfds_targets.json의 id(영문 성분명, 띄어쓰기는 _)입니다.
"""
import glob
import html
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = [os.path.join(ROOT, "index.html"), os.path.join(ROOT, "board", "index.html")]
TARGETS = os.path.join(ROOT, "tools", "mfds_targets.json")
# 식약처 낱알식별 목록(tools/mfds_photos.py가 만든 것): [품목명, 품목기준코드, 사진]. 품목명 괄호의 성분으로 국내 제품명을 보탬(2026-12-17)
PHOTOS = os.path.join(ROOT, "docs", "mfds-pill-photos.json")
# 품목명 괄호 가운데 성분이 아닌 것
NOT_ING = re.compile(r"^(수출명|수출용|군납명|내수용|수입|구\s*:|舊)")
# 성분명 뒤에 붙는 염·수화물 표기(이것만 남으면 그 성분으로 봄)
SALT = re.compile(r"(?:(?:염산|황산|인산|질산|아세트산|초산|말레산|푸마르산|베실산|메실산|타르타르산|주석산|시트르산|숙신산|브롬화수소산|"
                  r"살리실산|옥살산|락트산|글루콘산|토실산|에실산|파모산|스테아르산)염|나트륨|칼륨|칼슘|마그네슘|아연|무수물|[\d.]*수화물|"
                  r"브롬화물|염화물|요오드화물|메독소밀|실렉세틸|트로메타민|농축물|분말형|분말|에스테르|[\d.,]+)*")
BEGIN, END = "/* @@mfds-begin", "/* @@mfds-end */"

# 제품명 끝의 제형(긴 것부터)
FORM = re.compile(r"(서방정|장용정|필름코팅정|구강붕해정|츄어블정|발포정|분산정|서방캡슐|장용캡슐|연질캡슐|경질캡슐|캡슐|캅셀|건조시럽|시럽|"
                  r"현탁액|현탁|내용액|액|세립|과립|산|정|주사|주|패취|패치|크림|연고|겔|좌제|좌|점안액|흡입|분말|필름|트로키)$")
UNIT = re.compile(r"[\d.,/~·\-]+(밀리그램|밀리그람|마이크로그램|그램|밀리리터|리터|mg|g|ml|%|퍼센트|단위|국제단위|iu|아이유|mcg|μg|밀리|정).*$", re.I)
# 약 이름 줄에 흔히 같이 적는 말: 제품명 줄기로 쓰지 않음
STOP = set("아침 점심 저녁 취침 자기전 하루 매일 식후 식전 필요시 정신 내과 외과 신경 비뇨 피부 안과 치과 병원 의원 약국 센터 반알 한알 두알 "
           "비타민 칼슘 철분 마그네슘 유산균 영양제 소화제 감기약 진통제 수면제".split())


def single(s):
    """DUR 파일의 성분 칸이 한 성분인지: 괄호를 떼고 쉼표·+·/로 나눈 조각이 하나뿐"""
    s = re.sub(r"\([^()]*\)", "", str(s or ""))
    return len([p for p in re.split(r"[,+/]", s) if p.strip()]) == 1


def clean(t):
    t = html.unescape(str(t or "")).replace("\r", "").replace("\xa0", " ")
    t = re.sub(r"[ \t]+\n", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def main(data):
    targets = json.load(open(TARGETS, encoding="utf-8"))["targets"]
    ids = [t["id"] for t in targets]
    alias = sorted(((a.lower(), t["id"]) for t in targets for a in t["k"]), key=lambda x: -len(x[0]))
    load = lambda sub: {json.load(open(f, encoding="utf-8"))["id"]: json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(data, sub, "*.json"))}
    products, labels, durs = load("products"), load("labels"), load("dur")
    summary = json.load(open(os.path.join(data, "summary.json"), encoding="utf-8"))

    # 우리말 성분명(약국이 표기 + 식약처 표기), 긴 것부터
    kon = {t["id"]: [k.lstrip("^") for k in t["ko"]] for t in targets}
    for i, p in products.items():
        kon[i] += [n for n in (p.get("mfdsName") or []) if n]
    ko_list = sorted(((n, i) for i in ids for n in kon[i] if n), key=lambda x: -len(x[0]))

    def ko_id(name):
        name = re.sub(r"^(희석한|희석된|희석|묽은)", "", re.sub(r"\s+", "", str(name)))
        for n, i in ko_list:
            if name.startswith(n):
                return i
        return None

    def en_id(s):
        s = re.sub(r"\([^()]*\)", " ", str(s).lower())
        s = re.sub(r"^\s*(dilute|diluted)\s+", "", s.strip())
        for a, i in alias:
            if s == a or s.startswith(a + " ") or s.startswith(a):
                return i
        return None

    # 1) 허가사항
    lab = {}
    for i in ids:
        l = labels.get(i)
        if not l or not l.get("efficacy"):
            continue
        name = re.split(r"\((?![^()]*수출)", l.get("name", ""))[0].strip() or l.get("name", "")
        lab[i] = [l["itemSeq"], name, l.get("company", ""), l.get("revised", ""), clean(l["efficacy"]), clean(l.get("note", ""))]

    # 2) DUR (한 성분짜리 줄만)
    dur, pairs = {}, defaultdict(list)
    for i in ids:
        d = durs.get(i)
        if not d:
            continue
        u = {}
        kn = [n for n in kon[i] if n]
        p = []
        for x in d.get("pregnancy", []):
            if single(x.get("ingredient")) and x.get("grade") and x["grade"] not in [g for g, _ in p]:
                p.append([str(x["grade"]), re.sub(r"\s+", " ", clean(x.get("reason", "")))])
        if p:
            u["p"] = p
        if any(single(x.get("ingredient")) for x in d.get("elderly", [])):
            u["o"] = 1
        a = []
        for x in d.get("age", []):
            m = re.match(r"^\s*(\d+세 이상)\s*:\s*(.*)$", clean(x.get("text", "")), re.S)
            if m and single(x.get("ingredient")) and m.group(2).strip():
                a.append([m.group(1), re.sub(r"\s+", " ", m.group(2).strip())])
        if a:
            u["a"] = a

        def own(text):
            """용량·기간 문장이 이 성분만의 것인지: 이름이 나오면 조각마다 이 성분, 이름이 없으면 다른 성분 이름도 없어야 함"""
            body = text.split(":", 1)[-1]
            if re.search(r"\([^)]*/[^)]*\)", body):
                return False
            parts = [x for x in body.split("/") if x.strip()]
            if any(n in body for n in kn):
                return all(any(n in x for n in kn) for x in parts)
            return not re.search(r"[가-힣]{3,}", re.sub(r"(최대|투여|기간|일|함유제제|적응증에 따라 상이)", "", body))

        for key, src in (("d", "dose"), ("t", "duration")):
            seen = []
            norm = lambda t: re.sub(r"[\s,]", "", re.sub(r"\([^()]*\)", "", t)).lower()  # 괄호 속 설명만 다른 같은 문장은 하나로
            for x in sorted(d.get(src, []), key=lambda x: len(str(x.get("text", "")))):
                t = re.sub(r"\s+", " ", clean(x.get("text", "")))
                if t and own(t) and norm(t) not in [norm(s) for s in seen]:
                    seen.append(t)
            if seen:
                u[key] = seen
        g = []
        for x in d.get("class_duplication", []):
            m = re.search(r"\d+", str(x.get("subgroup") or ""))
            v = str(x.get("group", "")).strip() + "|" + (m.group() if m else "")
            if x.get("group") and v not in g:
                g.append(v)
        if g:
            u["g"] = g
        if u:
            dur[i] = u
        for x in d.get("contraindicated_with", []):
            if not (single(x.get("self")) and single(x.get("ingredient"))):
                continue
            j = en_id(x.get("ingredient", ""))
            if j and j != i:
                r = re.sub(r"\s+", " ", clean(x.get("reason", ""))).strip()
                key = tuple(sorted((i, j)))
                if r and r not in pairs[key]:
                    pairs[key].append(r)
    pair = [[a, b, " / ".join(rs)[:300]] for (a, b), rs in sorted(pairs.items())]

    # 3) 국내 제품명
    def stem_of(name):
        """품목명에서 제형·함량을 뗀 줄기. 제형은 한 번만 떼고(두 번 떼면 발산정 → 발처럼 잘림, 2026-12-17) 주사액·확산정의 앞 조각만 더 뗌.
        하이픈은 이름 안에서만 둠(그리펜-에스)"""
        s = re.split(r"[(\[（]", name)[0]
        s = re.sub(r"\s+", "", s)
        s = UNIT.sub("", s)
        s = re.sub(r"[\d.,/~\-]+$", "", s)
        s = re.sub(r"(주사|확산)$", "", FORM.sub("", s)).lower()   # 두 조각 제형만 한 번 더(가스터주사액 → 가스터, 푸록틴확산정 → 푸록틴)
        if len(s) < 2 or s in STOP or not re.fullmatch(r"[가-힣a-z0-9]+(?:-[가-힣a-z0-9]+)*", s) or re.fullmatch(r"[a-z0-9]{1,2}", s):
            return None
        return s

    stems = defaultdict(Counter)
    for i in ids:
        for it in (products.get(i) or {}).get("items", []):
            got = [ko_id(x.get("name", "")) for x in it.get("ingredients", [])]
            if not got or None in got:
                continue  # 약국이가 모르는 주성분이 든 품목(종합비타민, 감기약 등)은 이름을 넣지 않음
            s = stem_of(it.get("name", ""))
            if s:
                stems[s][frozenset(got)] += 1

    # 3-2) 식약처 낱알식별 목록의 품목명: 괄호에 적힌 성분이 모두 약국이가 아는 성분(염·수화물 표기만 다름)인 품목.
    #      위 제품 목록은 성분마다 500개까지만 받아(메트포르민·암로디핀 등 11개 성분이 잘림) 빠진 품목을 채움. 위 목록에 있는 품목은 그 자료를 씀
    def ko_exact(part):
        p = re.sub(r"^(희석한|희석된|희석|묽은)", "", re.sub(r"\s+|\([^()]*\)", "", part))
        for n, i in ko_list:
            if p.startswith(n) and SALT.fullmatch(p[len(n):]):
                return i
        return None

    def outer_parens(name):
        out, depth, buf = [], 0, ""
        for ch in name:
            if ch == "(":
                depth += 1
                if depth > 1:
                    buf += ch
                continue
            if ch == ")" and depth:
                depth -= 1
                if depth:
                    buf += ch
                else:
                    out.append(buf.strip())
                    buf = ""
                continue
            if depth:
                buf += ch
        return out

    known_seq = {it.get("itemSeq") for i in ids for it in (products.get(i) or {}).get("items", [])}
    photo = json.load(open(PHOTOS, encoding="utf-8")) if os.path.exists(PHOTOS) else {"items": [], "asOf": ""}
    added = 0
    for row in photo["items"]:
        name, code = row[0], row[1]
        if code in known_seq:
            continue
        groups = [g for g in outer_parens(name) if g and not NOT_ING.match(g) and re.search(r"[가-힣]{2,}", g)]
        if not groups:
            continue
        parts = [x for x in re.split(r"[,+/·]", groups[0]) if x.strip()]
        got = [ko_exact(x) for x in parts]
        if not got or None in got:
            continue
        s = stem_of(name)
        if s:
            stems[s][frozenset(got)] += 1
            added += 1
    names = defaultdict(list)
    for s, c in stems.items():
        sets = list(c)
        common = frozenset.intersection(*sets) if len(sets) > 1 else sets[0]
        if not common:
            continue
        if all(any(n in s for n in kon[i]) for i in common):
            continue  # 성분명이 다 들어 있는 이름(예: 명문쿠에티아핀)은 성분명으로 알아봄
        names["+".join(sorted(common))].append(s)

    js = []
    put = lambda name, val: js.append("const " + name + " = " + json.dumps(val, ensure_ascii=False, separators=(",", ":")) + ";")
    js.append(BEGIN + ": tools/mfds_build.py가 식약처 자료(mfds-data 가지 data/mfds, " + summary.get("fetched", "") + " 받음)로 만든 부분. 직접 고치지 말고 도구로 다시 만듦 */")
    js.append('const MFDS_ASOF = "' + summary.get("fetched", "") + '";')
    js.append("/* 국내 허가사항(대표 품목): 성분 id → [품목기준코드, 제품명, 업체명, 허가사항 변경일, 효능효과 원문, 비고] */")
    put("MFDS_LABEL", lab)
    js.append("/* DUR(한국의약품안전관리원 공개 파일, 한 성분짜리 줄만): p 임부금기 [등급, 사유], o 노인주의, a 노인 나이 금기 [나이, 사유], d 용량주의, t 투여기간주의, g 효능군중복 \"효능군|번호\" */")
    put("MFDS_DUR", dur)
    js.append("/* DUR 병용금기: [성분 id, 성분 id, 사유] */")
    put("MFDS_PAIR", pair)
    js.append("/* 국내 제품명(식약처 품목명에서 제형·함량을 뗀 이름) → 성분 id. 주성분이 모두 약국이가 아는 성분인 품목만."
              " 식약처 낱알식별 목록(" + str(photo.get("asOf", "")) + ")의 품목명 괄호 성분으로 보탬 */")
    put("MFDS_NAMES", {k: " ".join(sorted(v)) for k, v in sorted(names.items())})
    js.append(END)
    block = "\n".join(js)

    pages = []
    for path in PAGES:
        page = open(path, encoding="utf-8").read()
        a, b = page.find(BEGIN), page.find(END)
        if a < 0 or b < 0 or b < a:
            sys.exit(os.path.relpath(path, ROOT) + "에 " + BEGIN + " ~ " + END + " 구간이 없습니다.")
        pages.append((path, page[:a] + block + page[b + len(END):]))
    for path, page in pages:   # 두 파일 모두 구간을 찾은 뒤에 씀
        open(path, "w", encoding="utf-8").write(page)
    n = sum(len(v) for v in names.values())
    print("허가사항 %d개, DUR %d개 성분, 병용금기 짝 %d개, 제품명 %d개(%d개 조합, 낱알식별 품목 %d개 보탬), 자료 %d KB" % (len(lab), len(dur), len(pair), n, len(names), added, len(block.encode()) // 1024))


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("쓰는 법: python3 tools/mfds_build.py <data/mfds 폴더>")
    main(sys.argv[1])
