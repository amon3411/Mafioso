"""DOM-level UI audit on an iPhone profile: clipping, contrast, tap targets.
Runs the same screens as iphone.py but measures the rendered page instead of
looking at pixels, so it works without a vision model."""
import asyncio, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")

AUDIT = """(() => {
  const vis = e => e.getClientRects().length > 0;
  const out = { overflow: document.documentElement.scrollWidth - innerWidth, clipped: [], contrast: [], small: [] };
  const parse = c => { const m = c.match(/[\\d.]+/g); return m ? { r: +m[0], g: +m[1], b: +m[2], a: m.length > 3 ? +m[3] : 1 } : null; };
  const lum = c => { const a = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; };
  const ratio = (a, b) => { const x = lum(a), y = lum(b), hi = Math.max(x, y), lo = Math.min(x, y); return (hi + .05) / (lo + .05); };
  // Composite every ancestor background layer (handles rgba chips correctly).
  const bgOf = e => {
    const layers = [];
    for (let n = e; n; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.backgroundImage !== 'none') return 'image';
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    let base = [18, 18, 18];
    for (let i = layers.length - 1; i >= 0; i--) { const l = layers[i]; base = [l.r * l.a + base[0] * (1 - l.a), l.g * l.a + base[1] * (1 - l.a), l.b * l.a + base[2] * (1 - l.a)]; }
    return base;
  };
  for (const e of document.querySelectorAll('body *')) {
    if (!vis(e)) continue;
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    // text clipped by an ancestor that hides its overflow (scroll areas are intentional)
    let a = e.parentElement, clip = null;
    while (a) { const cs = getComputedStyle(a); if (/hidden/.test(cs.overflowX + cs.overflowY)) { clip = a; break; } a = a.parentElement; }
    if (clip === document.body || clip === document.documentElement) clip = null;
    if (clip && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      const c = clip.getBoundingClientRect();
      if (r.right > c.right + 2 || r.left < c.left - 2 || r.bottom > c.bottom + 2) out.clipped.push((e.className || e.tagName) + ' "' + e.textContent.trim().slice(0, 24) + '"');
    }
    // contrast of text on a solid background
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !e.closest('svg')) {
      const bg = bgOf(e), fg = parse(getComputedStyle(e).color);
      if (bg !== 'image' && fg) {
        const size = parseFloat(getComputedStyle(e).fontSize) || 16, bold = +getComputedStyle(e).fontWeight >= 700;
        const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5, rr = ratio([fg.r, fg.g, fg.b], bg);
        if (rr < need) out.contrast.push((e.className || e.tagName) + ' ' + rr.toFixed(1) + ':1 "' + e.textContent.trim().slice(0, 20) + '"');
      }
    }
  }
  for (const e of document.querySelectorAll('nav button, main button, #mini button, .extras button')) {
    const r = e.getBoundingClientRect();
    if (r.width && r.height && (r.width < 40 || r.height < 40)) out.small.push((e.id || e.textContent.trim().slice(0, 12) || e.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
  }
  const uniq = l => [...new Set(l)];
  out.clipped = uniq(out.clipped).slice(0, 6); out.contrast = uniq(out.contrast).slice(0, 6); out.small = uniq(out.small).slice(0, 6);
  return out;
})()"""

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8784).start()
    async with async_playwright() as p:
        b = await p.webkit.launch()
        ctx = await b.new_context(**p.devices["iPhone 13"])
        pg = await ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8784/")
        await pg.fill("#url", "http://127.0.0.1:8784"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_timeout(1200)
        async def audit(name):
            r = await pg.evaluate(AUDIT)
            print(f"{name:12} overflow={r['overflow']:>3}px clipped={len(r['clipped'])} contrast={len(r['contrast'])} small={len(r['small'])}")
            for k in ("clipped", "contrast"):
                for v in r[k]: print(f"   {k}: {v}")
        await audit("home")
        await pg.click(".fakesearch"); await pg.wait_for_timeout(300)
        await pg.fill("#q", "demo"); await pg.wait_for_timeout(900)
        await audit("search")
        await pg.click("nav [data-v=library]"); await pg.wait_for_timeout(700); await audit("library")
        await pg.click("nav [data-v=audiobooks]"); await pg.wait_for_timeout(700); await audit("audiobooks")
        await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(600)
        await pg.locator("#main .tile").first.click(); await pg.wait_for_timeout(800); await audit("detail")
        await pg.locator(".heroact .act").last.click(); await pg.wait_for_timeout(400); await audit("menu")
        await pg.mouse.click(5, 5); await pg.wait_for_timeout(300)
        await pg.click("#minimeta"); await pg.wait_for_timeout(400); await audit("nowplaying")
        await pg.click("#carbtn"); await pg.wait_for_timeout(300); await audit("car")
        await pg.click("#carbtn"); await pg.click("#closenow"); await pg.wait_for_timeout(300)
        await pg.click("[aria-label='Playback settings']"); await pg.wait_for_timeout(700); await audit("settings")
        print("errors", errs)
        await b.close()
    await rn.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
