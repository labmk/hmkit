#!/usr/bin/env python3
"""Render an app's local documentation fixture in English with Chromium."""
import argparse
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--out", type=Path, default=Path("docs/images/main.png"))
    args = parser.parse_args()
    fixture = runpy.run_path(str(args.fixture.resolve()))

    with TemporaryDirectory(prefix="hm-readme-") as scratch:
        with fixture["scenario"](Path(scratch)) as (client, path, size, check):
            base = str(client.base_url).rstrip("/")
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page(viewport={"width": size[0], "height": size[1]},
                                        locale="en-GB", color_scheme="light", reduced_motion="reduce",
                                        service_workers="block")

                def respond(route):
                    url = route.request.url
                    if urlsplit(url).netloc != urlsplit(base).netloc:
                        route.abort()
                        return
                    method = route.request.method
                    if method not in ("GET", "HEAD"):
                        route.fulfill(status=405)
                        return
                    response = client.request(method, url, follow_redirects=False)
                    headers = {k: v for k, v in response.headers.items()
                               if k not in ("content-encoding", "content-length", "transfer-encoding")}
                    route.fulfill(status=response.status_code, headers=headers, body=response.content)

                page.route("**/*", respond)
                response = page.goto(base + path)
                assert response and response.ok, f"page did not open: {path}"
                page.evaluate("document.fonts.ready")
                check(page)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "page overflows"
                args.out.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.out, animations="disabled")
                browser.close()


if __name__ == "__main__":
    main()
