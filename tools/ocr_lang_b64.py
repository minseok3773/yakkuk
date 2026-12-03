"""Claude판(아티팩트)에 함께 올리는 한국어 글자 인식 자료를 만듭니다.

웹사이트판은 글자 인식 프로그램(Tesseract.js 7.0.0)과 한국어 글자 자료를 jsDelivr에서 받습니다.
Claude판은 아티팩트 보안 규칙(connect-src)이 바깥 주소에서 자료를 받는 것을 막아,
같은 한국어 자료(@tesseract.js-data/kor 1.0.0의 4.0.0_best_int/kor.traineddata.gz)를 base64 글 파일로 바꿔
아티팩트에 함께 올립니다(아티팩트는 .gz 파일을 내주지 않고 글 파일은 내줌). 화면 코드의 OCR_LANG_FILE이 이 파일을 읽습니다.

쓰는 법:
  python3 tools/ocr_lang_b64.py <만들 파일 경로>
  (예: python3 tools/ocr_lang_b64.py /tmp/ocr/kor.traineddata.gz.b64.txt)
그다음 Claude판을 게시할 때 Artifact 도구의 files에 {"ocr/kor.traineddata.gz.b64.txt": "<만든 파일>"}을 넘깁니다.
한 번 올린 파일은 페이지만 다시 게시해도 남아 있으므로, 파일이 없어졌거나 자료 판을 바꿀 때만 다시 올립니다.
"""
import base64
import hashlib
import io
import sys
import tarfile
import urllib.request

PKG = "https://registry.npmjs.org/@tesseract.js-data/kor/-/kor-1.0.0.tgz"
MEMBER = "package/4.0.0_best_int/kor.traineddata.gz"
SHA256 = "78c21276ab14c9bb734d83be1055d9fe5469a4e7e977c51ad385be5737e61126"   # jsDelivr가 웹사이트판에 내주는 것과 같은 파일


def main(out):
    raw = urllib.request.urlopen(PKG, timeout=120).read()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        data = tar.extractfile(tar.getmember(MEMBER)).read()
    got = hashlib.sha256(data).hexdigest()
    if got != SHA256:
        sys.exit("한국어 글자 자료의 sha256이 다릅니다: " + got)
    text = base64.b64encode(data).decode("ascii")
    # 한 줄이 너무 길지 않게 76자씩 끊음(화면 코드는 줄바꿈을 지우고 읽음)
    with open(out, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(text[i:i + 76] for i in range(0, len(text), 76)) + "\n")
    print("만듦:", out, "(원래 %d바이트 → 글 %d자)" % (len(data), len(text)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("쓰는 법: python3 tools/ocr_lang_b64.py <만들 파일 경로>")
    main(sys.argv[1])
