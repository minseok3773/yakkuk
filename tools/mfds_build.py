"""식약처 자료(제품 목록·허가사항·DUR)를 두 약국이(클로드 약국이 index.html, 새 약국이 board/index.html)에 넣을 자료로 바꿉니다.

식약처 자료는 사용자 컴퓨터(한국)에서 tools/mfds_local_request.md대로 받아 GitHub `mfds-data` 가지의
data/mfds/에 올린 것입니다(이 작업 환경은 해외라 의약품안전나라가 접속을 끊음).

쓰는 법:
  git fetch origin mfds-data
  mkdir -p /tmp/mfds && git archive origin/mfds-data data/mfds | tar -x -C /tmp/mfds
  python3 tools/mfds_build.py /tmp/mfds/data/mfds          (--dry를 붙이면 두 파일에 쓰지 않고 숫자만 봄,
                                                            --tails를 붙이면 맞춘 성분명 뒤에 남은 글을 모두 찍음)

두 파일의 `/* @@mfds-begin` 줄부터 `/* @@mfds-end */` 줄까지를 새로 만든 같은 자료로 바꿉니다.
그 구간은 직접 고치지 말고 이 도구로 다시 만듭니다. 처음(2026-11-29)에는 클로드 약국이에만 넣었고,
2026-12-01 사용자 요청("넣어줘")으로 새 약국이에도 넣었습니다. 두 약국이는 코드를 함께 쓰지 않으므로
자료를 읽어 쓰는 코드는 각 파일에 따로 있습니다.

만드는 것:
  MFDS_LABEL  성분 id → [품목기준코드, 제품명, 업체명, 허가사항 변경일, 효능효과 원문, 비고]  (대표 품목)
  MFDS_DUR    성분 id → {p: 임부금기 [[등급, 사유]], o: 노인주의, a: 노인 나이 금기 [[나이, 사유]],
                         d: 용량주의 문장, t: 투여기간주의 문장, g: 효능군중복 ["효능군|번호"]}
  MFDS_PAIR   DUR 병용금기 [성분 id, 성분 id, 사유]  (두 쪽 모두 단일 성분인 줄, 두 성분 모두 약국이가 아는 것)
  MFDS_CLS    식약처 분류(약효분류) 번호 → 이름  (예: "02220" → "진해거담제")
  MFDS_NAMES  "성분id+성분id|분류번호" → "제품명 제품명 …"  (식약처 품목명에서 제형·함량을 뗀 이름.
              주성분이 모두 약국이가 아는 성분인 품목만. 성분명이 이미 다 들어 있는 이름은 뺌)
  MFDS_ING    약국이가 모르는 주성분의 식약처 표기 목록(많이 쓰인 것부터. 영문 표기가 같은 비슷한 표기는 하나로, 2026-12-24)
  MFDS_MIX    "성분id+번호+…|분류번호" → "제품명 제품명 …"  (약국이가 모르는 주성분이 든 품목. 번호는 MFDS_ING의 자리.
              2026-12-17 사용자 답 "받아 넣자": 코푸정처럼 이름에 성분이 없는 약도 무엇이 든 약인지 보이게)
성분 id는 tools/mfds_targets.json의 id(영문 성분명, 띄어쓰기는 _)입니다.
같은 줄기(제형·함량을 뗀 이름)의 품목끼리 주성분이 다르면 줄기에는 함께 든 성분만 두고,
제형까지 붙인 이름(코푸정·코푸시럽)에 각자의 주성분을 둡니다. 분류번호는 그 이름의 품목이 모두 같은 분류일 때만 붙입니다.

제품명의 바탕(2026-12-18부터): data/mfds/items.json(식약처 전체 품목 목록, 사용자 컴퓨터에서 tools/mfds_items_request.md대로 받음)의
허가가 살아 있는 완제의약품 전부(약국이가 아는 성분이 하나도 없는 약도). 주성분은 우리말 표기로 맞추고, 안 맞으면 같은 자리의 영문 표기로 맞춤
(한 글자 다른 표기 규칙은 이 목록에 쓰지 않음: 니모디핀 → 니페디핀처럼 다른 약으로 읽음). 이 목록에 없는 예전 품목(그 사이 취하·만료)은
성분별 제품 목록(products/)과 식약처 낱알식별 목록으로, 이 목록에 없는 줄기만 보탭니다. items.json이 없으면 예전처럼 products/와 낱알식별 목록만 씁니다.

2026-12-24 손질(사용자 답 "두 약국이 다 고치기"): 예전 방법(stem_of)으로 만든 줄기를 먼저 다 만든 뒤, 줄기가 안 나오는 품목만 나중에 넣습니다.
줄기가 흔한 낱말(STOP)이면 제형까지 붙인 이름(심박정·연휴정·오메가엑스과립), 줄기가 안 나오는 꼴이면 stem_new(150㎎ 같은 단위를 NFKC로 고침,
{수출명}·쉼표 뒤를 뗌, 이름 가운데 숫자: 오라메디·타프콤·아노로), 줄기가 한 글자면 제형까지 붙인 이름(웰정·웰서방정). 새로 만든 줄기가
예전 줄기와 같으면 그 줄기에 끼우지 않습니다(로페낙주: 로페낙 줄기가 빠지지 않게). 약국이가 모르는 주성분은 영문 표기가 같고 우리말 표기가
비슷하면 하나로 셉니다(우루소데옥시콜산 → 우르소데옥시콜산. 한약·혈액·백신·방사성 의약품은 한 글자 다른 것만). 빌드가 찍는 목록을 새 자료마다 봅니다.

2026-12-27 손질(사용자 요청 "모두 순차적으로 해서 다 수정해줘"의 7번): 처방전·약 봉투에 흔히 적는 짧은 이름도 알아보게, 위에서 만든 이름은 그대로 두고
두 가지를 보탭니다. ① 기구 이름을 뗀 이름(bare_of: 란투스주솔로스타 → 란투스, 스피리바레스피맷 → 스피리바). '펜'은 인슐린·항체 같은 주사일 때만 뗍니다
(라이트펜주·탐펜주 같은 아세트아미노펜 주사의 '라이트'가 이름이 되지 않게). ② 약국이가 모르는 주성분의 이름 자체(콜린알포세레이트, 세티리진).
그 성분 하나만 든 품목이 있는 것만. ③ 제품명 앞의 회사 이름을 뗀 이름(no_corp: 종근당글리아티린 → 글리아티린, 광동경옥고 → 경옥고. 한글 세 글자 이상).
빌드가 찍는 세 목록을 새 자료마다 보고, 흔한 낱말은 STOP에 넣습니다.
MFDS_ICLS는 약 이름 대신 성분 이름만 적은 약(메티마졸)의 쉬운 설명에 씁니다: 허가사항 요약도 국내 허가 글도 없는 규칙 성분마다,
그 성분 하나만 든 품목의 열에 여덟 이상이 같은 식약처 분류일 때 그 번호.

2026-12-28 손질(같은 요청의 10번·12번):
- 업체명의 일부만 제품명 앞에 붙은 것(동아에스티의 '동아오팔몬' → 오팔몬, plains2)은 다른 이름을 다 만든 뒤 빈자리에만 넣습니다
  (프라임클로로퀸 → '클로로퀸'이 히드록시클로로퀸이 되지 않게).
- 회사마다 든 약재가 다른 한약 처방 이름(HERB_RX: 공진단·가미소요산)은 회사 이름을 뗀 이름으로 넣지 않고, 페이지의 FOODS가 '한약'으로 알아봅니다.
- DUR 용량주의·투여기간주의에 한 성분의 값이 여럿이면 DOSE·DAYS 표의 한 줄을 씁니다. 원자료에 제형이 없어, 허가사항에서 확인한 것만 제형을 붙였습니다. None은 넣지 않음.
- 앞 글자만 같은 다른 물질은 NOT_SAME에 적습니다: 이소바이드액의 '이소소르비드액'(메니에르병에 쓰는 물 빼는 약)이 협심증약 이소소르비드질산염으로
  읽혀 비아그라와 '높음'이 나왔습니다. 새 자료를 넣을 때는 --tails로 맞춘 성분명 뒤에 남은 글과 영문 표기를 보고 다른 물질이 없는지 확인합니다.
"""
import difflib
import glob
import html
import json
import os
import re
import sys
import unicodedata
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
# 성분명 앞에 붙는 염 표기(염산세티리진 → 세티리진)
SALT_HEAD = re.compile(r"^(?:염산|황산|인산|질산|초산|아세트산|말레산|푸마르산|베실산|메실산|타르타르산|주석산|시트르산|구연산|숙신산|호박산|브롬화수소산|브롬화|옥살산|젖산|락트산|토실산|에실산|파모산)")
# 성분명 뒤에 붙는 염·에스테르·수화물 표기(모르는 주성분의 이름을 보탤 때만 되풀이해 뗌: 니라파립토실산염일수화물 → 니라파립, 클로베타솔프로피오네이트 → 클로베타솔)
SALT_TAIL = re.compile(r"(?:(?:헤미|이|일|반|삼|사|오|육|칠)?(?:수화물|이수화물|메탄올레이트|염산염|황산염|인산염|질산염|아세트산염|초산염|말레산염|푸마르산염|베실산염|메실산염|타르타르산염|주석산염|시트르산염|숙신산염|"
                       r"브롬화수소산염|브롬화물|염화물|요오드화물|살리실산염|옥살산염|락트산염|글루콘산염|토실산염|에실산염|파모산염|말산염|말론산염|아디프산염|니코틴산염|아스파르트산염|오로트산염|에디실산염|캄실산염|지나포산염|"
                       r"메실레이트|토실레이트|시트레이트|설포네이트|글루코네이트|설페이트|포스페이트|아세테이트|프로피오네이트|푸로에이트|발레레이트|트리페나테이트|나트륨|칼륨|칼슘|메글루민|트로메타민|디히드레이트)|"
                       r"수화물|무수물|혼합|고체분산체|분무건조|파우더|과립|[이일반삼사오칠])$")
# 약 이름으로 보탤 까닭이 없는 흔한 물질(약국이가 모르는 주성분의 이름을 보탤 때 뺌)
PLAIN_CHEM = re.compile(r"산화|염화|탄산|수산|알코올|에탄올|글리세|포도당|아미노산|정제수|산소|질소|요오드|유당|전분|셀룰로오스|바셀린|파라핀|라놀린|식염|꽃가루|진드기|알레르겐|^(?:무수)?(?:시트르산|구연산|아세트산|글루콘산|락트산|살리실산|아스파르트산|니코틴산|오로트산)$|"
                        r"혼합물|용액|액$|배양|농축|적혈구|혈소판|분해물|분획물|착염|균$|균주|용해물|제피|멸균|방사선|장용성|증류수|주사용수|토끼|돼지|종자유|꽃유|대두유|민트유|어유$|독소|항독|밀봉독")
BEGIN, END = "/* @@mfds-begin", "/* @@mfds-end */"

# 제품명 끝의 제형(긴 것부터)
FORM = re.compile(r"(서방정|장용정|필름코팅정|구강붕해정|츄어블정|발포정|분산정|서방캡슐|장용캡슐|연질캡슐|경질캡슐|캡슐|캅셀|건조시럽|시럽|"
                  r"현탁액|현탁|내용액|액|세립|과립|산|정|주사|주|패취|패치|크림|연고|겔|좌제|좌|점안액|흡입|분말|필름|트로키|"
                  # 전체 품목 목록에서 남던 제형(2026-12-18): 판콜에이내복액 → 판콜에이, 케토톱플라스타 → 케토톱, 한풍쌍화탕엑스과립 → 한풍쌍화탕
                  r"카타플라스마|플라스타|프라스타|나잘스프레이|스프레이|에어로솔|에어로졸|로션|페이스트|네일라카|프리필드시린지|프리필드펜|"
                  r"연조엑스|건조엑스|엑스과립|엑스세립|엑스산|외용액|내복액|가글액|점비액|점이액|구강용해필름|구강붕해필름|당의정|츄정|질정|좌약|첩부제|산제|흡입제|흡입액)$")
UNIT = re.compile(r"[\d.,/~·\-]+(밀리그램|밀리그람|마이크로그램|그램|밀리리터|리터|mg|g|ml|%|퍼센트|단위|국제단위|iu|아이유|mcg|μg|밀리|정).*$", re.I)
# 약 이름 줄에 흔히 같이 적는 말: 제품명 줄기로 쓰지 않음
STOP = set("아침 점심 저녁 취침 자기전 하루 매일 식후 식전 필요시 정신 내과 외과 신경 비뇨 피부 안과 치과 병원 의원 약국 센터 반알 한알 두알 "
           "비타민 칼슘 철분 마그네슘 유산균 영양제 소화제 감기약 진통제 수면제 "
           "페이지 "   # 복사한 글의 '페이지 1/2'를 약(같은 이름의 감기약)으로 읽지 않게
           # 전체 품목 목록(2026-12-18)에서 흔한 말과 같은 제품명: 메모·복용법 글을 약으로 읽지 않게
           "그래서 내린다 나들이 심박 연휴 한해 제일 안정 편해 시원 추천 미안 평안 평온 다짐 호의 상위 정비 모아 위드 하이 프로 이지 "
           "구구 나나 보일 조인 활짝 탄탄 홈런 원투 유턴 퓨어 파인 히든 자모 "
           # 2026-12-24: 영양제 '오메가3'을 한약 오메가엑스과립으로 읽던 것, 이름 가운데 숫자를 떼면 남는 '포스터'(포스터100/6에이치에프에이)
           "오메가 포스터 "
           # 2026-12-27: 기구 이름을 뗀 이름과 같은 흔한 말(휴가프리필드시린지주), 제품명이 아니라 회사 이름(휴온스2%염화칼슘주 → '휴온스'가 염화칼슘으로 읽히던 것)
           "휴가 휴온스 제이더블유 제이케이".split())
# 줄기로 쓸 수 있는 꼴: 한글·영문 소문자·숫자, 하이픈은 이름 안에서만(그리펜-에스)
NAME_OK = re.compile(r"[가-힣a-z0-9]+(?:-[가-힣a-z0-9]+)*")


def single(s):
    """DUR 파일의 성분 칸이 한 성분인지: 괄호를 떼고 쉼표·+·/로 나눈 조각이 하나뿐"""
    s = re.sub(r"\([^()]*\)", "", str(s or ""))
    return len([p for p in re.split(r"[,+/]", s) if p.strip()]) == 1


def clean(t):
    t = html.unescape(str(t or "")).replace("\r", "").replace("\xa0", " ")
    t = re.sub(r"[ \t]+\n", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def main(data, dry=False, show_tails=False):
    targets = json.load(open(TARGETS, encoding="utf-8"))["targets"]
    ids = [t["id"] for t in targets]
    kind_of = {t["id"]: t.get("kind", "") for t in targets}
    alias = sorted(((a.lower(), t["id"]) for t in targets for a in t["k"]), key=lambda x: -len(x[0]))
    load = lambda sub: {json.load(open(f, encoding="utf-8"))["id"]: json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(data, sub, "*.json"))}
    products, labels, durs = load("products"), load("labels"), load("dur")
    summary = json.load(open(os.path.join(data, "summary.json"), encoding="utf-8"))

    # 우리말 성분명(약국이 표기 + 식약처 표기), 긴 것부터
    kon = {t["id"]: [k.lstrip("^") for k in t["ko"]] for t in targets}
    # 페이지가 스스로 읽는 우리말 성분명(약국이 표기)만. 아래에서 kon에 더하는 식약처 표기(mfdsName: 피모짓, 페르페나진 등)는 페이지가 모름
    kon_page = {i: [k for k in v if k] for i, v in kon.items()}
    # 식약처 표기는 그 성분 이름과 비슷한 것만 씀. 받은 목록에는 같은 품목의 다른 성분이 섞여 있음
    # (2026-12-17 확인: 산화마그네슘에 '산화아연', 클로르페니라민에 'DL-메틸에페드린염산염', 콜레칼시페롤에 '시아노코발라민 1000배산' 등)
    def plausible(m, kos):
        m = re.sub(r"\s+", "", m).lower()
        return any(k in m or difflib.SequenceMatcher(None, m[:len(k) + 1], k).ratio() >= 0.5 for k in kos)

    for i, p in products.items():
        kos = [k.lower() for k in kon[i] if k]
        kon[i] += [n for n in (p.get("mfdsName") or []) if n and plausible(n, kos)]
    ko_list = sorted(((n, i) for i in ids for n in kon[i] if n), key=lambda x: -len(x[0]))

    def lev1(a, b):
        """두 글이 한 글자만 다른지(빠짐·더함·바뀜 하나)"""
        if abs(len(a) - len(b)) > 1 or a == b:
            return False
        if len(a) == len(b):
            return sum(x != y for x, y in zip(a, b)) == 1
        if len(a) > len(b):
            a, b = b, a
        return any(b[:k] + b[k + 1:] == a for k in range(len(b)))

    typo, by_en, tails = Counter(), Counter(), defaultdict(Counter)

    def en_strict(s):
        """영문 주성분 표기가 약국이가 아는 성분명으로 시작하는지(낱말 경계까지 맞춤)"""
        s = re.sub(r"\s+", " ", re.sub(r"\([^()]*\)", " ", str(s).lower())).strip()
        s = re.sub(r"^(dilute|diluted|microencapsulated|concentrated)\s+", "", s)
        for a, i in alias:
            if re.match(re.escape(a) + r"(?![a-z])", s):
                return i
        return None

    ko_memo = {}
    # 앞 글자는 같지만 다른 물질(2026-12-28): 이소바이드액의 이소소르비드는 메니에르병·안압에 쓰는 물 빼는 약(일본 허가사항 확인)이고, 협심증약은 이소소르비드'질산염'임.
    # 전체 품목 목록에서 맞춘 성분명 뒤에 남는 글을 모두 찍어 보니 이것 하나였음. 페이지도 같은 이름을 다른 성분으로 읽게 아래(3-4)에서 이름으로 넣음
    NOT_SAME = {"이소소르비드액"}

    def ko_id(name, en=None):
        """우리말 주성분 표기 → 약국이 성분 id. en(같은 자리의 영문 표기)이 있으면(전체 품목 목록) 우리말 → 영문 순서로만 맞추고,
        한 글자 다른 표기 규칙은 쓰지 않음(니모디핀을 니페디핀으로, 로바스타틴을 로수바스타틴으로 읽은 적이 있음, 2026-12-18)"""
        name = re.sub(r"^(희석한|희석된|희석|묽은|농축)", "", re.sub(r"\s+", "", str(name)))
        if (name, en) not in ko_memo:
            ko_memo[(name, en)] = ko_find(name, en)
        got, via_en = ko_memo[(name, en)]
        if via_en:
            by_en[(name, got)] += 1
        return got

    def ko_find(name, en=None):
        """(성분 id, 영문으로 맞췄는지)"""
        if name in NOT_SAME:
            return None, False
        for n, i in ko_list:
            if name.startswith(n):
                tails[(n, i)][(name[len(n):], en or "")] += 1
                return i, False
        # 전체 품목 목록(items.json)은 같은 자리에 영문 표기가 있음: 우리말 표기가 다르게 적힌 것(올메사탄메독소밀, 독시라민석시네이트, 토라세미드 등)은 영문으로 맞춤
        if en is not None:
            i = en_strict(en) if en else None
            return i, bool(i)
        # 식약처 상세 화면의 표기가 한 글자 다른 것(예: 아몰비카정10/40mg의 '올메사탄메독소밀'): 첫 글자가 같고 네 글자 이상인 이름에 한 글자만 다르고 나머지가 염 표기일 때만
        low = name.lower()
        for n, i in ko_list:
            if len(n) >= 4 and low[:1] == n[:1].lower():
                for k in (len(n) - 1, len(n), len(n) + 1):
                    if lev1(low[:k], n.lower()) and SALT.fullmatch(low[k:]):
                        typo[(name, i)] += 1
                        return i, False
        return None, False

    def en_id(s):
        s = re.sub(r"\([^()]*\)", " ", str(s).lower())
        s = re.sub(r"^\s*(dilute|diluted)\s+", "", s.strip())
        for a, i in alias:
            if s == a or s.startswith(a + " ") or s.startswith(a):
                return i
        return None

    # 1) 허가사항. 받아 둔 대표 품목이 주사제이거나 흔히 쓰는 제품과 쓰임이 달라, 먹는 약의 "국내 허가"로 보이면 틀리는 것은 뺌(2026-12-27):
    #    아스피린 = 알타질주(암성동통), 아세트아미노펜 = 프로파인퓨전주(정맥 투여가 필요한 경우), 락툴로오스 = 레보락시럽(간성혼수만)
    lab = {}
    for i in ids:
        l = labels.get(i)
        if not l or not l.get("efficacy") or i in ("aspirin", "acetaminophen", "lactulose"):
            continue
        name = re.split(r"\((?![^()]*수출)", l.get("name", ""))[0].strip() or l.get("name", "")
        lab[i] = [l["itemSeq"], name, l.get("company", ""), l.get("revised", ""), clean(l["efficacy"]), clean(l.get("note", ""))]

    # 2) DUR (한 성분짜리 줄만)
    # 최대 용량이 제형마다 다른 성분: 원자료에는 제형이 적혀 있지 않아, 허가사항(괄호)에서 확인한 것만 제형을 붙여 한 줄로 씀(2026-12-28 개선 10번).
    #   졸피뎀 서방정 12.5mg(FDA Ambien CR), 프레가발린 서방정 660mg(FDA Lyrica CR), 메트포르민 서방정 2,000mg(FDA Glucophage XR), 글리클라지드 서방정 120mg(영국 emc),
    #   케토롤락 주사 90mg·먹는 약 40mg(영국 emc·FDA), 메틸페니데이트 일반정 60mg·콘서타 72mg(FDA). 확인하지 못한 것은 "제품에 따라 다름"
    # 클로미프라민 15mg은 조루증약(클로잭·네노마·컨덴시아 15mg)의 것이라, 우울증·강박증으로 먹는 그로민에 붙으면 틀림 → 넣지 않음(None)
    D1 = "1일 최대투여량: "
    DOSE = {
        "zolpidem": D1 + "졸피뎀타르타르산염 일반정 10mg, 서방정 12.5mg",
        "pregabalin": D1 + "프레가발린 일반 제형 600mg, 서방정 660mg",
        "metformin": D1 + "메트포르민염산염 일반정 2,550mg, 서방정 2,000mg",
        "gliclazide": D1 + "글리클라지드 일반정 320mg, 서방정 120mg",
        "ketorolac": D1 + "케토롤락트로메타민염 먹는 약 40mg, 주사 90mg",
        "methylphenidate": D1 + "메틸페니데이트염산염 일반정 60mg, 서방정 72mg (80mg인 제품도 있음)",
        "bupropion": D1 + "부프로피온염산염 400mg 또는 450mg (제품에 따라 다름)",
        "valproate": D1 + "발프로산나트륨 2,500mg 또는 3,000mg (제품에 따라 다름)",
        "carvedilol": D1 + "카르베딜롤 100mg 또는 128mg (제품에 따라 다름)",
        "naproxen": D1 + "나프록센 1,250mg 또는 나프록센나트륨 1,350mg",
        "acetaminophen": D1 + "아세트아미노펜 4,000mg",
        "clomipramine": None,
    }
    # 투여기간: 주사는 이틀까지(영국 emc 케토롤락 주사), 남은 7일이 먹는 약의 것
    DAYS = {"ketorolac": "최대투여기간: 주사 2일, 먹는 약 7일"}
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
            fixed = DOSE if key == "d" else DAYS
            if i in fixed:
                if fixed[i]:   # 적어 둔 숫자가 원자료에 모두 있을 때만 씀(자료가 바뀌면 알림)
                    raw = " ".join(clean(x.get("text", "")) for x in d.get(src, []))
                    need = re.findall(r"\d[\d,.]*(?=mg|일(?!반| ))", fixed[i])
                    if need and all(n.replace(",", "") in raw.replace(",", "") for n in need):
                        u[key] = [fixed[i]]
                    else:
                        print("!! DUR 글 확인:", i, fixed[i], "|", raw[:200])
                continue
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
    def stem_of(name, form=False, stop=True):
        """품목명에서 제형·함량을 뗀 줄기. 제형은 한 번만 떼고(두 번 떼면 발산정 → 발처럼 잘림, 2026-12-17) 주사액·확산정의 앞 조각만 더 뗌.
        하이픈은 이름 안에서만 둠(그리펜-에스). form이면 제형은 남김(코푸정, 코푸시럽). stop=False면 흔한 낱말(STOP)인 줄기도 돌려줌"""
        s = re.split(r"[(\[（]", name)[0]
        s = re.sub(r"\s+", "", s)
        s = UNIT.sub("", s)
        s = re.sub(r"[\d.,/~\-]+$", "", s)
        if not form:
            s = re.sub(r"(주사|확산)$", "", FORM.sub("", s))   # 두 조각 제형만 한 번 더(가스터주사액 → 가스터, 푸록틴확산정 → 푸록틴)
        s = s.lower()
        if len(s) < 2 or (stop and s in STOP) or not NAME_OK.fullmatch(s) or re.fullmatch(r"[a-z0-9]{1,2}", s):
            return None
        return s

    def stem_new(name, form=False):
        """stem_of로는 줄기가 안 나오는 품목명에만 쓰는 방법(2026-12-24). 페이지처럼 NFKC로 고친 뒤 자르고(150㎎ → 150mg),
        { 와 쉼표 뒤(수출명, 같은 약의 다른 이름)는 뗌(오라메디연고{수출명:…} → 오라메디, '타프콤점안액, 타프콤점안액(1회용)' → 타프콤).
        이름 가운데 숫자가 끼어 줄기 꼴이 안 되면 앞의 한글 세 글자 이상만 씀(아노로62.5엘립타 → 아노로, 제노벨라0.3에스디점안액 → 제노벨라)"""
        s = re.split(r"[(\[{,]", unicodedata.normalize("NFKC", name))[0]
        s = re.sub(r"\s+", "", s)
        s = UNIT.sub("", s)
        s = re.sub(r"[\d.,/~\-]+$", "", s)
        m = re.match(r"([가-힣]{3,})\d", s)
        if m and not NAME_OK.fullmatch(s.lower()):
            s = m.group(1)
        if not form:
            s = re.sub(r"(주사|확산)$", "", FORM.sub("", s))
            if not NAME_OK.fullmatch(s.lower()):
                s = re.sub(r"[\d.,/~\-]+$", "", s)   # 제형 앞에 남은 숫자·하이픈(지로티프-주 → 지로티프)
        s = s.lower()
        if len(s) < 2 or s in STOP or not NAME_OK.fullmatch(s) or re.fullmatch(r"[a-z0-9]{1,2}", s):
            return None
        return s

    # 약국이가 모르는 주성분: 식약처 표기에서 비율·규격 괄호만 떼고 둠. 같은 것은 영문 대소문자·띄어쓰기를 무시해 하나로 셈
    unames = defaultdict(Counter)

    # 열쇠는 수화물·과립·배산(희석 분말)·함량% 표기와 앞의 '농축'을 떼고 맞춤(시트르산칼슘수화물 = 시트르산칼슘, 시아노코발라민1000배산 = 시아노코발라민)
    U_TAIL = re.compile(r"(?:\d+(?:\.\d+)?%|\d*배산|과립|분말형?|농축물|(?:[일이삼사]|\d+(?:\.\d+)?)?수화물|무수물)+$")

    def debracket(s):
        """괄호(겹친 것까지)와 그 안의 글을 뗌"""
        s = str(s)
        while True:
            t = re.sub(r"[\[(（][^\[\]()（）]*[\])）]", "", s)
            if t == s:
                return t
            s = t

    u_alias = {}   # 표기만 조금 다른 같은 모르는 주성분 → 하나로 셀 열쇠(아래 3-1에서 영문 표기로 정함, 2026-12-24)

    def u_key(name):
        shown = re.sub(r"\s+", "", debracket(name)).strip()
        return shown, U_TAIL.sub("", re.sub(r"^농축", "", shown.lower().replace("γ-", "감마-")))

    unames_alias = defaultdict(Counter)   # 하나로 센 다른 표기(보일 이름은 가장 많이 쓰인 표기의 것에서 고름: 암브록솔염산염이 염산암브록솔로 바뀌지 않게)

    def u_tok(name):
        shown, key = u_key(name)
        if not key:
            return None
        to = u_alias.get(key, key)
        (unames if to == key else unames_alias)["u:" + to][shown if len(shown) <= 30 else shown[:29] + "…"] += 1   # 백신 항원처럼 아주 긴 표기는 줄여 보임
        return "u:" + to

    stems, forms = defaultdict(Counter), defaultdict(lambda: defaultdict(Counter))
    scls, fcls = defaultdict(Counter), defaultdict(lambda: defaultdict(Counter))   # 줄기·제형 이름마다 품목들의 분류(약효분류 번호)

    stop_named, new_named, one_named = [], [], []   # 흔한 낱말 줄기라 제형 붙인 이름으로 넣은 것, 새 방법(stem_new)으로 넣은 것(빌드가 찍어 줌)
    base = {"stems": set(), "forms": set()}   # 예전 방법으로 만든 줄기·제형 이름(아래 3-1의 첫 바퀴가 끝난 뒤 채움)

    def add_item(name, toks, cls=""):
        s = stem_of(name)
        f = stem_of(name, True) or s
        if not s:
            w = stem_of(name, stop=False)
            if w:
                # 줄기가 흔한 낱말(STOP)이면 제형까지 붙인 이름 하나로만 알아봄(2026-12-24: 심박정·연휴정·프로질정·오메가엑스과립.
                # '심박 80'·'오메가3'처럼 낱말만 쓴 글은 그대로 약으로 읽지 않음)
                f = stem_of(name, True)
                if not f or f == w or f in base["stems"] or f in base["forms"]:
                    return False
                s = f
                stop_named.append(f)
            else:
                # 예전 방법으로는 줄기가 안 나오는 품목명(150㎎, {수출명}, 쉼표, 가운데 숫자): 새 방법으로 넣되 예전 줄기에는 끼우지 않음.
                # 끼우면 그 줄기의 품목끼리 성분이 갈려 줄기가 빠짐(로페낙: 로페낙정 아세클로페낙 + 로페낙주2㎖ 디클로페낙). 그때는 제형 붙인 이름만 따로 둠
                s = stem_new(name)
                if s:
                    f = stem_new(name, True) or s
                    if s in base["stems"]:
                        if f == s or f in base["forms"] or f in base["stems"]:
                            return False
                        s = f
                    new_named.append(s)
                else:
                    # 줄기가 한 글자인 품목은 제형까지 붙인 이름 하나로만(2026-12-24: 웰정·웰서방정(부프로피온), 쉬정).
                    # 두 글자 이름은 페이지가 바로 뒤에 숫자·제형이 올 때만 읽음(krTail: '웰정 150mg')
                    f = stem_of(name, True)
                    if not (f and re.fullmatch(r"[가-힣]", re.sub(r"(주사|확산)$", "", FORM.sub("", f)))
                            and f not in base["stems"] and f not in base["forms"]):
                        return False
                    s = f
                    one_named.append(f)
        stems[s][toks] += 1
        forms[s][f][toks] += 1
        scls[s][cls] += 1
        fcls[s][f][cls] += 1
        return True

    # 3-1) 식약처 전체 품목 목록(items.json, 사용자 컴퓨터에서 tools/mfds_items_request.md대로 받음. 2026-12-18 처음).
    #      허가가 살아 있는 완제의약품 전부의 제품명·주성분(우리말·영문)·분류. 이 목록이 있으면 제품명은 이것으로 만듦
    def split_top(s):
        """주성분 칸을 '/'로 나눔. 괄호 속의 '/'(백신 균주 이름, 비율)는 나누지 않음"""
        out, depth, buf = [], 0, ""
        for ch in str(s):
            if ch in "([（":
                depth += 1
            elif ch in ")]）" and depth:
                depth -= 1
            if ch == "/" and not depth:
                out.append(buf)
                buf = ""
            else:
                buf += ch
        out.append(buf)
        return [x.strip() for x in out if x.strip()]

    files = glob.glob(os.path.join(data, "items.json")) or sorted(glob.glob(os.path.join(data, "items-*.json")))
    items, iinfo, cls_name, corp_of = [], {}, {}, {}
    for f in files:
        d = json.load(open(f, encoding="utf-8"))
        iinfo = {"fetched": d.get("fetched", ""), "total": d.get("total")}
        ix = {c: k for k, c in enumerate(d["columns"])}
        col = lambda r, c: str(r[ix[c]]) if c in ix and ix[c] < len(r) else ""
        for r in d["items"]:
            if col(r, "완제/원료") != "완제의약품" or col(r, "취소/취하") not in ("정상", ""):
                continue   # 원료의약품·한약재·의약외품과 취소·취하 품목은 뺌
            m = re.match(r"^\[(\d+)\]\s*(.+)$", col(r, "분류").strip())
            if m:
                cls_name[m.group(1)] = re.sub(r",(?=\S)", ", ", m.group(2).strip().replace(".", "·"))
            corp_of[col(r, "품목기준코드")] = col(r, "업체명")
            items.append((col(r, "품목기준코드"), re.sub(r"\s+", " ", col(r, "제품명")).strip(), col(r, "주성분"), col(r, "주성분영문"), m.group(1) if m else ""))
    all_seq = {it[0] for it in items}

    # 같은 모르는 주성분이 식약처 표기만 조금 다르게 적힌 것(2026-12-24: 우루사정300밀리그램만 '우루소데옥시콜산'이라 우루사정이 다른 약끼리로 보여 빠짐):
    # 같은 자리의 영문 표기(그 표기에 가장 많이 붙은 것)가 같고 우리말 표기도 비슷하면(SequenceMatcher 0.6 이상) 가장 많이 쓰인 표기 하나로 셈.
    # 이름만 보고 맞추지는 않음(한 글자 다른 표기 규칙은 니모디핀을 니페디핀으로 읽었음. 둘은 영문 표기가 다름)
    def ko_quiet(name, en=None):
        """ko_id와 같되 '영문 표기로 맞춘 성분' 수를 세지 않음"""
        name = re.sub(r"^(희석한|희석된|희석|묽은|농축)", "", re.sub(r"\s+", "", str(name)))
        if (name, en) not in ko_memo:
            ko_memo[(name, en)] = ko_find(name, en)
        return ko_memo[(name, en)][0]

    norm_en = lambda e: re.sub(r"[^a-z0-9]", "", debracket(e).lower())
    en_of, u_n = defaultdict(Counter), Counter()
    for seq, name, ko, en, c in items:
        kp, ep = split_top(ko), split_top(en)
        for k, part in enumerate(kp):
            e = ep[k] if len(ep) == len(kp) else ""
            key = u_key(part)[1]
            if not key or ko_quiet(part, e):
                continue
            u_n[key] += 1
            if len(norm_en(e)) >= 4:
                en_of[key][norm_en(e)] += 1
    by_e, u_merged = defaultdict(list), []
    for key, cnt in en_of.items():
        by_e[cnt.most_common(1)[0][0]].append(key)
    # 한약 처방·생약 추출물·혈액·백신·방사성 제제는 영문 표기가 틀리게 같은 것이 있어(소함흉탕연조엑스의 영문이 소청룡탕, 동결침전사람혈장과
    # 동결침전물제거혈장, 플루오르화나트륨액과 플루오르화나트륨f-18액) 한 글자만 다른 표기일 때만 하나로 셈
    STRICT = re.compile(r"엑스|틴크|추출|탕|혈장|혈액|바이러스|항원|백신|인자|세포|단백|18f|f-18")
    same = lambda h, k: (lev1(h, k) if STRICT.search(h) or STRICT.search(k) else difflib.SequenceMatcher(None, h, k).ratio() >= 0.6)
    for e, keys in sorted(by_e.items()):
        heads = []
        for key in sorted(keys, key=lambda k: (-u_n[k], k)):
            h = next((h for h in heads if same(h, key)), None)
            if h:
                u_alias[key] = h
                u_merged.append((key, h, e))
            else:
                heads.append(key)

    # 기구 이름(주사 펜·미리 채운 주사기·흡입기)을 뗀 이름. '펜'은 생물의약품 주사일 때만(라이트펜주·탐펜주는 아세트아미노펜 주사)
    DEVICE = re.compile(r"솔로스타|퀵펜|플렉스펜|플렉스터치|펜필|카트리지|프리필드|오토인젝터|센소레디|바이알|레스피맷|핸디할러|터부헬러|라피헬러|디스커스|엘립타|"
                        r"제뉴에어|에보할러|넥스트할러|네뷸|레스퓰|에어로스피어|액티베어|스피로맥스|흡입용캡슐|흡입제|흡입액|분무용현탁액")
    BIO = re.compile(r"인슐린|글루티드|글루타이드|파타이드|맙(?![가-힣])|소마트로|인터페론|셉트|트로핀|테리파라타이드|에피네프린")

    # 제품명 앞에 붙은 회사 이름을 뗌(2026-12-28: 종근당글리아티린연질캡슐 → 글리아티린). 그 품목의 업체명과 같은 말로 시작할 때만.
    # 회사 이름 전체(대한뉴팜)를 먼저 보고, 다음에 '제약·약품' 앞까지(종근당, 보령)를 봄. 태극팜시클로버는 태극제약이라 '태극'만 떼어 '팜시클로버'
    CORP_CUT = re.compile(r"(제약|약품|신약|바이오|파마|팜|헬스케어|메디칼|생명과학|산업|테크|사이언스|코리아|홀딩스|케미칼|양행).*$")
    # 회사 이름을 떼면 흔한 말이나 건강식품 이름만 남는 것(아미노 → '아미노산'을 약으로 읽음, 비타민이 → '비타민이 부족함')
    CORP_STOP = set("포인트 타이밍 울트라 프레쉬 아미노 도파민 마음정 비타민이 비타민씨 글루코사민 셀레늄 비오틴 관장약 구강청".split())
    HERB_FORM = re.compile(r"(연조엑스|건조엑스|엑스산|엑스과립|탕산|탕정|산산)$")
    HERB_RX = re.compile(re.search(r'\["한약", /(.+?)/, "", "", "한약"\]', open(PAGES[0], encoding="utf-8").read()).group(1))
    # 제품 앞에는 업체명의 일부만 붙는 회사(동아에스티의 '동아오팔몬정', 한국화이자제약의 '화이자…'). '국제약품'은 '제약' 앞까지 자르면 '국'만 남음(2026-12-28 개선 10번)
    CORP_HEAD = {"동아에스티": "동아", "국제약품": "국제", "제일헬스사이언스": "제일", "팜젠사이언스": "팜젠", "풍림무약": "풍림", "일성아이에스": "일성", "비씨월드제약": "비씨"}

    def no_corp(name, corp):
        """(회사 이름을 뗀 이름, 업체명의 일부로 뗐는지)"""
        s = stem_of(name)
        full = re.sub(r"\([^()]*\)|주식회사|유한회사|㈜|\s", "", corp).lower()
        heads = [full, CORP_CUT.sub("", full), "제이더블유" if full.startswith("제이더블유") else "", CORP_HEAD.get(full, "")]
        if full.startswith("한국") and len(full) > 4:
            heads += [full[2:], CORP_CUT.sub("", full[2:])]
        for k, h in enumerate(heads):
            if s and len(h) >= 2 and s.startswith(h):
                b = re.sub(r"^(제약|약품|신약|바이오|파마|생명|팜(?!시클로))", "", s[len(h):])
                ok = (len(re.findall(r"[가-힣]", b)) >= 3 and re.match(r"[가-힣a-z]", b) and not re.search(r"\d", b) and NAME_OK.fullmatch(b)
                      and b not in STOP and b not in CORP_STOP
                      and not PLAIN_CHEM.search(b) and not HERB_FORM.search(b) and not re.search(r"혈장|혈액|바이러스|항원|백신", b))
                return (b, k > 2) if ok else (None, False)
        return None, False

    def bare_of(name, ko):
        s = re.sub(r"\s+", "", re.split(r"[(\[{,]", unicodedata.normalize("NFKC", name))[0])
        m = DEVICE.search(s) or (re.search(r"펜(?=주|\d|$)", s) if BIO.search(ko) else None)
        if not m:
            return None
        b = s[:m.start()]
        m = re.match(r"([가-힣]{2,})\d", b)   # 노보믹스30플렉스펜주 → 노보믹스
        if m:
            b = m.group(1)
        b = re.sub(r"(?:주사액|주사|주)$", "", b).lower()
        return b if len(b) >= 2 and b not in STOP and re.fullmatch(r"[가-힣a-z]+", b) else None

    # 한약제제의 주성분 칸 끝에 붙는 말('작약/감초/이상 연조엑스로서 2.3그램')은 성분이 아님(2026-12-28)
    BLEND = re.compile(r"이상(?:수침|물)?(?:건조|연조)?엑스|(?:건조|연조)엑스로서")
    bares = []               # (기구 이름을 뗀 이름, 주성분, 분류)
    u_solo = defaultdict(Counter)   # 약국이가 모르는 주성분 → 그 성분 하나만 든 품목의 분류 수
    i_solo = defaultdict(Counter)   # 약국이가 아는 성분 → 그 성분 하나만 든 품목의 분류 수
    plains = []              # (회사 이름을 뗀 이름, 주성분, 분류)
    plains2 = []             # 업체명의 일부만 뗀 것(동아에스티 '동아오팔몬' → 오팔몬): 다른 이름을 다 만든 뒤에 빈자리만 채움(프라임클로로퀸 → 클로로퀸이 히드록시클로로퀸이 되지 않게)
    item_n, later = 0, []
    for seq, name, ko, en, c in items:
        kp, ep = split_top(ko), split_top(en)
        toks = []
        for k, part in enumerate(kp):
            if len(kp) > 1 and BLEND.match(re.sub(r"\s+", "", part)):
                continue
            t = ko_id(part, ep[k] if len(ep) == len(kp) else "") or u_tok(part)
            if t and t not in toks:
                toks.append(t)
        if not toks:
            continue
        b = bare_of(name, ko)
        if b:
            bares.append((b, frozenset(toks), c))
        if len(toks) == 1:
            (u_solo if toks[0].startswith("u:") else i_solo)[toks[0]][c] += 1
        b, part = no_corp(name, corp_of.get(seq, ""))
        if b and not any(re.search(r"18f|f-18", t) for t in toks):   # 방사성 의약품은 뺌(치약의 '플루오르화나트륨'이 F-18 주사로 읽힘)
            (plains2 if part else plains).append((b, frozenset(toks), c))
        if not stem_of(name):   # 흔한 낱말 줄기와 예전 방법으로 줄기가 안 나오는 품목은 예전 줄기를 다 만든 뒤에(2026-12-24)
            later.append((name, frozenset(toks), c))
        elif add_item(name, frozenset(toks), c):
            item_n += 1
    base["stems"] = set(stems)
    base["forms"] = {f for x in forms.values() for f in x}
    for name, toks, c in later:
        if add_item(name, toks, c):
            item_n += 1
    item_stems = set(stems)

    # 3-2) 성분별 제품 목록(products/, 2026-11-29 받음)과 식약처 낱알식별 목록의 품목. 전체 품목 목록이 있으면
    #      거기에 없는 품목(그 사이 취하·유효기간 만료)만 보고, 전체 목록에 없는 줄기만 보탬(예전에 알아보던 이름이 빠지지 않게)
    old = []
    # 품목이 든 성분별 목록: 그 목록의 성분이 들어 있다는 증거(식약처 검색 결과). 상세 화면의 성분 표기가 조금 다르면
    # (예: 아몰비카정10/40mg의 '올메사탄메독소밀') 가장 비슷한 모르는 주성분을 그 성분으로 봄
    in_lists = defaultdict(set)
    for i in ids:
        for it in (products.get(i) or {}).get("items", []):
            in_lists[it.get("itemSeq")].add(i)

    def near(tok, i):
        base = re.sub(r"(" + SALT.pattern + r")$", "", tok[2:])
        return max(difflib.SequenceMatcher(None, base, n.lower()).ratio() for n in kon[i] if n)

    known_seq = set()
    for i in ids:
        for it in (products.get(i) or {}).get("items", []):
            if it.get("itemSeq") in known_seq:
                continue   # 복합제는 성분마다의 목록에 겹쳐 나옴
            known_seq.add(it.get("itemSeq"))
            if it.get("itemSeq") in all_seq:
                continue
            toks = []
            for x in it.get("ingredients", []):
                t = ko_id(x.get("name", "")) or u_tok(x.get("name", ""))
                if t and t not in toks:
                    toks.append(t)
            for j in sorted(in_lists[it.get("itemSeq")] - set(toks)):
                cand = sorted((near(t, j), t) for t in toks if t.startswith("u:"))
                if cand and cand[-1][0] >= 0.75:
                    toks[toks.index(cand[-1][1])] = j
            if toks:
                old.append((it.get("name", ""), frozenset(toks)))

    # 낱알식별 목록의 품목명: 괄호에 적힌 성분이 모두 약국이가 아는 성분(염·수화물 표기만 다름)인 품목(2026-12-17, 500개 제한으로 빠진 품목 채움)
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

    photo = json.load(open(PHOTOS, encoding="utf-8")) if os.path.exists(PHOTOS) else {"items": [], "asOf": ""}
    for row in photo["items"]:
        name, code = row[0], row[1]
        if code in known_seq or code in all_seq:
            continue
        groups = [g for g in outer_parens(name) if g and not NOT_ING.match(g) and re.search(r"[가-힣]{2,}", g)]
        if not groups:
            continue
        parts = [x for x in re.split(r"[,+/·]", groups[0]) if x.strip()]
        got = [ko_exact(x) for x in parts]
        if got and None not in got:
            old.append((name, frozenset(got)))
    added = 0
    for name, toks in old:
        s = stem_of(name)
        if s and s not in item_stems and add_item(name, toks):
            added += 1

    def shown_of(t):
        """같은 성분의 표기 가운데 가장 짧은 것(수화물·배산 표기 없는 것). 표기를 하나로 센 성분은 가장 많이 쓰인 표기의 것에서 고르고
        끝의 함량%는 뗌(β-카로틴10%가 든 품목에 '베타카로틴20%'로 보이지 않게, 2026-12-24)"""
        c = unames[t] or unames_alias[t]
        x = min(c, key=lambda x: (len(x), -c[x]))
        return re.sub(r"\d+(?:\.\d+)?%$", "", x) or x if t in unames_alias else x

    # 줄기마다 주성분: 품목끼리 같으면 그대로. 다르면 줄기에는 함께 든 성분만 두고, 제형까지 붙인 이름(코푸정·코푸시럽)에 각자의 주성분을 둠.
    # 분류는 그 이름의 품목들이 모두 같은 분류일 때만 붙임
    one = lambda c: next(iter(c)) if len(c) == 1 else ""
    entries = {}
    for s, c in stems.items():
        sets = list(c)
        if len(sets) == 1:
            entries[s] = (sets[0], one(scls[s]))
            continue
        common = frozenset.intersection(*sets)
        if common:
            entries[s] = (common | {"u:*"}, one(scls[s]))   # *: 제품(제형)마다 다른 성분이 더 있음
        for f, cc in forms[s].items():
            fs_ = list(cc)
            v = fs_[0] if len(fs_) == 1 else frozenset.intersection(*fs_) | {"u:*"}
            if f != s and v - {"u:*"}:
                entries[f] = (v, one(fcls[s][f]))
    # 3-3) 기구 이름을 뗀 이름(2026-12-27). 이미 있는 줄기·제형 이름은 건드리지 않고, 그 이름으로 묶인 품목의 주성분이 모두 같을 때만 보탬
    taken = set(entries) | set(stems) | {f for x in forms.values() for f in x}
    bare, bcls = defaultdict(set), defaultdict(Counter)
    for b, toks, c in bares:
        bare[b].add(toks)
        bcls[b][c] += 1
    bare_named = []
    for b, sets in bare.items():
        if b in taken or len(sets) != 1:
            continue
        entries[b] = (next(iter(sets)), one(bcls[b]))
        bare_named.append(b)
    # 3-3-2) 회사 이름을 뗀 이름(2026-12-28). 이미 있는 이름은 건드리지 않고, 그 이름으로 묶인 품목의 주성분이 모두 같을 때만 보탬
    corp_named = []

    def add_corp(rows):
        bare, bcls = defaultdict(set), defaultdict(Counter)
        for b, toks, c in rows:
            if HERB_RX.search(b) and all(x.startswith("u:") for x in toks):
                continue   # 처방 이름(가미소요산·공진단)만 적으면 어느 회사 제품인지 모름 → 페이지가 '한약'으로 알아봄(FOODS). 양약 성분이 든 갈근탕플러스 등은 제품으로
            bare[b].add(toks)
            bcls[b][c] += 1
        for b, sets in bare.items():
            if b in taken or b in entries or len(sets) != 1:
                continue
            entries[b] = (next(iter(sets)), one(bcls[b]))
            corp_named.append(b)

    taken |= set(entries)
    add_corp(plains)
    # 3-4) 약국이가 모르는 주성분의 이름 자체(2026-12-27). 분류는 그 성분 하나만 든 품목의 열에 여덟 이상이 같은 분류일 때만
    gen_named = []
    kon_all = {n for v in kon_page.values() for n in v}

    def generic(t):
        """모르는 주성분의 표기에서 염·에스테르·수화물을 뗀 이름(한글 네 글자가 안 남으면 그 앞에서 멈춤)"""
        g = U_TAIL.sub("", shown_of(t)).lower()
        while True:
            h = SALT_TAIL.sub("", g)
            if h == g or len(re.findall(r"[가-힣]", h)) < 4:
                break
            g = h
        h = SALT_HEAD.sub("", g)
        return h if len(re.findall(r"[가-힣]", h)) >= 4 else g

    # 짧은 이름이 다른 성분의 긴 이름 속에 들어 있으면(세티리진 ⊂ 레보세티리진) 긴 이름도 함께 보탬: 페이지는 긴 이름부터 맞추므로 다른 성분으로 읽지 않음
    g_of = {t: generic(t) for t in unames}
    solo = set(u_solo)
    while True:
        short = {g_of[t] for t in solo}
        more = {t for t, g in g_of.items() if t not in solo and any(x != g and x in g for x in short if len(x) >= 4)}
        if not more:
            break
        solo |= more
    for t in sorted(solo, key=lambda t: (-sum(u_solo[t].values()), t)):
        c = u_solo[t]
        for g in (g_of[t],):
            if (len(re.findall(r"[가-힣]", g)) >= 4 and re.fullmatch(r"[가-힣]+(?:-[가-힣]+)*", g) and not STRICT.search(g) and not PLAIN_CHEM.search(g)
                    and g not in STOP and g not in entries and g not in taken and not any(n in g for n in kon_all)):
                top, k = c.most_common(1)[0] if c else ("", 0)
                entries[g] = (frozenset([t]), top if k >= 0.8 * sum(c.values()) else "")
                gen_named.append(g)
                break
    for g in NOT_SAME:
        t = u_tok(g)
        if t in unames and g not in entries:
            entries[g] = (frozenset([t]), one(u_solo[t]) if u_solo[t] else "")
    # 업체명의 일부만 뗀 이름은 성분 이름까지 다 넣은 뒤 빈자리만
    add_corp(plains2)
    names, mix = defaultdict(list), defaultdict(list)
    for s, (toks, c) in entries.items():
        if any(t.startswith("u:") for t in toks):
            mix[(toks, c)].append(s)
        elif not all(any(n in s for n in kon_page[i]) for i in toks):
            # 성분명이 다 들어 있는 이름(예: 명문쿠에티아핀)은 페이지가 성분명으로 알아봄. 페이지가 모르는 식약처 표기만 든 이름은
            # 제품명으로 넣음(2026-12-24: 명인피모짓의 '피모짓', 명인페르페나진의 '페르페나진'. 약국이 표기는 피모지드·퍼페나진)
            names[("+".join(sorted(toks)), c)].append(s)
    used = Counter(t for toks, _ in mix for t in toks if t.startswith("u:") and t != "u:*")
    ing = sorted(used, key=lambda t: (-used[t], t))   # 많이 쓰인 것부터(번호가 짧게)
    num = {t: str(n) for n, t in enumerate(ing)}
    num["u:*"] = "*"
    ing_names = [shown_of(t) for t in ing]   # 같은 성분의 표기 가운데 가장 짧은 것(수화물·배산 표기 없는 것)
    ck = lambda c: "|" + c if c else ""
    names_out = {k + ck(c): " ".join(sorted(v)) for (k, c), v in sorted(names.items())}
    mix_out = {"+".join(sorted(num.get(t, t) for t in toks)) + ck(c): " ".join(sorted(v)) for (toks, c), v in mix.items()}
    # 허가사항 요약(OFFICIAL)도 국내 허가 글(MFDS_LABEL)도 없는 규칙 성분의 흔한 분류(2026-12-28)
    icls = {}
    for i, c in sorted(i_solo.items()):
        top, k = c.most_common(1)[0]
        if kind_of.get(i) == "rule" and i not in lab and top and k >= 0.8 * sum(c.values()):
            icls[i] = top
    cls_out = {c: cls_name[c] for c in sorted({c for _, c in list(names) + list(mix) if c} | set(icls.values()))}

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
    src_txt = ("식약처 전체 품목 목록(" + str(iinfo.get("fetched", "")) + " 받음, 완제의약품 " + str(len(items)) + "개)" if items else "성분별 제품 목록")
    js.append("/* 식약처 분류(약효분류 번호 → 이름). 제품명 열쇠 끝의 |번호 */")
    put("MFDS_CLS", cls_out)
    js.append("/* 성분 이름만 적은 약의 식약처 분류: 허가사항 요약도 국내 허가 글도 없는 규칙 성분 id → 분류번호(그 성분 하나만 든 품목의 열에 여덟 이상이 같은 분류일 때) */")
    put("MFDS_ICLS", icls)
    js.append("/* 국내 제품명(식약처 품목명에서 제형·함량을 뗀 이름) → \"성분id+성분id|분류번호\". 주성분이 모두 약국이가 아는 성분인 품목만. "
              + src_txt + "에서 만들고, 거기 없는 예전 품목은 성분별 제품 목록과 식약처 낱알식별 목록(" + str(photo.get("asOf", "")) + ")으로 보탬 */")
    put("MFDS_NAMES", names_out)
    js.append("/* 약국이가 모르는 주성분(식약처 표기, 비율·규격 괄호만 뗌) */")
    put("MFDS_ING", ing_names)
    js.append("/* 약국이가 모르는 주성분이 든 국내 제품명 → \"성분id+MFDS_ING 번호+…|분류번호\". *는 제품(제형)마다 다른 성분이 더 있다는 뜻 */")
    put("MFDS_MIX", dict(sorted(mix_out.items())))
    js.append(END)
    block = "\n".join(js)

    pages = []
    for path in PAGES:
        page = open(path, encoding="utf-8").read()
        a, b = page.find(BEGIN), page.find(END)
        if a < 0 or b < 0 or b < a:
            sys.exit(os.path.relpath(path, ROOT) + "에 " + BEGIN + " ~ " + END + " 구간이 없습니다.")
        pages.append((path, page[:a] + block + page[b + len(END):]))
    if not dry:
        for path, page in pages:   # 두 파일 모두 구간을 찾은 뒤에 씀
            open(path, "w", encoding="utf-8").write(page)
    n = sum(len(v) for v in names.values())
    for (name, i), c in sorted(typo.items()):
        print("  표기가 한 글자 다른 성분: %s → %s (%d번)" % (name, i, c))
    for (name, i), c in sorted(by_en.items()):
        print("  영문 표기로 맞춘 성분: %s → %s (%d번)" % (name, i, c))
    for key, h, e in sorted(u_merged):
        print("  영문 표기가 같아 하나로 센 모르는 주성분: %s → %s (%s)" % (key, h, e))
    if stop_named:
        print("  줄기가 흔한 낱말이라 제형까지 붙인 이름으로 넣은 것: " + " ".join(sorted(set(stop_named))))
    if new_named:
        print("  예전 방법으로 줄기가 안 나와 새 방법으로 넣은 이름 %d개: " % len(set(new_named)) + " ".join(sorted(set(new_named))))
    if one_named:
        print("  줄기가 한 글자라 제형까지 붙인 이름으로 넣은 것: " + " ".join(sorted(set(one_named))))
    if bare_named:
        print("  기구 이름을 뗀 이름 %d개: " % len(bare_named) + " ".join(sorted(bare_named)))
    if corp_named:
        print("  회사 이름을 뗀 이름 %d개: " % len(corp_named) + " ".join(sorted(corp_named)))
    if gen_named:
        print("  모르는 주성분의 이름 %d개: " % len(gen_named) + " ".join(sorted(gen_named)))
    if show_tails:
        # 맞춘 성분명 뒤에 남은 글. 염·에스테르·수화물·함량·과립 같은 말이면 같은 성분이고, 영문 표기가 다른 물질이면 NOT_SAME에 적음
        for (w, i), c in sorted(tails.items(), key=lambda x: x[0][1]):
            rest = {(SALT.sub("", t), t, e) for t, e in c if not re.fullmatch(r"(?:[\d.,%~·\-]|\([^()]*\))*", t) and not SALT.fullmatch(t)}
            if rest:
                print("  남은 글 %s(%s): " % (w, i) + " ; ".join("%s = %s" % (t, e or "-") for _, t, e in sorted(rest)))
    if items:
        print("전체 품목 목록: 완제의약품 %d개 가운데 제품명을 만든 품목 %d개, 예전 자료에서 보탠 품목 %d개" % (len(items), item_n, added))
    print("허가사항 %d개, DUR %d개 성분, 병용금기 짝 %d개, 제품명 %d개(%d개 조합), 모르는 주성분이 든 제품명 %d개(주성분 %d개), 분류 %d개, 자료 %d KB%s"
          % (len(lab), len(dur), len(pair), n, len(names), sum(len(v) for v in mix.values()), len(ing), len(cls_out), len(block.encode()) // 1024,
             " (시험: 파일에 쓰지 않음)" if dry else ""))
    return {"names": names_out, "mix": mix_out, "ing": ing_names, "cls": cls_out}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a not in ("--dry", "--tails")]
    if len(args) != 1 or not os.path.isdir(args[0]):
        sys.exit("쓰는 법: python3 tools/mfds_build.py <data/mfds 폴더> [--dry] [--tails]  (--dry: 두 파일에 쓰지 않고 숫자만 봄)")
    main(args[0], "--dry" in sys.argv[1:], "--tails" in sys.argv[1:])
