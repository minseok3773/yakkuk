#!/usr/bin/env python3
"""두 약국이(index.html, board/index.html)에 같은 이름으로 있는 함수와 표가 글자까지 같은지 봅니다.

두 약국이는 코드를 함께 쓰지 않지만(2026-11-26 사용자 결정), 점검 규칙·약 이름 찾기·쉬운 설명·다음 날짜처럼
같은 내용을 두 파일에 따로 둔 것이 많습니다. 한쪽만 고치고 다른 쪽을 잊지 않았는지 고친 뒤에 확인하는 도구입니다.

쓰는 법:
  python3 tools/same_code.py            같은 것의 수와, 이름은 같고 내용이 다른 것의 목록
  python3 tools/same_code.py localCheck 그 이름의 두 쪽 내용을 견주어 보여 줌
"""
import difflib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = re.compile(r"^(?:async )?function ([A-Za-z_$][\w$]*)\(|^(?:const|let) ([A-Za-z_$][\w$]*) = ", re.M)
END = re.compile(r"^[}\])]+[;)]*.*$", re.M)


def parts(path):
    """파일의 맨 바깥 함수·표 이름 → 글"""
    t = open(path, encoding="utf-8").read()
    out = {}
    for m in HEAD.finditer(t):
        eol = t.find("\n", m.start())
        first = t[m.start():eol]
        if m.group(1) or not re.search(r";\s*(?:/\*.*\*/\s*)?$", first):
            e = END.search(t, eol)
            first = t[m.start():e.end()] if e else first
        out.setdefault(m.group(1) or m.group(2), first)
    return out


def main():
    a = parts(os.path.join(ROOT, "index.html"))
    b = parts(os.path.join(ROOT, "board", "index.html"))
    if len(sys.argv) > 1:
        for n in sys.argv[1:]:
            print("==", n, "같음" if a.get(n) == b.get(n) else "")
            for line in difflib.unified_diff((a.get(n) or "(없음)").split("\n"), (b.get(n) or "(없음)").split("\n"), "클로드 약국이", "새 약국이", lineterm="", n=1):
                print(line[:400])
        return
    both = [n for n in a if n in b]
    diff = [n for n in both if a[n] != b[n]]
    print("두 파일에 같은 이름으로 있는 함수·표 %d개 가운데 글자까지 같은 것 %d개" % (len(both), len(both) - len(diff)))
    print("이름은 같고 내용이 다른 것 %d개: %s" % (len(diff), " ".join(diff)))


if __name__ == "__main__":
    main()
