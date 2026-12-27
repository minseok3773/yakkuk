"""Build the pill photo index (docs/mfds-pill-photos.json) used by both 약국이 pages.

1) snapshot  식약처 낱알식별 목록을 받아 둔 파일(예전에 받은 것). 빼면 지금 있는 docs/mfds-pill-photos.json의 줄을 다시 씀.
2) --items   mfds-data 가지의 data/mfds/items.json(허가가 살아 있는 전체 품목). 있으면 줄마다 표시를 달고 alias를 만듦.

한 줄: [품목명, 품목기준코드, 사진 id, 표시]. 표시(없으면 0)는 전체 품목과 견주어 제품이 하나로 정해질 때만 답니다.
  1  이름에 함량이 없고 같은 이름의 다른 함량이 없음      "리단정 300mg" → 리단정
  2  제형을 빼고 적어도 한 품목                          "리단 300mg", "인베가 6mg"
  4  이 이름의 함량이 하나뿐이라 함량을 빼도 한 품목        "스틸녹스정" → 스틸녹스정10밀리그램
  8  같은 이름으로 다시 허가된 예전 품목                   (살아 있는 허가의 사진을 씀)
 16  이름에 함량이 없는 제품 하나와 함량이 적힌 제품이 함께 있음  "코자정 50mg" → 코자정 (코자정100밀리그램이 따로 있음)
사진 id가 null인 줄은 사진이 없는 품목. 제형을 빼고 적으면 다른 품목과 헷갈리는 것(카세핀서방정200밀리그램)만 허가 목록에서 더함.
alias: [[적을 만한 다른 표기, 품목기준코드], …]  "트리렙탈정300mg" → 트리렙탈필름코팅정300밀리그람, "콘서타18mg" → 콘서타OROS서방정18밀리그램
"""
import argparse
import bisect
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path


SERVICE = "1471000/MdcinGrnIdntfcInfoService03/getMdcinGrnIdntfcInfoList03"
IMAGE_URL = re.compile(r"https://nedrug\.mfds\.go\.kr/pbp/cmn/itemImageDownload/([A-Za-z0-9_-]+)")
OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "mfds-pill-photos.json"

# 이름 열쇠: 두 페이지의 pillNameKey와 같은 규칙이어야 함(고치면 둘 다 고치고 전체 이름으로 견줌)
UNIT = r"(?:mg|밀리그[램람]|mcg|[μu]g|마이크로그[램람]|ml|밀리리터|g|그[램람]|iu|단위|%)"
NUM = r"\d+(?:[.,]\d+)*"
AMOUNT = NUM + r"(?:\s*/\s*" + NUM + r")*\s*" + UNIT
STRENGTH = AMOUNT + r"(?:\s*/\s*(?:" + AMOUNT + "|" + UNIT + "))*"
FORM = r"서방정|서방캡슐|장용정|장용캡슐|구강붕해정|필름코팅정|츄어블정|연질캡슐|경질캡슐|캡슐|캅셀|정|시럽|현탁액|패치"
SHORT_DECIMAL = re.compile(r"(^|[^\d.,])\.(?=\d+\s*" + UNIT + ")", re.I)
PAREN_STRENGTH = re.compile(r"\(\s*(" + STRENGTH + r")\s*\)", re.I)
QUALIFIERS = re.compile(r"(?:\s*(?:\((?:[^()]|\([^()]*\))*\)|\[[^\]]*\]))+\s*$")
STRENGTH_END = re.compile(STRENGTH + "$", re.I)
FORM_END = re.compile("(" + FORM + ")$")
STRENGTH_FORM = re.compile("^(.*[가-힣a-z])(" + STRENGTH + ")(" + FORM + ")$", re.I)
BARE_END = re.compile(r"^(.*[가-힣a-z])(\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)*)$")
SAME_FORM = {"필름코팅정": "정", "캅셀": "캡슐"}
LATIN = {"oros": "오로스", "cr": "씨알", "sr": "에스알", "xr": "엑스알", "er": "이알", "xl": "엑스엘", "od": "오디", "mr": "엠알"}


def plain_number(match):
    value = float(match.group(0))
    return str(int(value)) if value == int(value) else repr(value)


def name_key(name):
    s = PAREN_STRENGTH.sub(r" \1 ", SHORT_DECIMAL.sub(r"\g<1>0.", unicodedata.normalize("NFKC", name)))
    s = re.sub(r"[\s\ufeff]+", "", s.lower())
    s = re.sub(r"(\d)(마이크로그[램람]|[μu]g)", r"\1mcg", s)
    s = re.sub(r"(\d)밀리그[램람]", r"\1mg", s)
    s = re.sub(r"(\d)밀리리터", r"\1ml", s)
    s = re.sub(r"(\d)그[램람]", r"\1g", s)
    s = re.sub(r"(\d)단위", r"\1iu", s)
    s = re.sub(r"\d+\.\d+(?=mcg|mg|ml|g|iu|%|/)", plain_number, s)
    return re.sub(r"(\d)(mcg|mg|ml|g|iu|%)(?=/\d+(?:\.\d+)?\2(?:$|/|\())", r"\1", s)


def base_key(name):
    return QUALIFIERS.sub("", name_key(name))


def parse(base):
    """(이름, 제형, 함량 또는 None)"""
    m = STRENGTH_END.search(base)
    if m and m.start():
        stem, strength = base[:m.start()], m.group(0)
    elif STRENGTH_FORM.match(base):
        m = STRENGTH_FORM.match(base)
        stem, strength = m.group(1) + m.group(3), m.group(2)
    elif BARE_END.match(base):
        m = BARE_END.match(base)
        stem, strength = m.group(1), m.group(2) + "mg"
    else:
        stem, strength = base, None
    m = FORM_END.search(stem)
    form = m.group(1) if m else ""
    return stem[:len(stem) - len(form)], form, strength


def mark(rows, items):
    """rows에 표시를 달고 alias를 돌려줌. items는 허가가 살아 있는 전체 품목(완제·원료 모두)."""
    live = {code for code, _, _ in items}
    bases = {code: base_key(name) for name, code, _ in rows}
    same = defaultdict(list)
    for code, base in bases.items():
        same[base].append(code)
    old = set()
    for codes in same.values():
        if len(codes) > 1:
            old |= set(codes) - set([c for c in codes if c in live] or [max(codes)])

    names = {(base, code) for code, base in bases.items() if code not in old}
    names |= {(base_key(name), code) for code, name, kind in items if kind == "완제의약품" and code not in old}
    names = sorted(names)
    keys = [base for base, _ in names]
    parts = {base: parse(base) for base in set(keys)}
    groups, whole = defaultdict(lambda: defaultdict(set)), defaultdict(set)
    for base, code in names:
        brand, form, strength = parts[base]
        stem = brand + SAME_FORM.get(form, form)
        groups[stem][strength].add(code)
        whole[stem + (strength or "")].add(base)

    def others(prefix, base):
        i = bisect.bisect_left(keys, prefix)
        while i < len(keys) and keys[i].startswith(prefix):
            if keys[i] != base:
                yield keys[i]
            i += 1

    def alone(prefix, base, strength, brands):
        """prefix로 시작하는 다른 제품에 같은 함량이 없고, 같은 이름에 함량을 모르는 제품도 없음"""
        return not any(parts[o][2] == strength or (parts[o][2] is None and parts[o][0] in brands) for o in others(prefix, base))

    def single(strength):
        return re.fullmatch(r"(\d+(?:\.\d+)?)(mg|mcg|g|iu|%|ml)", strength or "")

    exact = set()   # 페이지가 사진 줄에서 스스로 만드는 열쇠
    for name, code, _ in rows:
        base = bases[code]
        exact |= {name_key(name), base}
        m = STRENGTH_END.search(base)
        if m:
            stem = base[:m.start()]
            exact.add(stem)
            f = FORM_END.search(stem)
            if f and f.start():
                exact.add(stem[:f.start()] + m.group(0))

    alias, taken = {}, set()

    def also(key, code):
        if key in exact or key in taken:
            return
        if key in alias and alias[key] != code:
            del alias[key]
            taken.add(key)
            return
        alias[key] = code

    marked = []
    for name, code, image in rows:
        base, flag = bases[code], 0
        if code in old:
            marked.append([name, code, image, 8])
            continue
        brand, form, strength = parts[base]
        plain = SAME_FORM.get(form, form)
        group = groups[brand + plain]
        listed = strength is None or bool(STRENGTH_END.search(base))   # 페이지가 이름에서 함량을 읽을 수 있는 꼴
        if strength is None:
            if set(group) == {None}:
                flag |= 1
                if form and len(brand) > 1 and not any(True for _ in others(brand, base)):
                    flag |= 2
            elif len(group[None]) == 1 and all(single(s) and any(c in bases and STRENGTH_END.search(bases[c]) for c in cs) for s, cs in group.items() if s):
                flag |= 16
        elif listed:
            if len(group) == 1:
                flag |= 4
            if form and form not in ("정", "캡슐", "캅셀") and alone(brand, base, strength, {brand}):
                flag |= 2
        elif image:
            if len(group) == 1:
                also(brand + plain, code)
            if form and alone(brand, base, strength, {brand}):
                also(brand + strength, code)
        if image:
            full = brand + plain + (strength or "")
            if full != base and whole[full] == {base}:
                also(full, code)
            if strength and form:
                m = re.match(r"^(.*[가-힣])([a-z]+)$", brand)
                if m:
                    if alone(m.group(1), base, strength, {brand, m.group(1)}):
                        also(m.group(1) + strength, code)
                        also(m.group(1) + plain + strength, code)
                    if m.group(2) in LATIN:
                        also(m.group(1) + LATIN[m.group(2)] + plain + strength, code)
                        also(m.group(1) + LATIN[m.group(2)] + strength, code)
                for latin, korean in LATIN.items():
                    if brand.endswith(korean) and len(brand) > len(korean) + 1:
                        also(brand[:-len(korean)] + latin + plain + strength, code)
                        also(brand[:-len(korean)] + latin + strength, code)
        marked.append([name, code, image, flag] if flag else [name, code, image])
    # 사진은 없지만 제형만 다르고 이름·함량이 같은 품목: 제형을 빼고 적은 이름이 사진 있는 품목으로 읽히지 않게 줄로 더함
    pair = defaultdict(set)
    for brand, form, strength in (parts[bases[c]] for c in bases if c not in old):
        pair[brand, strength].add(SAME_FORM.get(form, form))
    for code, name, kind in items:
        if kind == "완제의약품" and code not in bases and "수출" not in name:
            brand, form, strength = parts[base_key(name)]
            if form and strength and (brand, strength) in pair and SAME_FORM.get(form, form) not in pair[brand, strength]:
                marked.append([name, code, None])
    marked.sort(key=lambda row: row[1])

    # 다른 표기가 사진 없는 다른 품목의 이름과 같으면 쓰지 않음
    own = defaultdict(set)
    for brand, form, s, code in ((*parts[bases[c]], c) for c in bases if c not in old):
        own[brand + SAME_FORM.get(form, form) + (s or "")].add(code)
    return marked, sorted([k, c] for k, c in alias.items() if k not in whole or c in own[k])


def read_snapshot(source):
    data = json.loads(source.read_text(encoding="utf-8"))
    if data["source"] != SERVICE or not data["items"] or len(data["items"]) != data["count"]:
        raise ValueError("Expected a complete MFDS pill identification snapshot")
    products = {}
    for item in data["items"]:
        code, name, url = item["q"], item["n"].strip(), item["img"]
        image = IMAGE_URL.fullmatch(url) if url else None
        if not re.fullmatch(r"[0-9]{9}", code) or not name or (url and not image) or code in products:
            raise ValueError(f"Invalid or duplicate MFDS product {code!r}")
        # Keep products without photographs as well, so they can block ambiguous names.
        products[code] = [name, code, image[1] if image else None]
    return data["generated"], [products[k] for k in sorted(products)]


def read_items(source):
    data = json.loads(source.read_text(encoding="utf-8"))
    at = [data["columns"].index(c) for c in ("품목기준코드", "제품명", "완제/원료")]
    if len(data["items"]) != data["count"]:
        raise ValueError("Expected the complete MFDS item list")
    return [[row[i] for i in at] for row in data["items"]]


def build(snapshot, items, output):
    if snapshot:
        as_of, rows = read_snapshot(snapshot)
    else:
        now = json.loads(OUTPUT.read_text(encoding="utf-8"))
        as_of, rows = now["asOf"], [row[:3] for row in now["items"] if row[2]]
    alias = []
    if items:
        rows, alias = mark(rows, read_items(items))
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    text = '{"asOf":' + json.dumps(as_of) + ',"items":[\n' + ",\n".join(map(dump, rows)) + "\n]" + (',"alias":[\n' + ",\n".join(map(dump, alias)) + "\n]" if items else "") + "}\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    flags = defaultdict(int)
    for row in rows:
        flags[row[3] if len(row) > 3 else 0] += 1
    print(f"{output}: 품목 {len(rows)}, 다른 표기 {len(alias)}, 표시 {dict(sorted(flags.items()))}, {len(text.encode()):,}바이트")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("snapshot", type=Path, nargs="?")
    parser.add_argument("--items", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.snapshot, args.items, args.output)
