"""Render branded Notion guide cover (1500x600).
Pattern from notion-guide-cover wiki page.

Usage:
  python3 cover-render.py \
    --wordmark-main "ScrapeGraphAI" \
    --wordmark-accent "Playbook" \
    --subtitle "5 workflows for solo agency owners" \
    --logo-pair logo_claude_plus_laptop \
    --output ~/Desktop/scrapegraph-cover.png

Logo options: logo_claude_plus_laptop, logo_claude_plus_instagram,
              logo_apple_plus_claude, logo_laptop_plus_claude
"""
import argparse
import base64
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

WORKSPACE = Path.home() / "Claude Code workspace/Criscatalyst"
PHOTO_DEFAULT = WORKSPACE / "stories/photos/IMG_9105.JPG"
LOGOS_DIR = WORKSPACE / "scripts/carousel/assets/logos"

W, H = 1500, 600


def photo_data_uri(path: Path, max_side: int = 1600, quality: int = 88) -> str:
    img = Image.open(path).convert("RGB")
    img.thumbnail((max_side, max_side), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def logo_data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def build_html(photo: Path, logo: Path, wordmark_main: str, wordmark_accent: str, subtitle: str) -> str:
    photo_uri = photo_data_uri(photo)
    logo_uri = logo_data_uri(logo)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  width:{W}px; height:{H}px; display:flex; overflow:hidden;
  font-family:-apple-system, 'SF Pro Display', sans-serif;
}}
.left {{
  flex:1; position:relative; overflow:hidden;
  background-image: url('{photo_uri}');
  background-size: cover;
  background-position: center center;
}}
.left::after {{
  content:''; position:absolute; inset:0;
  background: linear-gradient(90deg, rgba(20,20,19,0) 60%, rgba(20,20,19,0.35) 78%, rgba(20,20,19,0.92) 100%);
}}
.right {{
  flex:1; position:relative;
  background: radial-gradient(ellipse at 35% 50%, #1e1e2e 0%, #141413 75%);
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  gap:34px; padding:50px;
}}
.right::before {{
  content:''; position:absolute; left:0; top:0; bottom:0; width:90px;
  background: linear-gradient(90deg, rgba(20,20,19,1) 0%, rgba(20,20,19,0) 100%);
}}
.logos {{ width:62%; max-width:380px; z-index:1; }}
.logos img {{
  width:100%; height:auto; display:block;
  filter: drop-shadow(0 20px 50px rgba(0,0,0,0.55));
}}
.text {{ z-index:1; text-align:center; }}
.title {{
  font-size:62px; font-weight:700; line-height:1.0;
  color:#f5f5f3; letter-spacing:-0.02em;
}}
.title .accent {{ color:#ff7a45; }}
.subtitle {{
  margin-top:14px;
  font-size:20px; font-weight:500; color:#a8a8a3;
  letter-spacing:0.01em;
}}
</style></head><body>
  <div class="left"></div>
  <div class="right">
    <div class="logos"><img src="{logo_uri}" alt="brand"></div>
    <div class="text">
      <div class="title">{wordmark_main} <span class="accent">{wordmark_accent}</span></div>
      <div class="subtitle">{subtitle}</div>
    </div>
  </div>
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wordmark-main", required=True)
    ap.add_argument("--wordmark-accent", required=True, help="Second word, rendered in orange")
    ap.add_argument("--subtitle", required=True)
    ap.add_argument("--logo-pair", default="logo_claude_plus_laptop",
                    help="One of: logo_claude_plus_laptop, logo_claude_plus_instagram, "
                         "logo_apple_plus_claude, logo_laptop_plus_claude")
    ap.add_argument("--photo", default=str(PHOTO_DEFAULT))
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    photo = Path(args.photo).expanduser().resolve()
    logo = LOGOS_DIR / f"{args.logo_pair}.png"
    out = Path(args.output).expanduser().resolve()

    for p in (photo, logo):
        if not p.exists():
            raise SystemExit(f"❌ Missing: {p}")

    html = build_html(photo, logo, args.wordmark_main, args.wordmark_accent, args.subtitle)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": W, "height": H})
        page = ctx.new_page()
        page.set_content(html, wait_until="networkidle")
        page.wait_for_timeout(400)
        out.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out), full_page=False)
        browser.close()
    print(f"OK {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
