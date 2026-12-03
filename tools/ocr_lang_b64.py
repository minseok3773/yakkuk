"""Claude판(아티팩트)에 함께 올리는 글자 인식 자료(한국어·영어)를 만듭니다.

웹사이트판은 글자 인식 프로그램(Tesseract.js 7.0.0)과 글자 자료를 jsDelivr에서 받습니다.
Claude판은 아티팩트 보안 규칙(connect-src)이 바깥 주소에서 자료를 받는 것을 막아,
같은 자료(@tesseract.js-data/kor·eng 1.0.0의 4.0.0_best_int/<언어>.traineddata.gz)를 base64 글 파일로 바꿔
아티팩트에 함께 올립니다(아티팩트는 .gz 파일을 내주지 않고 글 파일은 내줌). 화면 코드의 ocrLangFile이 이 파일을 읽습니다.
한국어는 약 이름을 읽을 때, 영어는 약 이름 뒤 영문 함량(mg 등)이 깨졌을 때 그 부분만 다시 읽을 때 씁니다.

쓰는 법:
  python3 tools/ocr_lang_b64.py <만들 폴더>
  (예: python3 tools/ocr_lang_b64.py /tmp/ocr → /tmp/ocr/kor.traineddata.gz.b64.txt, /tmp/ocr/eng.traineddata.gz.b64.txt)
그다음 Claude판을 게시할 때 Artifact 도구의 files에
  {"ocr/kor.traineddata.gz.b64.txt": "<폴더>/kor.traineddata.gz.b64.txt", "ocr/eng.traineddata.gz.b64.txt": "<폴더>/eng.traineddata.gz.b64.txt"}
을 넘깁니다. 한 번 올린 파일은 페이지만 다시 게시해도 남아 있으므로, 파일이 없어졌거나 자료 판을 바꿀 때만 다시 올립니다.
"""
import base64
import hashlib
import io
import os
import sys
import tarfile
import urllib.request

# jsDelivr가 웹사이트판에 내주는 것과 같은 파일
LANGS = {
    "kor": "78c21276ab14c9bb734d83be1055d9fe5469a4e7e977c51ad385be5737e61126",
    "eng": "45b4cb346724ac1774f1c36f42f182b887bcdb28ebe63e6fff90ac41f3fcff91",
}


def make(lang, out_dir):
    pkg = "https://registry.npmjs.org/@tesseract.js-data/%s/-/%s-1.0.0.tgz" % (lang, lang)
    raw = urllib.request.urlopen(pkg, timeout=180).read()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        data = tar.extractfile(tar.getmember("package/4.0.0_best_int/%s.traineddata.gz" % lang)).read()
    got = hashlib.sha256(data).hexdigest()
    if got != LANGS[lang]:
        sys.exit("%s 글자 자료의 sha256이 다릅니다: %s" % (lang, got))
    text = base64.b64encode(data).decode("ascii")
    out = os.path.join(out_dir, lang + ".traineddata.gz.b64.txt")
    # 한 줄이 너무 길지 않게 76자씩 끊음(화면 코드는 줄바꿈을 지우고 읽음)
    with open(out, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(text[i:i + 76] for i in range(0, len(text), 76)) + "\n")
    print("만듦:", out, "(원래 %d바이트 → 글 %d자)" % (len(data), len(text)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("쓰는 법: python3 tools/ocr_lang_b64.py <만들 폴더>")
    os.makedirs(sys.argv[1], exist_ok=True)
    for lang in LANGS:
        make(lang, sys.argv[1])
