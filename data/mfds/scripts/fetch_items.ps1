<#
fetch_items.ps1
의약품안전나라(nedrug.mfds.go.kr) 의약품 검색의 엑셀 내려받기로, 허가가 살아 있는(정상) 전체 품목 목록 items.json을 만든다.
요청서: tools/mfds_items_request.md (main 가지)

쓰는 법 (Windows PowerShell 5.1과 Windows에 들어 있는 curl.exe만 씀. 따로 설치할 것 없음)
  powershell -NoProfile -ExecutionPolicy Bypass -File data\mfds\scripts\fetch_items.ps1
  -Root <폴더>     기본값은 이 파일의 위 폴더(data/mfds). 원본 엑셀은 <Root>\raw\items\, 결과는 <Root>\items.json
  -MaxChunk 8000   한 번에 받는 최대 건수
  -From, -To       허가일 범위 (기본 1970-01-01 ~ 오늘. 시작일을 1970년보다 앞으로 넣으면 사이트가 0건으로 답한다)

하는 일
  1. 제품명·성분 등 다른 조건 없이 취소/취하구분 '정상'(cancelCode=0)으로 찾아 검색 화면의 전체 건수(total)를 적는다.
     요청서의 cancelYn=N이 지금도 듣는지 보려고, 조건 없이 찾은 건수와 cancelYn=N 건수도 함께 적는다.
  2. 허가일 기간을 반씩 나누어 한 조각이 MaxChunk건 이하가 되게 한다. 나눈 결과는 raw\items\plan.json.
  3. 조각마다 엑셀을 받아 raw\items\<시작일>_<종료일>.xlsx로 둔다. 이미 받은 조각(품목 수가 맞는 것)은 건너뛴다.
     엑셀의 품목 수가 검색 화면 건수와 다르면 그 조각을 반으로 나누어 다시 받는다.
  4. 품목기준코드로 겹침을 없애고 total과 견준다. 취소/취하가 '정상'이 아닌 줄과 완제/원료가 '원료의약품'인 줄을 뺀다.
  5. 엑셀에는 의약품의 약효분류가 없으므로(품목분류 칸은 의약외품에만 값이 있음), 검색 화면의 분류번호 고르기 목록(sClassNo)에
     있는 번호마다 같은 조건으로 따로 찾아 '분류' 칸을 붙인다. 원본은 raw\items\class\<분류번호>_<시작일>_<종료일>.xlsx.
     이 검색은 고른 번호에 딱 맞는 품목만 찾는다(윗번호로 찾아도 아랫번호 품목은 나오지 않는다).
  6. 첨가제·표준코드명 칸만 빼고 나머지 칸을 원문 그대로 items.json에 둔다(품목기준코드 순, 값은 모두 글자).
     40MB를 넘으면 items-1.json, items-2.json …으로 나눈다.
  7. products\*.json(지난번 성분별 자료)이 있으면 확인 결과를 찍는다.
- 요청 사이에는 1.1초 넘게 쉰다. 접속 차단(HTTP 403/429)·보안문자·연속 오류가 나면 멈춘다(종료 코드 3).
- 로그: <Root>\raw\fetch_items.log
#>
param(
  [string]$Root = '',
  [int]$MaxChunk = 8000,
  [string]$From = '1970-01-01',
  [string]$To = ''
)

$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = Split-Path -Parent $PSScriptRoot }
if (-not $To) { $To = (Get-Date).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture) }
[void](New-Item -ItemType Directory -Force $Root)
$Root = (Resolve-Path $Root).Path
$Inv = [Globalization.CultureInfo]::InvariantCulture
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$Base = 'https://nedrug.mfds.go.kr'
$Source = "$Base/searchDrug/getExcel"
$UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
$GapMs = 1100
$DropColumns = @('첨가제', '표준코드명')
$NeedColumns = @('품목기준코드', '제품명', '업체명', '전문의약품', '주성분', '주성분영문', '허가일', '취소/취하', '완제/원료')
$SplitBytes = 40MB
$RawDir = Join-Path $Root 'raw\items'
[void](New-Item -ItemType Directory -Force $RawDir)
$LogFile = Join-Path $Root 'raw\fetch_items.log'
$PlanFile = Join-Path $RawDir 'plan.json'
$SearchBase = 'searchYn=true&page=1&searchDivision=detail'
# 엑셀 내려받기 '조회값'(검색 결과 그대로). 화면은 조회값을 10,000건까지만 내려 준다.
$ExcelTail = '&ExcelRowdata=0&ExcelRowdata1=0&ExcelRowdata2=0&ExcelRowdataSB=0&excelSearchCnt=10000'

# ---------- xlsx 읽기와 JSON 쓰기 (C#) ----------
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$refs = @([System.IO.Compression.ZipArchive].Assembly.Location, [System.IO.Compression.ZipFile].Assembly.Location, [System.Xml.XmlReader].Assembly.Location)
Add-Type -ReferencedAssemblies $refs -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Xml;

public static class MfdsItems
{
    static int ColIndex(string r)
    {
        int n = 0;
        foreach (char ch in r)
        {
            if (ch >= 'A' && ch <= 'Z') n = n * 26 + (ch - 'A' + 1);
            else break;
        }
        return n - 1;
    }

    static void Put(List<string> row, int col, string v)
    {
        if (row == null) return;
        if (col < 0) col = row.Count;
        while (row.Count < col) row.Add("");
        if (row.Count == col) row.Add(v); else row[col] = v;
    }

    static bool IsText(XmlNodeType t)
    {
        return t == XmlNodeType.Text || t == XmlNodeType.CDATA || t == XmlNodeType.Whitespace || t == XmlNodeType.SignificantWhitespace;
    }

    static List<string> ReadShared(ZipArchive z)
    {
        var list = new List<string>();
        var e = z.GetEntry("xl/sharedStrings.xml");
        if (e == null) return list;
        using (var s = e.Open())
        using (var xr = XmlReader.Create(s))
        {
            StringBuilder sb = null; bool inT = false; int rph = 0;
            while (xr.Read())
            {
                if (xr.NodeType == XmlNodeType.Element)
                {
                    if (xr.LocalName == "si") { if (xr.IsEmptyElement) list.Add(""); else sb = new StringBuilder(); }
                    else if (xr.LocalName == "rPh") { if (!xr.IsEmptyElement) rph++; }
                    else if (xr.LocalName == "t") inT = !xr.IsEmptyElement && rph == 0;
                }
                else if (xr.NodeType == XmlNodeType.EndElement)
                {
                    if (xr.LocalName == "si") { list.Add(sb == null ? "" : sb.ToString()); sb = null; }
                    else if (xr.LocalName == "rPh") rph--;
                    else if (xr.LocalName == "t") inT = false;
                }
                else if (inT && sb != null && IsText(xr.NodeType)) sb.Append(xr.Value);
            }
        }
        return list;
    }

    static string Value(string type, StringBuilder text, StringBuilder val, List<string> shared)
    {
        if (type == "s")
        {
            int i;
            return int.TryParse(val.ToString(), out i) && i >= 0 && i < shared.Count ? shared[i] : "";
        }
        if (text.Length > 0 || type == "inlineStr") return text.ToString();
        return val.ToString();
    }

    // 첫 시트의 모든 줄을 칸 위치대로 읽는다(첫 줄은 칸 이름). 글자는 고치지 않는다.
    public static List<string[]> ReadXlsx(string path)
    {
        var rows = new List<string[]>();
        using (var z = ZipFile.OpenRead(path))
        {
            var shared = ReadShared(z);
            var e = z.GetEntry("xl/worksheets/sheet1.xml");
            if (e == null) throw new Exception("xl/worksheets/sheet1.xml not found");
            using (var s = e.Open())
            using (var xr = XmlReader.Create(s))
            {
                List<string> row = null; int col = -1; string type = null;
                var text = new StringBuilder(); var val = new StringBuilder();
                bool inCell = false, inT = false, inV = false; int rph = 0;
                while (xr.Read())
                {
                    if (xr.NodeType == XmlNodeType.Element)
                    {
                        string name = xr.LocalName;
                        if (name == "row")
                        {
                            row = new List<string>();
                            if (xr.IsEmptyElement) { rows.Add(row.ToArray()); row = null; }
                        }
                        else if (name == "c")
                        {
                            string r = xr.GetAttribute("r");
                            type = xr.GetAttribute("t");
                            col = r != null ? ColIndex(r) : (row == null ? 0 : row.Count);
                            text.Length = 0; val.Length = 0;
                            if (xr.IsEmptyElement) Put(row, col, ""); else inCell = true;
                        }
                        else if (name == "rPh") { if (!xr.IsEmptyElement) rph++; }
                        else if (name == "t") inT = inCell && rph == 0 && !xr.IsEmptyElement;
                        else if (name == "v") inV = inCell && !xr.IsEmptyElement;
                    }
                    else if (xr.NodeType == XmlNodeType.EndElement)
                    {
                        string name = xr.LocalName;
                        if (name == "row") { if (row != null) rows.Add(row.ToArray()); row = null; }
                        else if (name == "c") { Put(row, col, Value(type, text, val, shared)); inCell = false; }
                        else if (name == "rPh") rph--;
                        else if (name == "t") inT = false;
                        else if (name == "v") inV = false;
                    }
                    else if (IsText(xr.NodeType))
                    {
                        if (inT) text.Append(xr.Value); else if (inV) val.Append(xr.Value);
                    }
                }
            }
        }
        return rows;
    }

    public static int UniqueCount(List<string[]> rows, int col)
    {
        var seen = new Dictionary<string, bool>(StringComparer.Ordinal);
        for (int i = 1; i < rows.Count; i++)
        {
            var r = rows[i];
            seen[col >= 0 && col < r.Length ? r[col] : ""] = true;
        }
        return seen.Count;
    }

    static bool IsDigits(string s)
    {
        if (string.IsNullOrEmpty(s)) return false;
        foreach (char ch in s) if (ch < '0' || ch > '9') return false;
        return true;
    }

    static int CompareCode(string a, string b)
    {
        bool da = IsDigits(a), db = IsDigits(b);
        if (da && db)
        {
            string ta = a.TrimStart('0'), tb = b.TrimStart('0');
            if (ta.Length != tb.Length) return ta.Length.CompareTo(tb.Length);
            int c = string.CompareOrdinal(ta, tb);
            if (c != 0) return c;
        }
        else if (da != db) return da ? -1 : 1;
        return string.CompareOrdinal(a, b);
    }

    public static void SortRows(List<string[]> rows, int col)
    {
        rows.Sort(delegate (string[] x, string[] y)
        {
            return CompareCode(col < x.Length ? x[col] : "", col < y.Length ? y[col] : "");
        });
    }

    public static string Json(string s)
    {
        if (s == null) s = "";
        var sb = new StringBuilder(s.Length + 2);
        sb.Append('"');
        foreach (char ch in s)
        {
            switch (ch)
            {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                case '\b': sb.Append("\\b"); break;
                case '\f': sb.Append("\\f"); break;
                default:
                    if (ch < ' ') sb.Append("\\u").Append(((int)ch).ToString("x4"));
                    else sb.Append(ch);
                    break;
            }
        }
        return sb.Append('"').ToString();
    }

    public static string JsonList(string[] items)
    {
        var sb = new StringBuilder("[");
        for (int i = 0; i < items.Length; i++)
        {
            if (i > 0) sb.Append(", ");
            sb.Append(Json(items[i]));
        }
        return sb.Append(']').ToString();
    }

    // idx 칸들의 값 뒤에 extra(분류)를 붙인 JSON 배열 한 줄
    public static string JsonRow(string[] row, int[] idx, string extra)
    {
        var sb = new StringBuilder("[");
        foreach (int k in idx) sb.Append(Json(k >= 0 && k < row.Length ? row[k] : "")).Append(", ");
        return sb.Append(Json(extra)).Append(']').ToString();
    }

    // cols 칸 값의 조합마다 줄 수를 센다. 빈 값은 empty로 적고, 여러 칸은 sep으로 잇는다.
    public static Dictionary<string, int> Tally(List<string[]> rows, int[] cols, string empty, string sep)
    {
        var t = new Dictionary<string, int>();
        foreach (var r in rows)
        {
            var v = new string[cols.Length];
            for (int i = 0; i < cols.Length; i++)
            {
                string x = cols[i] >= 0 && cols[i] < r.Length ? r[cols[i]] : "";
                v[i] = x.Length > 0 ? x : empty;
            }
            string key = string.Join(sep, v);
            int n;
            t.TryGetValue(key, out n);
            t[key] = n + 1;
        }
        return t;
    }
}
'@

# ---------- 기록, 멈춤 ----------
function Write-Log([string]$s) {
  Write-Host $s
  [IO.File]::AppendAllText($LogFile, (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss', $Inv) + ' ' + $s + "`n", $Utf8)
}
function Stop-Fetch([string]$why) {
  Write-Log "멈춤: $why"
  exit 3
}
function Format-Day([datetime]$d) { $d.ToString('yyyy-MM-dd', $Inv) }
function Read-Day([string]$s) { [datetime]::ParseExact($s, 'yyyy-MM-dd', $Inv) }
function Get-Cell($r, [int]$i) { if ($i -ge 0 -and $i -lt $r.Length) { $r[$i] } else { '' } }

# ---------- 요청 (curl.exe) ----------
$script:lastAt = [datetime]::MinValue
$script:errStreak = 0
function Invoke-Nedrug([string]$path, [string]$body, [string]$out, [switch]$Excel) {
  for ($attempt = 1; ; $attempt++) {
    $wait = $GapMs - ((Get-Date) - $script:lastAt).TotalMilliseconds
    if ($wait -gt 0) { Start-Sleep -Milliseconds ([int][math]::Ceiling($wait)) }
    $part = "$out.part"; $err = "$out.err"
    Remove-Item $part, $err -Force -ErrorAction SilentlyContinue
    $ca = @('-s', '-S', '--max-time', '900', '-A', $UA, '-e', "$Base/searchDrug", '-o', $part, '--stderr', $err, '-w', '%{http_code}')
    if ($body) { $ca += @('-H', 'Content-Type: application/x-www-form-urlencoded', '--data-raw', $body) }
    $code = & curl.exe @ca ($Base + $path)
    $cx = $LASTEXITCODE
    $script:lastAt = Get-Date
    $bytes = if (Test-Path $part) { [IO.File]::ReadAllBytes($part) } else { New-Object byte[] 0 }
    if ($code -eq '403' -or $code -eq '429') { Stop-Fetch "접속 차단(HTTP $code): $path" }
    $isZip = $bytes.Length -ge 4 -and $bytes[0] -eq 0x50 -and $bytes[1] -eq 0x4B -and $bytes[2] -eq 3 -and $bytes[3] -eq 4
    if (-not $isZip -and $bytes.Length -gt 0) {
      $head = $Utf8.GetString($bytes, 0, [math]::Min($bytes.Length, 20000))
      if ($head -match '(?i)captcha|보안문자|자동입력\s*방지') { Stop-Fetch "보안문자 요구: $path" }
    }
    if ($cx -eq 0 -and $code -eq '200' -and $bytes.Length -gt 0 -and ($isZip -or -not $Excel)) {
      $script:errStreak = 0
      Move-Item -Force $part $out
      Remove-Item $err -Force -ErrorAction SilentlyContinue
      return $true
    }
    $script:errStreak++
    $msg = if (Test-Path $err) { ([IO.File]::ReadAllText($err) -replace '\s+', ' ').Trim() } else { '' }
    Write-Log ("  오류 (curl {0}, HTTP {1}, {2}바이트, {3}번째) {4} {5}" -f $cx, $code, $bytes.Length, $attempt, $path, $msg)
    if ($script:errStreak -ge 8) { Stop-Fetch "오류가 계속됨: $path" }
    if ($attempt -ge 3) { return $false }
    Start-Sleep -Seconds (5 * $attempt)
  }
}

# ---------- 검색 건수 ----------
# 취소/취하구분 '정상'을 허가일 기간($a~$b)과 분류번호($cls)로 좁히는 검색 조건. 빈 값이면 그 조건은 쓰지 않는다.
function Get-Query([string]$a, [string]$b, [string]$cls) {
  $q = "$SearchBase&cancelCode=0"
  if ($cls) { $q += "&sClassNo=$cls" }
  if ($a) { $q += "&startPermitDate=$a&endPermitDate=$b" }
  $q
}
function Get-Count([string]$q) {
  $f = Join-Path $RawDir '_search.html'
  if (-not (Invoke-Nedrug "/searchDrug?$q" '' $f)) { Stop-Fetch "검색 화면을 받지 못함: $q" }
  $h = [IO.File]::ReadAllText($f, $Utf8)
  $m = [regex]::Match($h, 'id="excelCnt"[^>]*?value="([0-9]*)"')
  $s = [regex]::Match($h, '총 <strong>([0-9,]+)</strong>')
  if (-not $m.Success -and -not $s.Success) { Stop-Fetch "검색 건수를 읽지 못함: $q" }
  $e = if ($m.Success -and $m.Groups[1].Value) { [int]$m.Groups[1].Value } else { 0 }
  if (-not $s.Success) { return $e }
  $n = [int]($s.Groups[1].Value -replace ',', '')
  if ($m.Success -and $n -ne $e) { Write-Log "  주의: 화면 건수 $n, excelCnt $e ($q)" }
  $n
}

# ---------- 허가일 기간 나누기 ----------
# 분류번호 $cls(없으면 '')의 $a~$b 기간 $n건을, MaxChunk건 이하인 조각이 될 때까지 반씩 나누어 $list에 넣는다.
function Split-Range($list, [string]$cls, [datetime]$a, [datetime]$b, [int]$n) {
  if ($n -eq 0) { return }
  if ($n -le $MaxChunk) {
    [void]$list.Add(@{ start = (Format-Day $a); end = (Format-Day $b); count = $n; excelRows = $null })
    return
  }
  if ($a -ge $b) { Stop-Fetch ("허가일 {0} 하루에 {1}건이라 허가일로는 더 나눌 수 없음" -f (Format-Day $a), $n) }
  $mid = $a.AddDays([math]::Floor(($b - $a).TotalDays / 2))
  $n1 = Get-Count (Get-Query (Format-Day $a) (Format-Day $mid) $cls)
  $n2 = Get-Count (Get-Query (Format-Day $mid.AddDays(1)) (Format-Day $b) $cls)
  Write-Log ("  {0} ~ {1}: {2}건 = {3} + {4}" -f (Format-Day $a), (Format-Day $b), $n, $n1, $n2)
  if ($n1 + $n2 -ne $n) { Write-Log '  주의: 나눈 두 조각의 합이 다름' }
  Split-Range $list $cls $a $mid $n1
  Split-Range $list $cls $mid.AddDays(1) $b $n2
}

function Save-Plan {
  $o = [ordered]@{
    created = $plan.created; from = $plan.from; to = $plan.to; maxChunk = $plan.maxChunk
    all = $plan.all; cancelYnN = $plan.cancelYnN; total = $plan.total; dated = $plan.dated
    chunks = @($plan.chunks | ForEach-Object { [ordered]@{ start = $_.start; end = $_.end; count = $_.count; excelRows = $_.excelRows } })
  }
  [IO.File]::WriteAllText($PlanFile, (ConvertTo-Json $o -Depth 5), $Utf8)
}

Write-Log "=== fetch_items 시작 (Root: $Root)"
if (Test-Path $PlanFile) {
  $p = [IO.File]::ReadAllText($PlanFile, $Utf8) | ConvertFrom-Json
  $plan = @{ created = $p.created; from = $p.from; to = $p.to; maxChunk = [int]$p.maxChunk; all = [int]$p.all
    cancelYnN = [int]$p.cancelYnN; total = [int]$p.total; dated = [int]$p.dated; chunks = New-Object System.Collections.ArrayList }
  foreach ($c in @($p.chunks)) { [void]$plan.chunks.Add(@{ start = $c.start; end = $c.end; count = [int]$c.count; excelRows = $c.excelRows }) }
  Write-Log "지난번에 나눈 계획을 다시 씀: 조각 $($plan.chunks.Count)개, total $($plan.total) ($($plan.created))"
} else {
  Write-Log '검색 건수 세기'
  $all = Get-Count $SearchBase
  $yn = Get-Count "$SearchBase&cancelYn=N"
  $total = Get-Count (Get-Query '' '')
  Write-Log "  조건 없음 $all, cancelYn=N $yn, 정상(cancelCode=0) $total"
  $dated = Get-Count (Get-Query $From $To)
  Write-Log "  정상 가운데 허가일 $From ~ $To : $dated"
  $list = New-Object System.Collections.ArrayList
  Split-Range $list '' (Read-Day $From) (Read-Day $To) $dated
  $plan = @{ created = (Format-Day (Get-Date)); from = $From; to = $To; maxChunk = $MaxChunk; all = $all
    cancelYnN = $yn; total = $total; dated = $dated; chunks = $list }
  Save-Plan
  Write-Log "조각 $($plan.chunks.Count)개로 나눔"
}

# ---------- 조각마다 엑셀 받기 ----------
function Get-Rows([string]$f) {
  try { return , ([MfdsItems]::ReadXlsx($f)) }
  catch { Write-Log "  엑셀을 읽지 못함: $f ($($_.Exception.Message))"; return $null }
}
function Measure-Items($rows) {
  if ($null -eq $rows -or $rows.Count -lt 1) { return -1 }
  $ic = [Array]::IndexOf($rows[0], '품목기준코드')
  if ($ic -lt 0) { return -1 }
  [MfdsItems]::UniqueCount($rows, $ic)
}

# $set.chunks의 조각을 차례로 받아 @{ file; rows } 목록을 돌려준다. 이미 받은 조각(품목 수가 맞는 것)은 건너뛴다.
# 엑셀의 품목 수가 검색 화면 건수와 다르면 반으로 나누어 다시 받고, $set.chunks를 실제로 받은 조각으로 바꾼다.
function Receive-Set($set, [string]$cls, [string]$dir, [string]$prefix, [scriptblock]$save) {
  $queue = New-Object System.Collections.ArrayList
  foreach ($c in $set.chunks) { [void]$queue.Add($c) }
  $done = New-Object System.Collections.ArrayList
  $got = New-Object System.Collections.ArrayList
  while ($queue.Count -gt 0) {
    $c = $queue[0]; $queue.RemoveAt(0)
    $key = '{0}{1}_{2}' -f $prefix, $c.start, $c.end
    $f = Join-Path $dir "$key.xlsx"
    $rows = $null; $u = -1
    if (Test-Path $f) { $rows = Get-Rows $f; $u = Measure-Items $rows }
    $had = ($u -eq $c.count)
    if (-not $had) {
      if (-not (Invoke-Nedrug '/searchDrug/getExcel' ((Get-Query $c.start $c.end $cls) + $ExcelTail) $f -Excel)) { Stop-Fetch "엑셀을 받지 못함: $key" }
      $rows = Get-Rows $f; $u = Measure-Items $rows
    }
    Write-Log ('  {0}: 검색 화면 {1}건, 엑셀 품목 {2}개{3}' -f $key, $c.count, $u, $(if ($had) { ' (이미 받음)' } else { '' }))
    if ($u -eq $c.count) {
      $c.excelRows = $rows.Count - 1
      [void]$done.Add($c); [void]$got.Add(@{ file = $f; rows = $rows })
      $set.chunks = New-Object System.Collections.ArrayList
      foreach ($x in $done) { [void]$set.chunks.Add($x) }
      foreach ($x in $queue) { [void]$set.chunks.Add($x) }
      if (-not $had) { & $save }
      continue
    }
    $a = Read-Day $c.start; $b = Read-Day $c.end
    if ($a -ge $b) { Stop-Fetch "하루 조각($key)의 엑셀 품목 수가 검색 화면 건수와 다름" }
    $mid = $a.AddDays([math]::Floor(($b - $a).TotalDays / 2))
    $s1 = Format-Day $a; $e1 = Format-Day $mid; $s2 = Format-Day $mid.AddDays(1); $e2 = Format-Day $b
    $c1 = @{ start = $s1; end = $e1; count = (Get-Count (Get-Query $s1 $e1 $cls)); excelRows = $null }
    $c2 = @{ start = $s2; end = $e2; count = (Get-Count (Get-Query $s2 $e2 $cls)); excelRows = $null }
    Write-Log ('  건수가 달라 반으로 나누어 다시 받음: {0} = {1} + {2}' -f $c.count, $c1.count, $c2.count)
    Remove-Item $f -Force -ErrorAction SilentlyContinue
    if ($c2.count -gt 0) { $queue.Insert(0, $c2) }
    if ($c1.count -gt 0) { $queue.Insert(0, $c1) }
  }
  return , $got
}

$parts = Receive-Set $plan '' $RawDir '' { Save-Plan }
if ($parts.Count -eq 0) { Stop-Fetch '받은 조각이 없음' }

# ---------- 합치기, 겹침 없애기, 거르기 ----------
$header = $null; $iCode = -1
$dict = New-Object 'System.Collections.Generic.Dictionary[string,string[]]'
$dups = 0; $dupDiff = 0
$firstAt = [datetime]::MaxValue; $lastAt = [datetime]::MinValue
foreach ($part in $parts) {
  $t = (Get-Item $part.file).LastWriteTime
  if ($t -lt $firstAt) { $firstAt = $t }
  if ($t -gt $lastAt) { $lastAt = $t }
  $rows = $part.rows
  if ($null -eq $header) { $header = [string[]]$rows[0]; $iCode = [Array]::IndexOf($header, '품목기준코드') }
  elseif (($rows[0] -join "`t") -ne ($header -join "`t")) { Stop-Fetch "조각마다 엑셀 칸 이름이 다름: $($part.file)" }
  for ($i = 1; $i -lt $rows.Count; $i++) {
    $r = $rows[$i]
    $k = Get-Cell $r $iCode
    $prev = $null
    if ($dict.TryGetValue($k, [ref]$prev)) { $dups++; if (($prev -join "`t") -ne ($r -join "`t")) { $dupDiff++ } }
    else { $dict.Add($k, $r) }
  }
}
$unique = $dict.Count
$iCancel = [Array]::IndexOf($header, '취소/취하'); $iMat = [Array]::IndexOf($header, '완제/원료')
$iKind = [Array]::IndexOf($header, '품목구분'); $iEtc = [Array]::IndexOf($header, '전문의약품')
$iCls = [Array]::IndexOf($header, '품목분류'); $iName = [Array]::IndexOf($header, '제품명'); $iIngr = [Array]::IndexOf($header, '주성분')
$keep = New-Object 'System.Collections.Generic.List[string[]]'
$notNormal = 0; $rawMat = 0
foreach ($r in $dict.Values) {
  if ((Get-Cell $r $iCancel) -ne '정상') { $notNormal++; continue }
  if ((Get-Cell $r $iMat) -eq '원료의약품') { $rawMat++; continue }
  $keep.Add($r)
}
[MfdsItems]::SortRows($keep, $iCode)

# ---------- 분류(약효분류) 붙이기 ----------
$ClassDir = Join-Path $RawDir 'class'
[void](New-Item -ItemType Directory -Force $ClassDir)
$ClassPlanFile = Join-Path $ClassDir 'plan.json'
function Save-ClassPlan {
  $o = [ordered]@{ created = $cplan.created; total = $cplan.total; classes = @($cplan.classes | ForEach-Object {
    [ordered]@{ code = $_.code; label = $_.label; count = $_.count
      chunks = @($_.chunks | ForEach-Object { [ordered]@{ start = $_.start; end = $_.end; count = $_.count; excelRows = $_.excelRows } }) } }) }
  [IO.File]::WriteAllText($ClassPlanFile, (ConvertTo-Json $o -Depth 6), $Utf8)
}
if (Test-Path $ClassPlanFile) {
  $p = [IO.File]::ReadAllText($ClassPlanFile, $Utf8) | ConvertFrom-Json
  $cplan = @{ created = $p.created; total = [int]$p.total; classes = New-Object System.Collections.ArrayList }
  foreach ($x in @($p.classes)) {
    $list = New-Object System.Collections.ArrayList
    foreach ($y in @($x.chunks)) { [void]$list.Add(@{ start = $y.start; end = $y.end; count = [int]$y.count; excelRows = $y.excelRows }) }
    [void]$cplan.classes.Add(@{ code = $x.code; label = $x.label; count = [int]$x.count; chunks = $list })
  }
} else {
  # 전체를 받는 사이 건수가 바뀌지 않았는지 다시 세고, 그 화면에서 분류번호 목록을 읽는다. count -1은 아직 세지 않은 분류.
  $again = Get-Count (Get-Query $plan.from $plan.to '')
  if ($again -ne $plan.dated) { Write-Log "  주의: 전체를 받는 사이 검색 화면 건수가 $($plan.dated)건에서 $($again)건으로 바뀜" }
  $cplan = @{ created = (Format-Day (Get-Date)); total = $again; classes = New-Object System.Collections.ArrayList }
  $html = [IO.File]::ReadAllText((Join-Path $RawDir '_search.html'), $Utf8)
  $sel = [regex]::Match($html, '(?s)<select[^>]*id="sClassNo"[^>]*>(.*?)</select>').Groups[1].Value
  foreach ($m in [regex]::Matches($sel, '(?s)<option[^>]*value="([^"]+)"[^>]*>(.*?)</option>')) {
    [void]$cplan.classes.Add(@{ code = $m.Groups[1].Value; label = [Net.WebUtility]::HtmlDecode($m.Groups[2].Value).Trim()
      count = -1; chunks = New-Object System.Collections.ArrayList })
  }
  if ($cplan.classes.Count -eq 0) { Stop-Fetch '검색 화면에서 분류번호 고르기 목록을 찾지 못함' }
}
Write-Log "분류번호 $($cplan.classes.Count)개마다 따로 찾기"
$classOf = New-Object 'System.Collections.Generic.Dictionary[string,string]'
$multi = 0; $notInMain = 0; $classSum = 0; $usedClasses = 0
foreach ($kc in $cplan.classes) {
  if ($kc.count -lt 0) {
    $n = Get-Count (Get-Query $plan.from $plan.to $kc.code)
    Split-Range $kc.chunks $kc.code (Read-Day $plan.from) (Read-Day $plan.to) $n
    $kc.count = $n
    Save-ClassPlan
  }
  Write-Log "$($kc.label): $($kc.count)건"
  if ($kc.count -eq 0) { continue }
  $usedClasses++; $classSum += $kc.count
  foreach ($part in (Receive-Set $kc $kc.code $ClassDir "$($kc.code)_" { Save-ClassPlan })) {
    $rows = $part.rows
    $ci = [Array]::IndexOf($rows[0], '품목기준코드')
    for ($i = 1; $i -lt $rows.Count; $i++) {
      $seq = Get-Cell $rows[$i] $ci
      if (-not $dict.ContainsKey($seq)) { $notInMain++ }
      $had = $null
      if (-not $classOf.TryGetValue($seq, [ref]$had)) { $classOf.Add($seq, $kc.label) }
      elseif ($had -ne $kc.label) { $multi++; $classOf[$seq] = "$had / $($kc.label)" }
    }
  }
}
$classCells = New-Object string[] $keep.Count
$noClass = New-Object 'System.Collections.Generic.List[string[]]'
$clsRows = New-Object 'System.Collections.Generic.List[string[]]'
for ($i = 0; $i -lt $keep.Count; $i++) {
  $v = $null
  if ($classOf.TryGetValue((Get-Cell $keep[$i] $iCode), [ref]$v)) { $classCells[$i] = $v } else { $classCells[$i] = ''; $noClass.Add($keep[$i]) }
  if (Get-Cell $keep[$i] $iCls) { $clsRows.Add($keep[$i]) }
}

# 칸 값(여러 칸이면 조합)마다 줄 수: '완제의약품 100, 한약재 20'
function Get-Tally($rows, [int[]]$at) {
  ([MfdsItems]::Tally($rows, $at, '(빈 값)', '·').GetEnumerator() | Sort-Object Value -Descending | ForEach-Object { '{0} {1}' -f $_.Key, $_.Value }) -join ', '
}

$cols = [string[]]@($header | Where-Object { $DropColumns -notcontains $_ })
$idx = [int[]]@($cols | ForEach-Object { [Array]::IndexOf($header, $_) })
$outCols = [string[]]@($cols + '분류')
$missing = @($NeedColumns | Where-Object { $cols -notcontains $_ })
$fetched = Format-Day $lastAt

# 설명에 적을 것: 주성분이 빈 완제의약품, 1970년보다 먼저 허가된 품목, 값이 하나도 없는 칸
$iDate = [Array]::IndexOf($header, '허가일')
$finished = 0; $noIngr = 0; $before1970 = 0
foreach ($r in $keep) {
  if ((Get-Cell $r $iMat) -eq '완제의약품') { $finished++; if (-not (Get-Cell $r $iIngr)) { $noIngr++ } }
  $day = Get-Cell $r $iDate
  if ($day -and [string]::CompareOrdinal($day, '1970-01-01') -lt 0) { $before1970++ }
}
$emptyCols = @($cols | Where-Object {
  $t = [MfdsItems]::Tally($keep, [int[]]@([Array]::IndexOf($header, $_)), '(빈 값)', '')
  $t.Count -eq 1 -and $t.ContainsKey('(빈 값)') })

# ---------- 설명 글 ----------
$chunkText = ($plan.chunks | ForEach-Object { '{0}~{1} {2}건' -f $_.start, $_.end, $_.count }) -join ', '
$searchText = "의약품안전나라 의약품 검색(https://nedrug.mfds.go.kr/searchDrug) 상세 검색. " +
  "제품명·성분 등 다른 조건 없이 취소/취하구분 '정상'(cancelCode=0)만 찾음. " +
  "허가일 기간(startPermitDate~endPermitDate, 양 끝 날짜 포함, $($plan.from)~$($plan.to))을 반씩 나누어 한 번에 $($plan.maxChunk)건 이하가 되게 $($parts.Count)조각으로 받음: $chunkText. " +
  "엑셀 내려받기는 '조회값'(ExcelRowdata=0, excelSearchCnt=10000). " +
  "'분류' 칸은 상세 검색의 분류번호(sClassNo) $($cplan.classes.Count)개마다 같은 조건으로 따로 찾아 붙임(한 분류가 $($plan.maxChunk)건을 넘으면 허가일 기간으로 나눔)."
$notes = New-Object System.Collections.ArrayList
if ($plan.cancelYnN -eq $plan.all) {
  [void]$notes.Add("요청서의 cancelYn=N은 지금 검색에 듣지 않습니다(cancelYn=N으로 찾은 건수 $($plan.cancelYnN)건이 조건 없이 찾은 $($plan.all)건과 같음). 그래서 검색 화면의 취소/취하구분 '정상'(cancelCode=0)으로 찾았습니다. 이 칸의 다른 선택지는 '취하', '유효기간 만료'이고 '취소'는 따로 없습니다.")
} else {
  [void]$notes.Add("조건 없이 찾은 건수 $($plan.all)건, cancelYn=N $($plan.cancelYnN)건, 취소/취하구분 '정상'(cancelCode=0) $($plan.total)건. 정상으로 찾았습니다.")
}
if ($plan.dated -ne $plan.total) {
  [void]$notes.Add("total $($plan.total)건 가운데 허가일 $($plan.from)~$($plan.to)로 찾히는 것은 $($plan.dated)건입니다(허가일이 비었거나 범위 밖인 품목 $($plan.total - $plan.dated)건은 받지 못함).")
}
[void]$notes.Add("조각 $($parts.Count)개 모두 엑셀의 품목기준코드 수가 검색 화면 건수와 같았습니다.")
if ($unique -eq $plan.total) {
  [void]$notes.Add("품목기준코드로 겹침을 없앤 수 $($unique)건이 검색 화면의 전체 건수(total)와 같습니다.")
} else {
  [void]$notes.Add("품목기준코드로 겹침을 없앤 수 $($unique)건이 total $($plan.total)건과 $($unique - $plan.total)건 다릅니다.")
}
if ($dups -gt 0) { [void]$notes.Add("엑셀에서 같은 품목기준코드가 다시 나온 줄 $($dups)개(그 가운데 내용이 다른 줄 $($dupDiff)개)는 처음 나온 줄만 남겼습니다.") }
[void]$notes.Add("뺀 줄: 취소/취하가 '정상'이 아닌 줄 $($notNormal)개, 완제/원료가 '원료의약품'인 줄 $($rawMat)개. 남은 $($keep.Count)건을 저장했습니다.")
[void]$notes.Add("저장한 품목의 품목구분·완제/원료: $(Get-Tally $keep @($iKind, $iMat)). 의약외품과 한약재도 요청서의 뺄 줄에 없어 그대로 두었습니다.")
[void]$notes.Add("전문의약품 칸: $(Get-Tally $keep $iEtc).")
[void]$notes.Add("완제의약품 $($finished)건 가운데 주성분 칸이 빈 것은 $($noIngr)건입니다.")
if ($before1970 -gt 0) { [void]$notes.Add("허가일이 1970년보다 앞선 품목 $($before1970)건도 들어 있습니다(시작일을 1970-01-01로 넣으면 그보다 먼저 허가된 품목도 함께 나옴).") }
if ($emptyCols.Count -gt 0) { [void]$notes.Add("모든 품목에서 빈 칸: $($emptyCols -join ', '). 엑셀에 칸 이름만 있고 값이 없습니다.") }
$clsExample = @($cplan.classes | Where-Object { $_.code -eq '02220' } | ForEach-Object { $_.label }) -join ''
[void]$notes.Add("분류: 엑셀의 '품목분류' 칸에는 의약품의 약효분류가 없습니다(값이 있는 품목: $(Get-Tally $clsRows $iKind)). 그래서 상세 검색의 분류번호 고르기 목록 $($cplan.classes.Count)개마다 따로 찾아 '분류' 칸을 붙였습니다. 값은 그 목록의 표기 그대로라 대괄호 뒤에 빈칸이 있습니다(예: $clsExample).")
[void]$notes.Add("분류 검색은 고른 번호에 딱 맞는 품목만 찾습니다(윗번호로 찾아도 아랫번호 품목은 나오지 않음). 품목이 있는 분류는 $($usedClasses)개, 건수 합은 $($classSum)건입니다. " +
  $(if ($multi -gt 0) { "분류가 둘 이상이라 ' / '로 이어 적은 것이 $($multi)건 있습니다." } else { '분류가 둘 이상인 품목은 없었습니다.' }))
if ($notInMain -gt 0) { [void]$notes.Add("분류 검색에만 나오고 전체 목록에는 없는 품목이 $($notInMain)건 있었습니다(받는 사이 바뀐 것일 수 있음). 이 품목은 넣지 않았습니다.") }
[void]$notes.Add("저장한 품목 가운데 분류가 붙은 것은 $($keep.Count - $noClass.Count)건, 어느 분류에도 들지 않아 빈 값인 것은 $($noClass.Count)건입니다(빈 값의 품목구분·완제/원료: $(Get-Tally $noClass @($iKind, $iMat))).")
[void]$notes.Add("뺀 칸: $($DropColumns -join ', '). 나머지 칸 이름과 값은 엑셀 그대로입니다('e은약요'도 엑셀의 칸 이름 그대로).")
if ($missing.Count -gt 0) { [void]$notes.Add("요청서의 꼭 남길 칸 가운데 엑셀에 없는 칸: $($missing -join ', ').") }
if ((Format-Day $firstAt) -ne $fetched) { [void]$notes.Add("조각을 $(Format-Day $firstAt)~$($fetched)에 나누어 받았습니다.") }

# ---------- items.json 쓰기 ----------
function Build-Json([int]$from, [int]$to, [string]$noteText) {
  $sb = New-Object System.Text.StringBuilder
  [void]$sb.Append('{"fetched": ').Append([MfdsItems]::Json($fetched)).Append(",`n")
  [void]$sb.Append(' "source": ').Append([MfdsItems]::Json($Source)).Append(",`n")
  [void]$sb.Append(' "search": ').Append([MfdsItems]::Json($searchText)).Append(",`n")
  [void]$sb.Append(' "total": ').Append([string]$plan.total).Append(",`n")
  [void]$sb.Append(' "count": ').Append([string]($to - $from)).Append(",`n")
  [void]$sb.Append(' "allColumns": ').Append([MfdsItems]::JsonList($header)).Append(",`n")
  [void]$sb.Append(' "columns": ').Append([MfdsItems]::JsonList($outCols)).Append(",`n")
  [void]$sb.Append(' "items": [')
  for ($i = $from; $i -lt $to; $i++) {
    if ($i -gt $from) { [void]$sb.Append(',') }
    [void]$sb.Append("`n").Append([MfdsItems]::JsonRow($keep[$i], $idx, $classCells[$i]))
  }
  [void]$sb.Append("`n ],`n")
  [void]$sb.Append(' "note": ').Append([MfdsItems]::Json($noteText)).Append("}`n")
  $sb.ToString()
}
Get-ChildItem $Root -File | Where-Object { $_.Name -match '^items(-[0-9]+)?\.json$' } | Remove-Item -Force
$noteText = $notes -join ' '
$full = Build-Json 0 $keep.Count $noteText
$size = $Utf8.GetByteCount($full)
if ($size -le $SplitBytes) {
  [IO.File]::WriteAllText((Join-Path $Root 'items.json'), $full, $Utf8)
  Write-Log ('items.json: {0}건, {1:N1}MB' -f $keep.Count, ($size / 1MB))
} else {
  $parts = [int][math]::Ceiling($size / ($SplitBytes * 0.95))
  while ($true) {
    $per = [int][math]::Ceiling($keep.Count / $parts)
    $texts = @()
    for ($p = 0; $p -lt $parts; $p++) {
      $a = $p * $per; $b = [math]::Min($keep.Count, ($p + 1) * $per)
      $texts += , (Build-Json $a $b "$noteText 파일이 커서 품목기준코드 순으로 items-1.json~items-$parts.json으로 나누었습니다(이 파일은 $($p + 1)번째, 전체 $($keep.Count)건).")
    }
    if (@($texts | Where-Object { $Utf8.GetByteCount($_) -gt $SplitBytes }).Count -eq 0) { break }
    $parts++
  }
  for ($p = 0; $p -lt $parts; $p++) {
    $fn = Join-Path $Root "items-$($p + 1).json"
    [IO.File]::WriteAllText($fn, $texts[$p], $Utf8)
    Write-Log ('items-{0}.json: {1:N1}MB' -f ($p + 1), ($Utf8.GetByteCount($texts[$p]) / 1MB))
  }
}
Write-Log ("total {0}, 겹침 없앤 수 {1}, 저장 {2}" -f $plan.total, $unique, $keep.Count)
foreach ($n in $notes) { Write-Log "  - $n" }

# ---------- 확인 ----------
Write-Log '확인 1: 제품명에 다음 글자가 든 품목 (제품명 | 품목기준코드 | 주성분 | 분류)'
foreach ($kw in @('코푸', '록소날', '쎄로켈', '그리펜')) {
  $hits = New-Object 'System.Collections.Generic.List[int]'
  for ($i = 0; $i -lt $keep.Count; $i++) { if ((Get-Cell $keep[$i] $iName).Contains($kw)) { $hits.Add($i) } }
  Write-Log ("  '{0}' {1}개" -f $kw, $hits.Count)
  foreach ($i in @($hits | Select-Object -First 5)) {
    Write-Log ('    {0} | {1} | {2} | {3}' -f (Get-Cell $keep[$i] $iName), (Get-Cell $keep[$i] $iCode), (Get-Cell $keep[$i] $iIngr), $classCells[$i])
  }
}
$pdir = Join-Path $Root 'products'
if (Test-Path $pdir) {
  $old = New-Object 'System.Collections.Generic.Dictionary[string,string]'
  foreach ($pf in Get-ChildItem $pdir -Filter '*.json') {
    $txt = [IO.File]::ReadAllText($pf.FullName, $Utf8)
    foreach ($m in [regex]::Matches($txt, '"itemSeq"\s*:\s*"([^"]+)"')) {
      $k = $m.Groups[1].Value
      if (-not $old.ContainsKey($k)) { $old.Add($k, $pf.BaseName) }
    }
  }
  $have = New-Object 'System.Collections.Generic.Dictionary[string,bool]'
  foreach ($r in $keep) { $have[(Get-Cell $r $iCode)] = $true }
  $gone = @($old.Keys | Where-Object { -not $have.ContainsKey($_) })
  $filtered = @($gone | Where-Object { $dict.ContainsKey($_) })
  Write-Log ('확인 2: 지난번 products의 품목기준코드 {0}개 가운데 이번 목록에 없는 것 {1}개 (이번 검색에는 있으나 거른 것 {2}개, 정상 검색에 아예 없는 것 {3}개)' -f $old.Count, $gone.Count, $filtered.Count, ($gone.Count - $filtered.Count))
  foreach ($k in ($gone | Select-Object -First 10)) { Write-Log ('    {0} ({1})' -f $k, $old[$k]) }
}
Write-Log '=== 완료'
