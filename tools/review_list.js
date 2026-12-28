/* 촉탁의·약사 검토용 목록(PDF) 만들기 (2026-12-28 사용자 요청 "모두 순차적으로 해서 다 수정해줘"의 마지막 항목)
   두 약국이 화면에 실제로 들어 있는 표에서 글과 수준을 그대로 뽑고, tools/review_evidence.json의 근거(허가사항 원문에서 확인한 자리)를 붙여 인쇄용 PDF를 만듦.
   규칙이나 글을 고치면 다시 만듦. 글이 바뀐 줄은 근거를 못 찾아 "근거 다시 확인"으로 나오고 화면에도 찍힘(원문을 다시 읽고 review_evidence.json에 새 글의 열쇠로 적음).
   쓰는 법: node tools/review_list.js <저장할.pdf> [글꼴.woff2]
   글꼴을 주지 않으면 컴퓨터에 있는 한글 글꼴을 씀. 회원 자료는 들어가지 않음 */
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const ROOT = path.join(__dirname, ".."), OUT = process.argv[2], FONT = process.argv[3];
if (!OUT){ console.error("쓰는 법: node tools/review_list.js <저장할.pdf> [글꼴.woff2]"); process.exit(1); }
const EV = JSON.parse(fs.readFileSync(path.join(__dirname, "review_evidence.json"), "utf8"));
/* 묶음 이름(약 이름을 길게 늘어놓지 않게). 구성은 부록 1에 */
const GROUP = {nsaid:"소염진통제", ssri:"SSRI·SNRI 항우울제", bzd:"벤조디아제핀계 안정제·수면제", ap:"항정신병약", raas:"혈압약(ACE 억제제·ARB)", diur:"이뇨제", statin:"고지혈증약(스타틴)", macro:"마크롤라이드 항생제", opioid:"마약성 진통제",
  dm:"당뇨약", achol:"항콜린 작용이 있는 약", acOnly:"항콜린 작용이 있는 약(항정신병약 일부 뺌)", valp:"발프로산류", anticoag:"항응고제", tca:"삼환계 항우울제", maoi:"MAO 억제제", triptan:"편두통약(트립탄)", estro:"에스트로겐이 든 피임약", ocp:"피임약", retin:"레티노이드",
  steroid:"먹거나 맞는 스테로이드", bbAll:"베타차단제(비선택)", bbSel:"베타차단제(심장 선택)", beta2:"기관지 넓히는 약", decon:"코막힘약", diet:"식욕억제제", low:"설폰요소제·인슐린", glin:"글리니드", plt:"항혈소판제", flow:"혈액순환약(프로스타글란딘)",
  ccb:"혈압약(칼슘통로차단제)", thy:"항갑상선약", mrel:"근이완제", ah1:"졸린 항히스타민제", fib:"피브레이트", cyp3:"CYP3A4를 강하게 막는 약", aed:"뇌전증약", sedative:"졸리게 하는 약", qt:"QT를 늘릴 수 있는 약", ortho:"일어설 때 혈압을 떨어뜨릴 수 있는 약", sero:"세로토닌을 늘리는 약"};
const KO = {"mefenamic acid":"메페남산", "calcium carbonate":"탄산칼슘", "ethyl loflazepate":"로플라제프산에틸", benzatropine:"벤즈트로핀", "valproic acid":"발프로산", divalproex:"디발프로엑스", "sodium valproate":"발프로산나트륨", "ethinyl estradiol":"에티닐에스트라디올", nadolol:"나돌롤",
  "st johns wort":"세인트존스워트", "vitamin k":"비타민 K", "red ginseng":"홍삼·인삼", "coenzyme q10":"코엔자임Q10", "omega 3":"오메가3", "fenofibric acid":"페노피브릭산", prednisone:"프레드니손", "magnesium oxide":"산화마그네슘", paracetamol:"아세트아미노펜"};
/* 1부: 허가사항의 말보다 수준을 세게 잡은 조합 [화면 글의 앞부분, 허가사항의 말] */
const STRONG = [["소염진통제와 혈압약·이뇨제가 겹치면", "신장 기능이 나빠지는지 지켜보도록 함"], ["심장 리듬 이상(QT 연장) 위험이", "심전도를 지켜보도록 함"], ["아스피린과 소염진통제가 겹치면", "통증을 줄이는 용량의 아스피린과는 권하지 않음, 저용량과는 위장 출혈을 지켜보도록 함"],
  ["디곡신 농도가 올라", "디곡신 농도를 재며 용량을 조절하도록 함"], ["와파린 효과가 강해져", "혈액 응고 수치(INR)를 더 자주 재도록 함"], ["리튬 혈중 농도가 올라", "리튬 농도를 더 자주 재도록 함"], ["이 항생제가 리튬 혈중 농도를", "리튬 농도를 더 자주 재도록 함"],
  ["은행잎·마늘 제제는", "그 자체로 출혈을 일으킬 수 있다고 적음"], ["이 항생제가 카르바마제핀 농도를", "카르바마제핀 농도를 지켜보도록 함"], ["야뇨증약 데스모프레신과 함께 쓰면 나트륨이 위험하게", "조심해서 함께 쓰고 나트륨 검사를 더 자주 하도록 함"]];
/* 1부: 확인할 원문이 없어 쉬운 설명을 비워 둔 약 */
const EMPTY = ["콜린알포세레이트 (글리아티린 등)", "티옥트산·알티옥트산 (치옥타시드 등)", "아세브로필린", "알리벤돌", "유데나필 (자이데나)", "미로데나필 (엠빅스)", "덱스판테놀 연고", "보툴리눔독소 주사"];

const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;"}[c]));
/* 찾는 식을 읽을 수 있는 낱말로: (?:가|나)다 → 가다·나다 */
function words(src, max){
  let s = src.replace(/\(\?<?[!=](?:[^()]|\([^()]*\))*\)/g, "").replace(/\(\?:/g, "(").replace(/\\s[?*+]?/g, " ").replace(/\\[bB]|[\^$]/g, "").replace(/\\d[+*]?/g, "숫자").replace(/\\(.)/g, "$1").replace(/\.\*\??|\[\^[^\]]*\][*+?]?/g, " ");
  const alt = t => { const out = []; let d = 0, c = ""; for (const x of t){ if (x === "(") d++; if (x === ")") d--; if (x === "|" && !d){ out.push(c); c = ""; } else c += x; } return out.concat(c); };
  const open = t => {
    const m = t.match(/\(([^()]*)\)(\??)|\[([^\]]*)\](\??)/); if (!m) return [t.replace(/(.)\?/g, "$1").replace(/ +/g, " ").trim()];
    const opts = m[1] != null ? m[1].split("|") : Array.from(m[3]).slice(0, 3);
    return opts.flatMap(o => open(t.slice(0, m.index) + o + t.slice(m.index + m[0].length)));
  };
  const l = Array.from(new Set(alt(s).flatMap(open).map(x => x.trim()).filter(Boolean)));
  if (l.some(x => /[가-힣]/.test(x))) l.splice(0, l.length, ...l.filter(x => /[가-힣]/.test(x) || /^[A-Z]{2,}/.test(x)));
  return l.slice(0, max || 12).join("·") + (l.length > (max || 12) ? " 등" : "");
}
(async () => {
  const b = await chromium.launch(), ctx = await b.newContext(), p = await ctx.newPage(), q = await ctx.newPage();
  await p.goto("file://" + path.join(ROOT, "index.html")); await q.goto("file://" + path.join(ROOT, "board/index.html")); await p.waitForTimeout(400);
  const D = await p.evaluate(() => {
    const re = x => x instanceof RegExp ? x.source : String(x), R = l => l.map(r => ({a:r.a, b:r.b, list:r.list, lv:r.lv || "", msg:r.msg}));
    const drugs = l => localData(l).drugs;
    /* 부담 겹침: 대표 약을 넣어 화면에 나오는 글을 그대로 받음 */
    const seen = new Map(), burden = l => localCheck(drugs(l)).burdens.forEach(x => seen.has(x.title) || seen.set(x.title, x.msg.split(" DUR 효능군중복")[0]));
    [["벤즈트로핀정1mg", "트리헥시페니딜정2mg"], ["리보트릴정", "자낙스정", "스틸녹스정"], ["할로페리돌정", "쎄로켈정"], ["하루날디정", "카두라엑스엘서방정"], ["리스페달정", "자이프렉사정"], ["프로작캡슐", "트리티코정"]].forEach(burden);
    /* 잰 값과 약: 값을 바꿔 넣어 화면에 나오는 글을 받음 */
    const T = todayIso(), Y = new Date(Date.parse(T) - 60 * 864e5).toISOString().slice(0, 10), meas = [];
    const m = (l, v, old) => measureCheck(drugs(l), vitalsSum((old ? [{date:Y, ...old}] : []).concat({date:T, ...v}), "165"), bgFrom([{date:T, ...v}]), T).forEach(x => meas.push({lv:x.lv, title:x.title.replace(/ \(\d+월 \d+일\)/, ""), names:x.names, msg:x.msgs.join(" ")}));
    m(["아마릴정2mg", "인데놀정10mg"], {bg:"64", bgWhen:"rand"}); m([], {bg:"50", bgWhen:"rand"}); m(["자이프렉사정"], {bg:"260", bgWhen:"rand"}); m(["다이아벡스정500mg"], {bg:"260", bgWhen:"rand"});
    m(["쎄로켈정100mg"], {sys:"86", dia:"54"}); m([], {sys:"76", dia:"44"}); m(["이팩사엑스알서방캡슐75mg"], {sys:"152", dia:"96"}); m(["노바스크정5mg"], {sys:"152", dia:"96"}); m([], {sys:"186", dia:"112"});
    m(["자이프렉사정"], {wt:"82"}, {wt:"74"}); m(["토파맥스정"], {wt:"60"}, {wt:"66"});
    const steps = (f, from, to, by) => { const o = []; for (let i = 0, v = from; v <= to; v = Math.round((from + ++i * by) * 10) / 10){ const x = f(v), k = x ? x.label : "", z = o[o.length - 1]; if (!z || z.k !== k){ if (z) z.next = v; o.push({k, lo:v, hi:v}); } else z.hi = v; } return o; };
    const range = {sys:steps(v => bpLevel(v, 65), 70, 220, 1), dia:steps(v => bpLevel(115, v), 40, 114, 1), bmi:steps(bmiLevel, 15, 40, .1), pct:/c\.pct >= 7\)/.test(measureCheck.toString()) && /c\.pct <= -5\)/.test(measureCheck.toString())};
    ["fast", "post", "rand"].forEach(w => range[w] = steps(v => bgLevel(v, w), 40, 300, 1));
    return {range, rules:R(RULES), labs:R(LABS), watch:R(WATCH), elder:R(ELDER), conds:CONDS.map(c => ({name:c.label || c.name || c.id, rules:R(c.rules)})), burdens:Array.from(seen, ([title, msg]) => ({title, msg})), meas,
      obs:OBS.map(o => ({label:o.label, red:(o.red || []).map(x => x.msg), hot:R(o.hot || []), warn:R(o.warn || []), other:o.other || "", todo:o.todo || "", ask:o.ask || ""})),
      groups:Object.entries(G).concat([["sedative", sedative], ["qt", qt], ["ortho", ortho], ["sero", sero]]),
      names:Object.fromEntries(Array.from(new Set(JSON.stringify([G, RULES, LABS, WATCH, ELDER, CONDS.map(c => c.rules), OBS.map(o => [o.hot, o.warn]), sedative, qt, ortho, sero]).match(/"[a-z][a-z0-9 -]+"/g).map(x => x.slice(1, -1)))).map(i => [i, idName(i)])),
      foods:FOODS.map(f => [f[0], f[3], f[2]]), plain:PLAIN.map(x => [re(x[1]), x[2]]), plainBy:Object.fromEntries(PLAIN.map(x => [x[0], x[2]])),
      ing:PLAIN_ING.map(r => [r[0] instanceof RegExp ? r[0].source : r[0], r[1].map(re), r[2], r[0] instanceof RegExp]), clsName:MFDS_CLS, cls:Object.entries(CLS_PLAIN).map(([k, v]) => [k, MFDS_CLS[k] || k, Array.isArray(v) ? v[0] : (PLAIN_BY[v] || [])[2] || v])};
  });
  const E = await q.evaluate(() => ({easy:EASY.map(x => [x[0].source, x[1], x[2]]), ing:Object.entries(EASY_ING).map(([k, v]) => [idName(k), v[0], v[1]]), tell:TELL_RULE.map(r => [r[0], r[1]]), rules:RULES.map(r => r.msg), conds:CONDS.map(c => c.rules.map(r => r.msg))}));
  await ctx.close();
  /* 두 약국이의 규칙 글이 같은지(다르면 목록이 한쪽만 맞음) */
  if (JSON.stringify(E.rules) !== JSON.stringify(D.rules.map(r => r.msg)) || JSON.stringify(E.conds) !== JSON.stringify(D.conds.map(c => c.rules.map(r => r.msg)))) console.log("!! 두 약국이의 규칙 글이 다름");

  const ko = id => KO[id] || D.names[id] || id, one = x => Array.isArray(x) ? x.map(ko).join("+") + " 복합제" : ko(x);
  const groups = D.groups.slice().sort((x, y) => y[1].length - x[1].length), used = new Set();
  /* 성분 줄 → 묶음 이름 + 나머지 성분 이름 */
  const drugsOf = l => {
    const has = new Set((l || []).map(x => JSON.stringify(x))), left = new Set(has), out = [];
    groups.forEach(([k, v]) => { const s = v.map(x => JSON.stringify(x)); if (v.length > 2 && s.every(x => has.has(x)) && s.some(x => left.has(x))){ out.push("<b>" + esc(GROUP[k] || k) + "</b>"); used.add(k); s.forEach(x => left.delete(x)); } });
    return out.concat(Array.from(new Set(Array.from(left, x => esc(one(JSON.parse(x))))))).join(", ");
  };
  const lost = [], docs = new Map(), foreign = [];
  /* 근거의 열쇠: 표|첫 성분|화면 글 앞 40자 */
  const id1 = l => String([].concat((l || [])[0] || "")[0] || "");
  const evid = (tag, first, msg, no) => {
    const l = EV[tag + "|" + first + "|" + msg.slice(0, 40)];
    if (!l){ lost.push(no + " " + msg.slice(0, 40)); return '<span class="re">근거 다시 확인</span>'; }
    l.forEach(([t, u]) => { const k = t.replace(/ (?:경고문|금기|경고·주의|경고|상호작용|주의|용법|이상반응|특정 환자|노인|임신|약리|환자 안내|효능|과량)$/, ""); if (u) docs.set(k, u); });
    if (l.every(([t]) => /^(?:영국|일본|스페인|프랑스) /.test(t))) foreign.push([no, l.map(x => x[0]).join(", "), msg]);
    return l.map(([t, u]) => u ? '<a href="' + esc(u) + '">' + esc(t) + "</a>" : esc(t)).join("<br>");
  };
  const LV = lv => lv ? '<span class="lv ' + ({높음:"h", 보통:"m", 참고:"l"}[lv]) + '">' + lv + "</span>" : "", BOX = '<td class="op">□ 맞음 &nbsp; □ 고침</td>';
  const table = (cols, rows) => (cols[0][0] === "번호" ? "<table class=\"no\">" : "<table>") + "<colgroup>" + cols.map(c => '<col style="width:' + c[1] + 'mm">').join("") + "</colgroup><thead><tr>" + cols.map(c => "<th>" + c[0] + "</th>").join("") + "</tr></thead><tbody>" + rows.join("") + "</tbody></table>";
  const tr = (...c) => "<tr>" + c.map(x => x === BOX ? BOX : (/^(?:<a href|<span class="re")/.test(x) ? '<td class="ev">' : "<td>") + x + "</td>").join("") + "</tr>";
  const COL = [["번호", 18], ["약", 64], ["수준", 13], ["화면에 나오는 글", 96], ["근거(허가사항에서 확인한 자리)", 46], ["의견", 40]];
  const numOf = new Map();
  const COL0 = COL.filter(c => c[0] !== "수준").map(c => c[0] === "화면에 나오는 글" ? [c[0], c[1] + 13] : c);
  const rowsOf = (list, tag, name, drugs) => list.map((r, i) => { const no = name + " " + (i + 1); numOf.set(tag + "|" + r.msg, no); return tr(...[no, drugs ? drugs(r) : drugsOf(r.list)].concat(r.lv ? [LV(r.lv)] : [], esc(r.msg), evid(tag, id1(r.a || r.list), r.msg, no), BOX)); });
  const T2 = table(COL, rowsOf(D.rules, "R", "조합", r => drugsOf(r.a) + '<div><span class="x">×</span> ' + drugsOf(r.b) + "</div>"));
  let cn = 0;
  const T3 = D.conds.map(c => "<h3>" + esc(c.name) + "</h3>" + table(COL, c.rules.map(r => { const no = "상태 " + ++cn; numOf.set("C|" + r.msg, no); return tr(no, drugsOf(r.list), LV(r.lv), esc(r.msg), evid("C", id1(r.list), r.msg, no), BOX); }))).join("") + "<h3>60대 이상</h3>" + table(COL, rowsOf(D.elder, "E", "노인"));
  const T4 = "<h3>정기 검사가 필요한 약</h3>" + table(COL0, rowsOf(D.labs, "L", "검사")) + "<h3>기분·행동 변화를 살필 약</h3>" + table(COL0, rowsOf(D.watch, "W", "기분"))
    + "<h3>같은 부담이 겹치는 약(허가사항이 아니라 일반 임상 지식으로 적음)</h3>" + table([["번호", 18], ["이런 때", 78], ["화면에 나오는 글", 141], ["의견", 40]], D.burdens.map((x, i) => tr("부담 " + (i + 1), esc(x.title), esc(x.msg), BOX)));
  /* 범위 기준: 화면의 함수(bpLevel·bmiLevel·bgLevel)에 값을 차례로 넣어 이름이 바뀌는 자리를 적음 */
  const span = l => l.filter(x => x.k).map((x, i, a) => (i === 0 && l[0] === x ? x.next + " 미만 " : i === a.length - 1 ? x.lo + " 이상 " : x.lo + "~" + x.hi + " ") + x.k).join(" · ");
  const RANGE = [["혈압", "위(수축기): " + span(D.range.sys) + "<br>아래(이완기): " + span(D.range.dia) + "<br>둘이 다르면 높은 쪽을 먼저 봄", "대한고혈압학회 2022"], ["체질량지수", span(D.range.bmi), "대한비만학회 2022"],
    ["혈당", "공복: " + span(D.range.fast) + "<br>식후 2시간: " + span(D.range.post) + "<br>식사와 무관: " + span(D.range.rand), "대한당뇨병학회 2023"], ["체중 변화", "재는 동안 7% 이상 늘거나 5% 이상 줄면 알림", "7%: FDA 허가사항의 체중 증가 기준"]];
  if (!D.range.pct) console.log("!! 체중 변화 기준(7%·5%)이 화면과 다름");
  const T5 = "<h3>범위 기준</h3>" + table([["항목", 26], ["화면에 쓰는 범위", 157], ["따른 기준", 54], ["의견", 40]], RANGE.map(r => tr(esc(r[0]), r[1], esc(r[2]), BOX)))
    + "<h3>잰 값과 약을 이어 보여 주는 글</h3>" + table([["번호", 18], ["이런 때(예)", 60], ["수준", 13], ["화면에 나오는 글", 146], ["의견", 40]], D.meas.map((x, i) => tr("측정 " + (i + 1), esc(x.title) + (x.names.length ? "<br>약: " + esc(x.names.join(", ")) : "<br>관련 약이 없어도"), LV(x.lv), esc(x.msg), BOX)));
  let on = 0;
  const T6 = table([["번호", 18], ["관찰한 말", 28], ["약", 52], ["화면에 나오는 글", 106], ["근거", 40], ["의견", 33]], D.obs.flatMap((o, i) => {
    const gen = [o.red.length ? "<b>급한 신호:</b> " + esc(o.red.join(" ")) : "", o.other ? "<b>함께 볼 원인:</b> " + esc(o.other) : "", o.todo ? "<b>먼저 해 볼 일:</b> " + esc(o.todo) : "", o.ask ? "<b>물어볼 말:</b> " + esc(o.ask) : ""].filter(Boolean).join("<br>");
    return [tr("관찰 " + (i + 1), "<b>" + esc(o.label) + "</b>", '<span class="q">약과 관계없이</span>', gen, "", BOX)].concat(o.hot.map(r => [r, "높음"]), o.warn.map(r => [r, ""]).map(x => x)).map((x, j) => j ? tr("관찰 " + (i + 1) + "-" + j, esc(o.label), drugsOf(x[0].list), (x[1] ? LV("높음") + " " : "") + esc(x[0].msg), evid("O", id1(x[0].list), x[0].msg, "관찰 " + (i + 1) + "-" + j), BOX) : x);
  }));
  const list = rows => '<div class="cols">' + rows.map(r => '<div class="r"><span>□</span><span>' + r[0] + "</span><span>" + r[1] + "</span></div>").join("") + "</div>";
  const val = v => v == null ? '<span class="q">설명 없음</span>' : Array.isArray(v) ? esc(v[0]) + (v[2] ? '<br><span class="q">그 밖에: ' + esc([].concat(v[2]).join(", ")) + "</span>" : "") : esc(D.plainBy[v] || v);
  /* 쉬운 말 줄의 조건: 식약처 분류 이름, "-" 바르거나 넣는 것이 아닌 약, "+" 그런 약, 함량을 찾는 식은 맞는 함량, 그 밖에는 줄에 적힌 말 */
  const AMT = ["0.1", "0.2", "0.5", "1", "2", "5", "10", "20", "25", "50", "75", "100", "200", "300", "400"], sure = r => { try { return new RegExp(r, "i"); } catch (e){ return null; } };
  const when = (c, isRe) => {
    let t = "";
    if (isRe){ const re = sure(c), l = re ? AMT.filter(a => re.test("약정" + a + "mg")) : []; t = /\\d/.test(c) ? l.length && l.length < AMT.length ? l.join("·") + "mg" : "함량을 모르거나 그 밖의 함량" : words(c, 6); }
    else { const k = String(c || "").match(/\d{5}/g) || []; t = k.map(x => D.clsName[x]).filter(Boolean).concat(/-/.test(c) ? ["먹거나 맞는 약"] : /\+/.test(c) ? ["바르거나 넣는 약"] : []).join(", "); }
    return t;
  };
  const ingName = r => { let n = esc(r[1].map(x => words(x, 10)).join(" + ")), w = esc(when(r[0], r[3])); if (n === "글루티·글루타"){ n = "세마글루티드·리라글루티드"; w = "제품명 없이 성분 이름만 적은 때"; } return n && w ? n + ' <span class="q">(' + w + ")</span>" : n || w; };
  const known = D.foods.filter(f => f[1]), bare = D.foods.filter(f => !f[1]);
  const T7 = "<h3>쉬운 설명을 붙인 것</h3>" + list(known.map(f => [esc(f[0]), esc(f[1])])) + "<h3>“약이 아니라 사서 먹는 건강식품”으로만 보여 주는 것</h3><p>" + esc(bare.map(f => f[0]).join(", ")) + "</p>";
  const T8 = "<h3>허가된 쓰임의 낱말 → 쉬운 말</h3>" + list(D.plain.map(x => [esc(words(x[0], 8)), esc(x[1])])) + "<h3>성분이나 제품에 따라 따로 정한 쉬운 말</h3>" + list(D.ing.map(r => [ingName(r), val(r[2])]))
    + "<h3>식약처 분류 → 쉬운 말(모르는 성분이 든 제품에 씀)</h3>" + list(D.cls.map(x => [esc(x[1]), esc(x[2])]));
  const T9 = "<h3>약 갈래별 문장</h3>" + table([["약 갈래", 34], ["무엇을 돕나요", 96], ["이럴 땐 말해 주세요", 107], ["의견", 40]], E.easy.map(x => tr(esc(words(x[0])), esc(x[1]), esc(x[2]), BOX)).concat(E.ing.map(x => tr(esc(x[0]), esc(x[1]), esc(x[2]), BOX)), E.tell.map(x => tr(esc(x[0].map(ko).join("·")), '<span class="q">쉬운 설명을 씀</span>', esc(x[1]), BOX))));
  /* 1부 */
  const small = [["번호", 20], ["약과 화면에 나오는 글", 120], ["허가사항의 말", 60], ["수준", 13], ["의견(높음이 맞을까요?)", 64]];
  const P1a = table(small, STRONG.map(([s, say]) => { const r = D.rules.find(x => x.msg.startsWith(s)); if (!r){ lost.push("1부 " + s); return ""; } return tr(numOf.get("R|" + r.msg), drugsOf(r.a) + " × " + drugsOf(r.b) + '<div class="g">' + esc(r.msg) + "</div>", esc(say), LV(r.lv), '<td class="op">□ 높음 &nbsp; □ 보통 &nbsp; □ 참고</td>'.slice(15, -5)); }));
  const crit = D.meas.filter(x => /매우 낮음|180\/110|매우 높음/.test(x.title + x.msg)).filter((x, i, a) => a.findIndex(y => y.title === x.title) === i).map(x => [x.title, x.msg]).concat(D.obs.filter(o => /많이 먹음|자살/.test(o.label)).map(o => [o.label, o.red.join(" ") + " " + o.todo]));
  const P1c = table([["이런 때", 44], ["화면에 나오는 글", 169], ["의견", 64]], crit.map(x => tr(esc(x[0]), esc(x[1]), BOX)));
  const P1e = table([["약", 80], ["회원에게 한마디로 무슨 약이라고 하면 좋을까요?", 197]], EMPTY.map(x => tr(esc(x), "&nbsp;")));
  const total = D.rules.length + cn + D.elder.length + D.labs.length + D.watch.length + D.burdens.length + D.meas.length, day = new Date().toISOString().slice(0, 10).split("-").map(Number);
  const book = Array.from(docs).sort((x, y) => x[0].localeCompare(y[0], "ko")).map(([t, u]) => '<div class="d"><a href="' + esc(u) + '">' + esc(t) + "</a></div>").join("");
  const face = FONT ? "@font-face{font-family:RV;src:url(data:font/woff2;base64," + fs.readFileSync(FONT).toString("base64") + ') format("woff2");font-weight:45 920}' : "";
  const html = '<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>약국이 검토 요청 목록</title><style>' + face + `
@page{size:A4 landscape;margin:11mm 10mm 13mm}
*{box-sizing:border-box}
body{margin:0;font:400 8.7pt/1.45 RV,"Noto Sans KR","Malgun Gothic",sans-serif;color:#111;word-break:keep-all;overflow-wrap:anywhere}
h1{font-size:20pt;font-weight:800;margin:0 0 1.5mm;letter-spacing:-.02em}
h2{font-size:14pt;font-weight:800;margin:0 0 2mm;break-before:page;break-after:avoid}
h3{font-size:10.5pt;font-weight:700;margin:4.5mm 0 1.5mm;break-after:avoid}
p{margin:0 0 2mm;max-width:235mm} ol,ul{margin:0 0 2mm;padding-left:5.5mm} li{margin:0 0 .6mm}
a{color:inherit;text-decoration:none}
table{border-collapse:collapse;width:100%;table-layout:fixed;margin:0 0 3mm}
thead{display:table-header-group} tr{break-inside:avoid} tbody tr:first-child{break-before:avoid}
th,td{border:.35pt solid #8a8a8a;padding:1.2mm 1.6mm;vertical-align:top;text-align:left}
th{background:#ececec;font-weight:700} .no td:first-child{white-space:nowrap}
.x{color:#666} td.ev{font-size:7.7pt;line-height:1.4}
.lv{display:inline-block;padding:0 1.6mm;border-radius:1mm;font-weight:700;border:.5pt solid #111;white-space:nowrap}
.lv.h{background:#111;color:#fff} .lv.l{border-color:#999;color:#555;font-weight:400}
.op{color:#555;white-space:nowrap;font-size:8pt}
.q,.sub{color:#666} .g{margin-top:.8mm;color:#333} .re{font-weight:700;text-decoration:underline}
.cols{columns:2;column-gap:7mm} .r{display:grid;grid-template-columns:4mm 50mm 1fr;gap:1.5mm;padding:.9mm 0;border-bottom:.3pt solid #bbb;break-inside:avoid}
.docs{columns:4;column-gap:5mm;font-size:8pt} .d{break-inside:avoid;padding:.35mm 0}
.gr{margin:0 0 1.6mm;break-inside:avoid;max-width:none}
.ln{display:inline-block;border-bottom:.5pt solid #444;height:5mm} .toc{columns:2;column-gap:10mm;padding-left:0;list-style:none} .toc li{break-inside:avoid}
</style><body>
<h1>약국이 검토 요청 목록</h1>
<p class="sub">` + day[0] + "년 " + day[1] + "월 " + day[2] + "일에 만듦 · 점검 규칙 " + total + "줄, 관찰 말 " + D.obs.length + `가지, 쉬운 설명과 안내문 문장</p>
<p>약국이는 정신재활시설 실무자가 회원의 약 목록을 넣으면, 살필 점과 의사·약사에게 확인할 점을 보여 주는 도구입니다. 진단하지 않고, 약을 끊거나 줄이거나 바꾸라고 하지 않습니다. 아래 글과 수준은 AI(Claude)가 허가사항 원문을 찾아 정리한 것이고, <b>아직 의사·약사의 검토를 받지 않았습니다.</b></p>
<h3>부탁드리는 것</h3>
<ol><li>수준(높음·보통·참고)이 알맞은지</li><li>글이 틀리거나, 실무자나 회원이 오해할 곳이 없는지</li><li>빠진 약이나 조합이 있는지</li></ol>
<p>맞으면 “맞음”에, 고칠 것은 “고침”에 표시하고 옆에 적어 주세요. 바쁘시면 1부(5쪽까지)만 봐 주셔도 됩니다.</p>
<p>검토하신 분 <span class="ln" style="width:52mm"></span> &nbsp; □ 의사 &nbsp; □ 약사 &nbsp;&nbsp; 날짜 <span class="ln" style="width:34mm"></span></p>
<h3>수준의 뜻</h3>
` + table([["수준", 20], ["붙이는 기준", 160], ["화면에서", 97]], [tr(LV("높음"), "허가사항의 금기, 함께 쓰지 않도록 한 것, 경고문. 또는 놓치면 크게 다칠 수 있어 실무자가 그날 확인해야 한다고 본 것", "회원 화면 맨 위와 회원 목록에 표시"), tr(LV("보통"), "허가사항의 주의, 함께 쓸 때의 용량이 따로 정해진 것, 지켜볼 부작용", "회원 화면 맨 위에 표시"), tr(LV("참고"), "알아 두면 되는 것", "목록 아래쪽에 표시")]) + `
<h3>차례</h3>
<ul class="toc"><li>1부 먼저 봐 주실 것</li><li>2부 함께 먹는 약의 조합</li><li>3부 회원의 상태와 약</li><li>4부 정기 검사, 기분·행동 변화, 겹치는 부담</li><li>5부 잰 값(혈압·체중·혈당)과 약</li><li>6부 관찰한 말과 약</li><li>7부 건강식품</li><li>8부 쉬운 한 줄 설명</li><li>9부 회원용 쉬운 안내문</li><li>부록 1 약 묶음의 구성, 부록 2 근거로 읽은 허가사항</li></ul>
<p class="sub">근거의 “FDA”는 미국 허가사항이고 날짜는 그 문서를 고친 달입니다. 국내 허가사항과 다를 수 있습니다. 식약처 DUR(병용금기·연령금기·임부금기·노인주의)은 식약처 자료를 그대로 쓰므로 이 목록에 넣지 않았습니다.</p>
<h2>1부 먼저 봐 주실 것</h2>
<h3>가. 허가사항의 말보다 수준을 세게 잡은 조합</h3>` + P1a + `
<h3>나. 응급 안내로 적은 글(허가사항이 아니라 일반 안내)</h3>` + P1c + `
<h3>다. 해외 허가사항만 보고 넣은 줄</h3>@@FOREIGN@@
<h3>라. 원문을 열지 못하고 검색 요약으로만 확인한 것</h3><p>` + esc(numOf.get("R|" + (D.rules.find(r => /^홍삼은 당뇨약/.test(r.msg)) || {}).msg) || "") + `(홍삼과 당뇨약·항응고제)과 7부의 건강식품 쉬운 설명입니다. 식약처 안내를 바로 열 수 없어 검색 결과의 요약만 보았습니다.</p>
<h3>마. 식약처 DUR에서 바꾸어 보여 주는 것</h3><p>바르거나 붙이는 소염진통제가 낀 병용금기는 “높음” 대신 “보통”으로 보여 주고, “약국이의 DUR 목록에는 제형이 없으므로, 바르거나 붙이는 약도 해당하는지 약사에게 확인”이라고 덧붙입니다. 이렇게 낮추어도 될까요? &nbsp; □ 됨 &nbsp; □ 안 됨</p>
<h3>바. 기준을 정해 주시면 넣을 것</h3>` + table([["무엇", 80], ["지금은", 97], ["정해 주실 기준", 100]], [tr("혈당이 매우 높아 그날 바로 진료해야 하는 값", "200 이상이면 모두 “높음”으로만 나옴", "&nbsp;"), tr("리튬·클로자핀 검사를 얼마 만에 하는지", "“정기적으로 검사함. 마지막 검사일을 확인”으로만 나옴", "&nbsp;")]) + `
<h3>사. 확인할 자료가 없어 쉬운 설명을 비워 둔 약</h3>` + P1e + `
<h2>2부 함께 먹는 약의 조합</h2>` + T2 + "<h2>3부 회원의 상태와 약</h2>" + T3 + "<h2>4부 정기 검사, 기분·행동 변화, 겹치는 부담</h2>" + T4 + "<h2>5부 잰 값(혈압·체중·혈당)과 약</h2>" + T5
  + "<h2>6부 관찰한 말과 약</h2><p>실무자가 ‘최근 관찰된 변화’에 적은 말을 찾아 보여 주는 글입니다(클로드 약국이에만 있음).</p>" + T6 + "<h2>7부 건강식품</h2>" + T7 + "<h2>8부 쉬운 한 줄 설명</h2><p>약 이름 밑에 나오는 한 줄입니다. 고칠 것에 표시해 주세요.</p>" + T8 + "<h2>9부 회원용 쉬운 안내문</h2><p>회원에게 인쇄해 주는 안내문의 기본 문장입니다(현황판에만 있음). 실무자가 회원마다 고쳐 쓸 수 있습니다.</p>" + T9
  + '<h2>부록 1 약 묶음의 구성</h2>@@GROUPS@@<h2>부록 2 근거로 읽은 허가사항</h2><p class="sub">화면에서 이름을 누르면 원문이 열립니다.</p><div class="docs">' + book + "</div></body></html>";
  const uniq = foreign.filter((x, i) => foreign.findIndex(y => y[2] === x[2]) === i);
  const full = html.replace("@@FOREIGN@@", () => table([["번호", 20], ["근거", 60], ["화면에 나오는 글", 133], ["의견(국내에서도 같을까요?)", 64]], uniq.map(x => tr(esc(x[0]), esc(x[1]), esc(x[2]), BOX))))
    .replace("@@GROUPS@@", () => D.groups.filter(g => used.has(g[0])).sort((x, y) => (GROUP[x[0]] || "").localeCompare(GROUP[y[0]] || "", "ko")).map(([k, v]) => '<p class="gr"><b>' + esc(GROUP[k] || k) + "</b> (" + new Set(v.map(one)).size + "): " + esc(Array.from(new Set(v.map(one))).join(", ")) + "</p>").join(""));
  const c2 = await b.newContext(), w = await c2.newPage();
  await w.setContent(full, {waitUntil:"load"}); await w.evaluate(() => document.fonts.ready);
  await w.pdf({path:OUT, preferCSSPageSize:true, printBackground:true, displayHeaderFooter:true, headerTemplate:"<span></span>", footerTemplate:'<div style="width:100%;font:7pt sans-serif;color:#555;text-align:right;padding:0 10mm"><span class="pageNumber"></span> / <span class="totalPages"></span></div>', margin:{top:"11mm", bottom:"13mm", left:"10mm", right:"10mm"}});
  if (process.argv[4]) fs.writeFileSync(process.argv[4], full);
  await b.close();
  const left = [...new Set(full.replace(/<style>[\s\S]*?<\/style>/, "").replace(/<[^>]+>/g, " ").match(/[a-z]{4,}(?: [a-z]{3,})*/g) || [])].filter(x => !/^(?:nbsp|https?|amp|quot)/.test(x));
  console.log("규칙 " + total + "줄, 근거 문서 " + docs.size + "개, 해외 자료만 본 줄 " + uniq.length + "개" + (lost.length ? "\n!! 근거를 다시 확인할 줄 " + lost.length + "개:\n  " + lost.join("\n  ") : "") + (left.length ? "\n영어로 남은 말: " + left.slice(0, 40).join(", ") : ""));
})();
