// Renders the link-preview images (Discord, Slack, X, …) of the site: 1200×630 JPEGs.
//   og/site-en.jpg, og/site-de.jpg   start pages
//   og/<id>-en.jpg, og/<id>-de.jpg   app pages
// Run after build_pages.py:  node tools/make_og.js   (needs Playwright with Chromium)
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const ROOT = path.dirname(__dirname);
const OUT = path.join(ROOT, "og");
const apps = JSON.parse(fs.readFileSync(path.join(ROOT, "apps/apps.json"), "utf8"));
const url = p => "file://" + path.join(ROOT, p);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const BASE = `<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Inter:wght@400;500;600&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
html,body{width:1200px;height:630px;overflow:hidden;background:#0f1115;color:#eef0f3;font-family:Inter,sans-serif}
.glow{position:absolute;inset:-260px -160px auto auto;width:900px;height:900px;background:radial-gradient(closest-side,rgba(255,90,60,.30),transparent);pointer-events:none}
.glow2{position:absolute;left:-300px;bottom:-420px;width:800px;height:800px;background:radial-gradient(closest-side,rgba(123,92,196,.18),transparent)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:48px 48px;mask-image:linear-gradient(90deg,#000,transparent 70%)}
.brand{position:absolute;left:64px;bottom:52px;display:flex;align-items:center;gap:14px;font:700 26px "Space Grotesk";letter-spacing:-.01em}
.brand img{width:40px;height:40px;border-radius:10px}
.brand span{color:#9098a6;font:500 20px Inter;margin-left:6px}
.bar{position:absolute;left:0;top:0;bottom:0;width:10px;background:linear-gradient(#ff7055,#ff5a3c 60%,#7b5cc4)}
h1{font:700 84px/0.98 "Space Grotesk";letter-spacing:-.035em}
h1 em{font-style:normal;color:#ff5a3c}
.tag{display:inline-block;font:600 15px/1 Inter;letter-spacing:.16em;text-transform:uppercase;color:#ff7055;padding:10px 14px;border:1px solid rgba(255,112,85,.45);border-radius:999px;background:rgba(255,90,60,.08)}
p.sub{font:500 30px/1.32 Inter;color:#c9ced6;letter-spacing:-.01em}
</style>`;

function siteCard(lang) {
  const de = lang === "de";
  const icons = apps.map(a => `<img src="${url("assets/icons/" + a.id + ".png")}">`).join("");
  return BASE + `<style>
.l{position:absolute;left:64px;top:70px;width:620px}
.l p.sub{margin-top:26px;width:560px}
.dock{position:absolute;right:44px;top:92px;display:grid;grid-template-columns:repeat(6,76px);gap:16px;transform:rotate(-6deg);transform-origin:center}
.dock img{width:76px;height:76px;border-radius:19px;box-shadow:0 18px 40px -12px rgba(0,0,0,.7)}
</style><div class="grid"></div><div class="glow"></div><div class="glow2"></div><div class="bar"></div>
<div class="l"><span class="tag">${de ? "Windows 10 &amp; 11 · kostenlos" : "Windows 10 &amp; 11 · free"}</span>
<h1 style="margin-top:30px">${de ? "Dein Desktop.<br>Ein <em>Stil</em>." : "Your desktop.<br>One <em>style</em>."}</h1>
<p class="sub">${de ? `Schnelle Apps für den Alltag – ohne Konto, ohne Werbung, ohne Setup.` : `Fast apps for everyday things – no account, no ads, no setup.`}</p></div>
<div class="dock">${icons}</div>
<div class="brand"><img src="${url("assets/cx-logo-orange.svg")}">CX Suite<span>crussong.github.io/cx-suite</span></div>`;
}

// German pages use shot-N.de.webp when it exists
function locShot(id, f, lang) {
  if (lang === "en") return f;
  const lf = f.replace(/(\.[a-z]+)$/, "." + lang + "$1");
  return fs.existsSync(path.join(ROOT, "apps", id, lf)) ? lf : f;
}

function appCard(a, c, lang) {
  const de = lang === "de";
  const shot = (c.screenshots || [])[0];
  return BASE + `<style>
.l{position:absolute;left:64px;top:64px;width:560px}
.l .icon{width:112px;height:112px;border-radius:28px;box-shadow:0 24px 60px -16px rgba(255,90,60,.45)}
.l h1{margin-top:26px;font-size:${a.name.length > 9 ? 76 : 84}px}
.l p.sub{margin-top:18px}
.shot{position:absolute;left:640px;top:96px;width:760px;border-radius:18px;overflow:hidden;border:1px solid #3a404b;box-shadow:0 40px 90px -30px rgba(0,0,0,.9);transform:perspective(1600px) rotateY(-14deg) rotateX(4deg);transform-origin:left center}
.shot img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;object-position:left top}
</style><div class="grid"></div><div class="glow"></div><div class="glow2"></div><div class="bar"></div>
<div class="l"><img class="icon" src="${url("assets/icons/" + a.id + ".png")}">
<h1>${esc(a.name)}</h1><p class="sub">${esc(c.tagline || "")}</p></div>
${shot ? `<div class="shot"><img src="${url("apps/" + a.id + "/" + locShot(a.id, shot.file, lang))}"></div>` : ""}
<div class="brand"><img src="${url("assets/cx-logo-orange.svg")}">CX Suite<span>${de ? "kostenlos für Windows" : "free for Windows"}</span></div>`;
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  const shoot = async (html, name) => {
    const f = path.join(OUT, ".tmp.html");
    fs.writeFileSync(f, html);
    await p.goto("file://" + f, { waitUntil: "networkidle" });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(OUT, name), type: "jpeg", quality: 86 });
  };
  for (const lang of ["en", "de"]) await shoot(siteCard(lang), `site-${lang}.jpg`);
  for (const a of apps) {
    const c = JSON.parse(fs.readFileSync(path.join(ROOT, "apps", a.id, "content.json"), "utf8"));
    const cd = JSON.parse(fs.readFileSync(path.join(ROOT, "apps", a.id, "content.de.json"), "utf8"));
    await shoot(appCard(a, c, "en"), `${a.id}-en.jpg`);
    await shoot(appCard({ ...a, ...(cd.card || {}) }, cd, "de"), `${a.id}-de.jpg`);
  }
  fs.unlinkSync(path.join(OUT, ".tmp.html"));
  await b.close();
  console.log("og images:", fs.readdirSync(OUT).length);
})();
