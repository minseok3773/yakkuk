"""Run with python3 tests/test_photo_strengths.py in a Playwright environment."""
import shutil
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OCR_RESULTS = [
    "인데놀정10mg(프로프라놀롤염산염)\n클자핀정25밀리그램(클로자핀)\n클자핀정100밀리그램(클로자핀)",
    "클자핀정 25 mg\n클자핀정 50㎎",
]


class PhotoStrengthTest(unittest.TestCase):
    def test_overlapping_prescriptions(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
            for path, field, status in [
                ("index.html", "#drugs", "#status"),
                ("board/index.html", "#drugsIn", "#shotMsg"),
            ]:
                with self.subTest(page=path):
                    page = browser.new_page()
                    page.route("https://**/*", lambda route: route.abort())
                    url = "http://127.0.0.1/" + path
                    page.route(url, lambda route: route.fulfill(path=ROOT / path, content_type="text/html; charset=utf-8"))
                    page.goto(url)
                    if field == "#drugsIn":
                        page.locator("#addMember").click()
                    page.locator(field).fill("클자핀정 25 MG 하루 1회")
                    # Use the actual paste handler with deterministic OCR text for two images.
                    page.evaluate("""rows => {
                      let image = 0;
                      window.Tesseract = {createWorker:async () => ({
                        recognize:async () => ({data:{text:rows[image++ % rows.length]}}),
                        terminate:async () => {}
                      })};
                    }""", OCR_RESULTS)
                    paste = """async () => {
                      const canvas = document.createElement('canvas');
                      const png = await new Promise(resolve => canvas.toBlob(resolve));
                      const files = new DataTransfer();
                      for (const name of ['first.png', 'overlap.png'])
                        files.items.add(new File([png], name, {type:'image/png'}));
                      document.dispatchEvent(new ClipboardEvent('paste', {clipboardData:files}));
                    }"""
                    expected = "\n".join(["클자핀정 25 MG 하루 1회", "인데놀정10mg", "클자핀정100밀리그램", "클자핀정 50mg"])
                    page.evaluate(paste)
                    expect(page.locator(field)).to_have_value(expected)
                    page.evaluate(paste)
                    expect(page.locator(status)).to_contain_text("모두 이미")
                    expect(page.locator(field)).to_have_value(expected)
                    page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
