"""Browser regressions for exact MFDS photos on the published website."""
import base64
import shutil
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SITE = "http://127.0.0.1/yakkuk/"
CATALOG = SITE + "docs/mfds-pill-photos.json"
IMAGE = "https://nedrug.mfds.go.kr/pbp/cmn/itemImageDownload/"
DETAIL = "https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetail?itemSeq="
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+jRZkAAAAASUVORK5CYII="
)
CLO25 = ("201309790", "1Pvn3im1qqE")
CLO100 = ("201309789", "149723197859900042")
PRESCRIPTION = [
    ("명인벤즈트로핀메실산염정1밀리그램", "198600614", "1MoApPycZwK"),
    ("인데놀정10mg(프로프라놀롤염산염)", "197400040", "1PukAYE-Q7j"),
    ("클자핀정25밀리그램(클로자핀)", *CLO25),
    ("클자핀정100밀리그램(클로자핀)", *CLO100),
]


class OfficialPillPhotoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(executable_path=shutil.which("chromium"))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844})
        self.addCleanup(self.page.close)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.route("https://fonts.googleapis.com/**", lambda r: r.abort())
        self.page.route(SITE, lambda r: r.fulfill(path=ROOT / "index.html", content_type="text/html; charset=utf-8"))
        self.page.route(CATALOG, lambda r: r.fulfill(path=ROOT / "docs/mfds-pill-photos.json", content_type="application/json"))
        self.page.route(IMAGE + "*", lambda r: r.fulfill(body=PNG, content_type="image/png"))
        self.field = self.page.locator("#drugs")
        self.preview = self.page.locator("#drugPhotos")

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def test_prescription_products_and_live_edits(self):
        self.page.goto(SITE)
        self.field.fill("\n".join(name + " 1회 0.5 하루 1회" for name, _, _ in PRESCRIPTION))
        expect(self.preview.locator("figure")).to_have_count(4)
        for i, (_, code, token) in enumerate(PRESCRIPTION):
            figure = self.preview.locator("figure").nth(i)
            expect(figure.locator("a")).to_have_attribute("href", DETAIL + code)
            expect(figure.locator("img")).to_have_attribute("src", IMAGE + token)
        self.field.fill("클자핀 25 MG")
        expect(self.preview.locator("img")).to_have_attribute("src", IMAGE + CLO25[1])
        self.field.fill("클자핀정 (100㎎)")
        expect(self.preview.locator("img")).to_have_attribute("src", IMAGE + CLO100[1])
        self.field.fill("클자핀정 하루 1회\n클자핀정 75mg\n클로자핀 25mg\n클자핀정 25mg/ml")
        expect(self.preview).to_be_hidden()
        self.page.locator("#localRun").click()
        expect(self.page.locator(".photo")).to_have_count(4)
        expect(self.page.locator(".photo .what")).to_have_count(4)
        self.field.fill("쎄로켈 200mg\n쎄로켈정 200mg\n쎄로켈서방정 200mg\n코디오반정 160mg/12.5mg")
        expect(self.preview.locator("figure")).to_have_count(3)
        self.assertEqual(self.preview.locator("a").evaluate_all("(links) => links.map(a => a.href)"),
                         [DETAIL + code for code in ("200009024", "200712982", "200209695")])
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)

    def test_reading_a_capture_updates_previews_without_sending_its_text(self):
        self.page.goto(SITE)
        requested = []
        self.page.on("request", lambda request: requested.append(request))
        self.page.evaluate("""async rows => {
          window.Tesseract = {createWorker:async () => ({
            recognize:async () => ({data:{text:rows.join('\\n')}}), terminate:async () => {}
          })};
          const canvas = document.createElement('canvas');
          const png = await new Promise(done => canvas.toBlob(done));
          await readDrugImages([new File([png], 'private-prescription.png', {type:'image/png'})]);
        }""", [name for name, _, _ in PRESCRIPTION])
        expect(self.preview.locator("figure")).to_have_count(4)
        self.preview.locator("img").last.scroll_into_view_if_needed()
        self.page.wait_for_function("Array.from(document.querySelectorAll('#drugPhotos img')).every(img => img.naturalWidth > 0)")
        images = [r for r in requested if r.url.startswith(IMAGE)]
        self.assertEqual({r.url for r in images}, {IMAGE + token for _, _, token in PRESCRIPTION})
        self.assertTrue(all(r.method == "GET" and r.post_data is None and not r.headers.get("referer") for r in images))
        self.assertTrue(all(r.url == CATALOG or r.url.startswith(IMAGE) for r in requested if r.url.startswith("http")))
        self.page.evaluate("newMember(false)")
        expect(self.preview).to_be_hidden()
        self.page.evaluate("openMember(members[0].id)")
        expect(self.preview.locator("figure")).to_have_count(4)

    def test_edit_while_catalog_is_loading(self):
        pending = []
        self.page.route(CATALOG, lambda route: pending.append(route))
        self.page.goto(SITE)
        with self.page.expect_request(CATALOG):
            self.field.fill("클자핀정25mg")
        self.field.fill("클자핀정100mg")
        pending[0].fulfill(path=ROOT / "docs/mfds-pill-photos.json", content_type="application/json")
        expect(self.preview.locator("img")).to_have_attribute("src", IMAGE + CLO100[1])

    def test_manual_photo_priority_delete_and_backup(self):
        self.page.goto(SITE)
        self.field.fill("클자핀정 (25mg)\n클자핀정 (100mg)")
        self.page.locator("#localRun").click()
        first, second = [self.page.locator(".drug .photo").nth(i) for i in range(2)]
        expect(first.locator("img")).to_have_attribute("src", IMAGE + CLO25[1])
        expect(second.locator("img")).to_have_attribute("src", IMAGE + CLO100[1])
        first.locator("input[type=file]").set_input_files({"name": "manual.png", "mimeType": "image/png", "buffer": PNG})
        expect(first).to_contain_text("직접 넣은 사진")
        self.page.locator("#localRun").click()
        expect(first).to_contain_text("직접 넣은 사진")
        expect(second.locator("img")).to_have_attribute("src", IMAGE + CLO100[1])
        self.assertEqual(len(self.page.evaluate("photos.all()")), 1)
        first.get_by_role("button", name="지우기").click()
        first.get_by_role("button", name="한 번 더 누르면 지움").click()
        expect(first.locator("img")).to_have_attribute("src", IMAGE + CLO25[1])
        self.assertEqual(self.page.evaluate("photos.all()"), {})

    def test_image_and_catalog_failures(self):
        self.page.route(IMAGE + "*", lambda r: r.abort())
        self.page.goto(SITE)
        self.field.fill("클자핀정25mg")
        expect(self.preview).to_contain_text("식약처 사진을 불러오지 못했습니다.")
        expect(self.preview.locator("a")).to_have_attribute("href", DETAIL + CLO25[0])
        self.page.route(CATALOG, lambda r: r.abort())
        self.page.reload()
        self.field.fill("클자핀정25mg")
        self.page.locator("#localRun").click()
        box = self.page.locator(".photo")
        expect(box.get_by_role("button", name="사진 넣기")).to_be_visible()
        box.locator("input").set_input_files({"name": "manual.png", "mimeType": "image/png", "buffer": PNG})
        expect(box).to_contain_text("직접 넣은 사진")

    def test_claude_keeps_local_photos(self):
        requests = []
        self.page.on("request", lambda request: requests.append(request.url))
        self.page.add_init_script("window.claude = {use:async () => null}")
        self.page.goto(SITE)
        self.field.fill("클자핀정25mg")
        self.page.locator("#localRun").click()
        expect(self.page.locator(".photo").get_by_role("button", name="사진 넣기")).to_be_visible()
        expect(self.preview).to_be_hidden()
        self.assertNotIn(CATALOG, requests)
        self.assertFalse(any(url.startswith(IMAGE) for url in requests))


if __name__ == "__main__":
    unittest.main()
