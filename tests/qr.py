"""Focused test for QR pairing and camera scan behavior."""
import asyncio, json, pathlib, urllib.parse
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8787).start()
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        ctx = await b.new_context(viewport={"width": 390, "height": 780}, permissions=["camera"])
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        w = lambda ms=500: pg.wait_for_timeout(ms)

        # 1. Hash pair signs in and clears the hash.
        pair = '#pair=' + urllib.parse.quote(json.dumps({"u": "http://127.0.0.1:8787", "t": "tok123"}))
        await pg.goto("http://127.0.0.1:8787/" + pair)
        await w(1000)
        await pg.evaluate("()=>{ window.__realGUM = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); }")
        token = await pg.evaluate("() => localStorage.getItem('mafioso.token')")
        url = await pg.evaluate("() => localStorage.getItem('mafioso.url')")
        hashv = await pg.evaluate("() => location.hash")
        print("pair hash token:", token, "url:", url, "hash:", repr(hashv))

        # 2. Share QR sheet shows code container and copy link.
        await pg.evaluate("()=>{if(typeof go==='function') go({v:'settings'})}"); await w(700)
        await pg.get_by_role("button", name="Show code").click(); await w(500)
        has_qr = await pg.locator("#pairqr").count()
        has_copy = await pg.get_by_role("button", name="Copy link").count()
        print("share sheet qr:", has_qr, "copy:", has_copy)
        await pg.evaluate("()=>{const s=document.getElementById('sheet'); if(s) s.hidden=true}"); await w(300)

        # 3. Scan on insecure context shows fallback (simulate insecure).
        await pg.evaluate("""() => { Object.defineProperty(window,'isSecureContext',{get:()=>false,configurable:true}); }""")
        await pg.evaluate("()=>scanPair()"); await w(400)
        txt = await pg.locator("#sheet").inner_text()
        cams = await pg.evaluate("() => ({scanning: !!window.scanning, video: !!document.getElementById('scanvideo')})")
        print("insecure scan mentions https:", "HTTPS" in txt, "camera app:", "Camera app" in txt, "no camera:", cams)
        await pg.evaluate("()=>{const s=document.getElementById('sheet'); if(s) s.hidden=true}"); await w(300)

        # 4. Scan with getUserMedia denied shows permission message.
        await pg.evaluate("""() => {
          Object.defineProperty(window,'isSecureContext',{get:()=>true,configurable:true});
          navigator.mediaDevices.getUserMedia = async () => { const e = new Error('denied'); e.name='NotAllowedError'; throw e; };
        }""")
        await pg.evaluate("()=>scanPair()"); await w(600)
        txt2 = await pg.locator("#sheet").inner_text()
        print("denied mentions permission:", "permission was blocked" in txt2.lower())
        await pg.evaluate("()=>{const s=document.getElementById('sheet'); if(s) s.hidden=true}"); await w(300)

        # 5. Successful scan reads QR and stops camera.
        await pg.evaluate("""() => {
          Object.defineProperty(window,'isSecureContext',{get:()=>true,configurable:true});
          const realGetUserMedia = window.__realGUM;
          window.__stopped = 0;
          navigator.mediaDevices.getUserMedia = async (c) => {
            const s = await realGetUserMedia(c);
            s.getTracks().forEach(t=>{const orig=t.stop.bind(t); t.stop=()=>{window.__stopped++; orig();};});
            return s;
          };
          window.BarcodeDetector = class {
            static async getSupportedFormats(){ return ['qr_code']; }
            async detect(){ return [{rawValue: location.origin + location.pathname + '#pair=' + encodeURIComponent(JSON.stringify({u:'http://127.0.0.1:8787',t:'tokSCAN'}))}]; }
          };
        }""")
        await pg.evaluate("()=>scanPair()"); await w(1500)
        token2 = await pg.evaluate("() => localStorage.getItem('mafioso.token')")
        stopped = await pg.evaluate("() => window.__stopped > 0")
        sheet_hidden = await pg.evaluate("() => document.getElementById('sheet').hidden")
        print("scan connected token:", token2, "tracks stopped:", stopped, "sheet hidden:", sheet_hidden)

                # 6. Camera stops when sheet closed while scanning.
        await pg.evaluate("""() => { localStorage.setItem('mafioso.token','t'); localStorage.setItem('mafioso.url','http://127.0.0.1:8787'); }""")
        await pg.reload(); await w(800)
        await pg.evaluate("""() => {
          window.__stopped2 = 0;
          const realGetUserMedia = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia = async (c) => {
            const s = await realGetUserMedia(c);
            s.getTracks().forEach(t=>{const orig=t.stop.bind(t); t.stop=()=>{window.__stopped2++; orig();};});
            return s;
          };
          window.BarcodeDetector = class { static async getSupportedFormats(){ return ['qr_code']; } async detect(){ return []; } };
        }""")
        await pg.evaluate("()=>scanPair()"); await w(1200)
        running = await pg.evaluate("() => !!scanning")
        await pg.evaluate("()=>{const s=document.getElementById('sheet'); if(s) s.hidden=true}"); await w(400)
        stopped2 = await pg.evaluate("() => window.__stopped2 > 0")
        running2 = await pg.evaluate("() => !!scanning")
        print("camera running before close:", running, "tracks stopped after close:", stopped2, "scanning cleared:", (not running2))

        print("errors", [e for e in errs if "favicon" not in e.lower() and "third-party" not in e.lower()])
        await b.close()
    await rn.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
