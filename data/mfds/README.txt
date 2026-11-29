식약처 의약품 자료 (약국이용)
============================

받은 날: 2026-11-26 ~ 2026-11-29 (사용자 컴퓨터에서 여러 번 나누어 받음)
대상: tools/mfds_targets.json 의 241개 성분 (official 145, rule 74, new 22)
요청서: tools/mfds_local_request.md

모두 공개된 자료이며, 로그인이나 API 키(인증키)는 쓰지 않았습니다.
요청 사이에는 1초 넘게(1.1초) 쉬었습니다. 받은 글은 요약·번역하지 않고 원문 그대로 저장했습니다.
파일은 모두 UTF-8 JSON입니다.

폴더
----
products/<id>.json  성분별 제품 목록
labels/<id>.json    대표 제품의 허가사항 (official, new 성분만)
dur/<id>.json       DUR 정보 (241개 성분 전부)
scripts/            받을 때 쓴 프로그램 (Node.js)
summary.json        성분별로 받은 결과와 실패 목록

1. 제품 목록 (products)
-----------------------
출처: 의약품안전나라 https://nedrug.mfds.go.kr
- 의약품 검색 결과 엑셀: https://nedrug.mfds.go.kr/searchDrug/getExcel
  (상세 검색, 성분명 ingrName1에 한글 성분명. 찾지 못하면 영문 성분명 ingrEngName으로 다시 찾음.
   취소 제외 cancelYn=N)
- 제품 상세: https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetail?itemSeq=<품목기준코드>
  (원료약품 및 분량 표에서 성분별 분량·단위를 읽음)
- 찾은 품목 가운데 취소·취하된 품목(정상이 아닌 것)과 원료의약품은 뺐습니다.
- 주성분이 대상 성분명으로 시작하는 품목만 남겼습니다(복합제 포함).
  앞에 붙은 희석 표기(희석·희석한·희석된·묽은·Dilute)는 떼고 맞췄습니다(예: 묽은니트로글리세린).
- 단일 성분 먼저, 그다음 전문의약품 먼저, 그다음 허가일 순으로 정렬해 최대 500개를 저장했습니다.
  전체 개수는 total, 저장한 개수는 kept에 있습니다.
- 칸: itemSeq, name, company, type(전문/일반), ingredients[{name,amount,unit}], permitDate, url
- mfdsName: 식약처가 쓰는 성분 표기

2. 허가사항 (labels)
--------------------
- 대표 제품: 단일 성분 전문의약품 가운데 가장 먼저 허가된 정상 품목.
  없으면 단일 성분 일반의약품, 그것도 없으면 복합제 중 가장 먼저 허가된 품목(note에 적음).
- 원문: https://nedrug.mfds.go.kr/pbp/cmn/xml/drb/<품목기준코드>/EE (효능효과)
        https://nedrug.mfds.go.kr/pbp/cmn/xml/drb/<품목기준코드>/UD (용법용량)
        https://nedrug.mfds.go.kr/pbp/cmn/xml/drb/<품목기준코드>/NB (사용상의주의사항)
- 칸: efficacy, dosage, precautions[{title,text}], revised(제품 상세의 변경이력 중 가장 최근 날짜), note

3. DUR (dur)
------------
의약품안전나라의 DUR 조회 화면은 브라우저로 열어도 자료가 나오지 않아,
같은 자료를 공개하는 공공데이터포털의 한국의약품안전관리원 DUR 파일데이터(인증키 필요 없음)를 썼습니다.
- 병용금기    https://www.data.go.kr/data/15089525/fileData.do  → contraindicated_with
- 연령금기    https://www.data.go.kr/data/15089531/fileData.do  → age
- 임부금기    https://www.data.go.kr/data/15089735/fileData.do  → pregnancy
- 노인주의    https://www.data.go.kr/data/15089521/fileData.do  → elderly
- 용량주의    https://www.data.go.kr/data/15089533/fileData.do  → dose
- 투여기간주의 https://www.data.go.kr/data/15089541/fileData.do  → duration
- 효능군중복  https://www.data.go.kr/data/15089542/fileData.do  → class_duplication
- 각 파일의 영문 성분명을 쉼표·+·/·괄호로 나눈 조각이 대상 성분의 영문명으로 시작하면 그 성분으로 봤습니다(matchedBy).
  앞에 붙은 Dilute 표기는 떼고 맞췄습니다.
- 서방정 분할주의(sr_split)는 인증키 없이 받을 수 있는 공식 파일을 찾지 못해 비워 두었습니다.
- 노인주의 파일에는 사유 열이 없어 elderly의 reason이 비어 있을 수 있습니다.
- 파일이 EUC-KR이라 UTF-8로 바꿔 저장했습니다(내용은 그대로).

받은 결과
---------
- 241개 성분 모두 products/, dur/ 파일이 있고, 제품은 모두 18,497개입니다.
- 허가사항은 official·new 167개 성분 가운데 160개 성분에 있습니다.
- 아래 10개 성분은 의약품안전나라에 정상 품목이 없어 products가 비어 있습니다(summary.json의 failed).
  한글·영문 성분명 둘 다로 찾았습니다.
  cariprazine, fluvoxamine, clotiazepam, brotizolam, methadone, moclobemide, flupentixol, melitracen
    : 검색 결과가 0건
  citalopram : 에스시탈로프람(escitalopram) 제품만 나옴
  atazanavir : 취하·유효기간만료 품목만 있음
- 제품이 500개를 넘어 500개만 저장한 성분은 summary.json의 note에 적었습니다.

다시 받는 방법
--------------
  node scripts/fetch_mfds.mjs <mfds_targets.json> [id,id...]   제품 목록·허가사항 (이미 받은 성분은 건너뜀)
  sh scripts/fetch_dur_files.sh                                 DUR 파일 받기
  node scripts/build_dur.mjs <mfds_targets.json>                dur/ 만들기
  node scripts/make_summary.mjs <mfds_targets.json>             summary.json 만들기
받은 원본(검색 엑셀, 상세 페이지의 원료약품 부분, 허가사항 XML, DUR CSV)은 raw/에 두며 저장소에는 올리지 않습니다.
raw/detail에는 제품 상세 페이지 전체가 아니라 원료약품 부분만 저장했습니다.

이 자료는 약사·의사 검토를 거친 것이 아닙니다. 식약처가 공개한 원문을 옮겨 둔 것입니다.
