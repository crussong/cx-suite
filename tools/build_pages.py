#!/usr/bin/env python3
"""Builds the per-app pages of the CX Suite site.

Sources:  apps/apps.json            list of apps (name, version, download, card text)
          apps/<id>/content.json   page content (tagline, intro, screenshots, features, ...)
          apps/<id>/shot-N.webp    screenshots
          apps/<id>/content.de.json German text of the page plus the German card ("card": tag/text/chips)
Output:   apps/<id>/index.html     one page per app (English)
          de/apps/<id>/index.html  the same page in German (screenshots are shared)
          index.html, de/index.html the app data between the @apps-begin / @apps-end markers

Run from anywhere:  python3 tools/build_pages.py
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = "https://github.com/crussong/cx-suite/releases/latest/download/"
e = lambda s: html.escape(str(s), quote=True)

# 24px stroke icons (round caps/joins); names are the ones content.json may use.
ICONS = {
 "play": '<path d="M7 4.5v15l12-7.5z"/>',
 "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>',
 "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/>',
 "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 "keyboard": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M8 14h8"/>',
 "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
 "crop": '<path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/>',
 "share": '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/>',
 "zap": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
 "palette": '<path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.6-.8 1.6-1.6 0-.5-.2-.8-.5-1.2-.3-.3-.5-.7-.5-1.2 0-.9.7-1.6 1.6-1.6H16a5 5 0 0 0 5-5c0-4-4-7.4-9-7.4z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10.5" cy="7" r="1"/><circle cx="15.5" cy="8" r="1"/>',
 "music": '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
 "tag": '<path d="M3 12V4a1 1 0 0 1 1-1h8l9 9-9 9z"/><circle cx="8" cy="8" r="1.5"/>',
 "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
 "download": '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "subtitles": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 13h4M14 13h3M7 16h10"/>',
 "monitor": '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
 "mouse": '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/>',
 "sparkles": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
 "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
 "refresh": '<path d="M20 11a8 8 0 0 0-14.7-4.4L3 9"/><path d="M3 4v5h5"/><path d="M4 13a8 8 0 0 0 14.7 4.4L21 15"/><path d="M21 20v-5h-5"/>',
 "list": '<path d="M9 6h12M9 12h12M9 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
 "star": '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
 "edit": '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
 "wand": '<path d="M4 20L16 8"/><path d="M14 6l4 4"/><path d="M19 2v3M17.5 3.5h3M6 3v2M5 4h2M20 14v2M19 15h2"/>',
 "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7L11.5 6.8"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.5-1.5"/>',
 "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 "upload": '<path d="M12 16V5M7 10l5-5 5 5M5 20h14"/>',
 "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
 "text": '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
 "sliders": '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
 "cloud-off": '<path d="M3 3l18 18"/><path d="M8.5 6.3A6 6 0 0 1 17.7 10h.3a4 4 0 0 1 2.4 7.2M17 19H7a5 5 0 0 1-1.6-9.7"/>',
 "maximize": '<path d="M8 3H5a2 2 0 0 0-2 2v3M16 3h3a2 2 0 0 1 2 2v3M8 21H5a2 2 0 0 1-2-2v-3M16 21h3a2 2 0 0 0 2-2v-3"/>',
 "copy": '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
 "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
}
def icon(name, cls="ic"):
    p = ICONS.get(name, ICONS["sparkles"])
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'

def keys(k):
    parts = re.split(r'\s*\+\s*(?=.)', k) if k != "+" else ["+"]
    return '<span class="keys">' + '<span class="plus">+</span>'.join(f"<kbd>{e(p)}</kbd>" for p in parts) + "</span>"

PAGE_CSS = """
.crumbs{padding:26px 0 0;font-size:14px;color:var(--muted)}
.crumbs a{text-decoration:none;color:var(--muted)} .crumbs a:hover{color:var(--ink)}
.apphero{padding:26px 0 40px;position:relative;overflow:hidden}
.apphero:before{content:"";position:absolute;inset:-200px -10% auto auto;width:640px;height:640px;background:radial-gradient(closest-side,rgba(255,90,60,.13),transparent);pointer-events:none}
.apphead{display:grid;grid-template-columns:auto 1fr auto;gap:26px;align-items:center;position:relative}
.apphead img.icon{width:104px;height:104px;border-radius:26px;box-shadow:0 24px 60px -16px rgba(255,90,60,.35)}
.apphead h1{font-size:clamp(36px,5vw,56px);line-height:1;margin:8px 0 8px}
.apphead .tagline{font-size:20px;color:#c9ced6;margin:0}
.apphead .side{display:flex;flex-direction:column;align-items:flex-end;gap:8px}
.apphead .side .ver{font:500 12px "JetBrains Mono",ui-monospace,monospace;color:var(--dim)}
.intro{max-width:760px;color:#c9ced6;font-size:17px;margin:26px 0 0;position:relative}
.shot{position:relative;margin:0;border-radius:16px;overflow:hidden;border:1px solid var(--line);background:var(--panel);cursor:zoom-in}
.shot img{display:block;width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;background:#0b0d10}
.shot figcaption{padding:12px 16px;font-size:14px;color:var(--muted);border-top:1px solid var(--line)}
.shot .mock{position:absolute;top:12px;right:12px;font:600 10px/1 Inter,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);background:rgba(15,17,21,.82);border:1px solid var(--line2);padding:6px 8px;border-radius:7px}
.shot.lead{margin-top:34px;box-shadow:0 40px 100px -40px rgba(0,0,0,.8)}
.gallery{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}
.feats{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.feat{padding:22px;border-radius:var(--r);background:var(--panel);border:1px solid var(--line)}
.feat .ic{width:40px;height:40px;padding:9px;border-radius:11px;background:rgba(255,90,60,.12);color:var(--accent);margin-bottom:14px}
.feat h3{font-size:18px;margin-bottom:6px}
.feat p{margin:0;color:#c9ced6;font-size:15px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
.box{border-radius:var(--r);background:var(--panel);border:1px solid var(--line);padding:8px 22px}
.box h3{font-size:18px;padding:14px 0 6px}
.rows{width:100%;border-collapse:collapse;font-size:15px}
.rows td{padding:11px 0;border-top:1px solid var(--line);vertical-align:top}
.rows tr:first-child td{border-top:0}
.rows td:first-child{color:var(--muted);padding-right:18px;white-space:nowrap;width:1%}
.rows td:last-child{color:#d5d9df}
.keys{display:inline-flex;align-items:center;gap:4px;flex-wrap:nowrap;white-space:nowrap}
.keys .plus{color:var(--dim);font-size:12px}
.more{display:flex;flex-wrap:wrap;gap:10px}
.more a{display:flex;align-items:center;gap:10px;text-decoration:none;padding:8px 14px 8px 8px;border-radius:12px;background:var(--panel);border:1px solid var(--line);font-weight:500;font-size:14px;transition:border-color .15s,transform .15s}
.more a:hover{border-color:var(--line2);transform:translateY(-2px)}
.more img{width:32px;height:32px;border-radius:8px}
.lb{position:fixed;inset:0;z-index:50;background:rgba(5,6,8,.92);display:none;align-items:center;justify-content:center;flex-direction:column;gap:14px;padding:24px}
.lb.on{display:flex}
.lb img{max-width:100%;max-height:calc(100vh - 110px);border-radius:10px;box-shadow:0 30px 80px rgba(0,0,0,.6)}
.lb .cap{color:#c9ced6;font-size:15px;text-align:center}
.lb button{position:absolute;top:50%;transform:translateY(-50%);width:46px;height:46px;border-radius:50%;border:1px solid var(--line2);background:var(--panel2);color:var(--ink);font-size:22px;cursor:pointer}
.lb button:hover{background:#262b34}
.lb .prev{left:18px} .lb .next{right:18px}
.lb .x{top:28px;right:18px;transform:none}
@media (max-width:860px){
  .apphead{grid-template-columns:auto 1fr}
  .apphead .side{grid-column:1/-1;align-items:flex-start;flex-direction:row;flex-wrap:wrap}
  .apphead img.icon{width:72px;height:72px;border-radius:18px}
  .gallery,.feats,.two{grid-template-columns:1fr}
  .lb button.prev,.lb button.next{display:none}
  .two>*{min-width:0}
  .keys{flex-wrap:wrap;white-space:normal}
  .rows td:first-child{white-space:normal;width:38%}
  .rows td{overflow-wrap:anywhere}
}
/* CX DNA: contour lines and red glow in the app hero */
.apphero:before{inset:-420px -360px auto auto;width:1100px;height:1100px;background:radial-gradient(closest-side,rgba(255,82,44,.20),rgba(160,28,20,.10) 55%,transparent)}
.apphero:after{content:"";position:absolute;top:-520px;right:-640px;width:1400px;height:1200px;background:url(rings.svg) center/contain no-repeat;opacity:.35;pointer-events:none;-webkit-mask:radial-gradient(closest-side,#000,transparent);mask:radial-gradient(closest-side,#000,transparent)}
.apphero>*{position:relative;z-index:1}
"""

DL_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>'

SITE = "https://crussong.github.io/cx-suite/"
# Page chrome in both languages. English pages live in apps/<id>/, German ones in de/apps/<id>/.
UI = {
 "en": dict(all_apps="All apps", install="Install", faq="FAQ", apps="Apps", shots_label="Screenshots", shots_h="A closer look",
            feat_label="Features", feat_h="What it does", keys_h="Keyboard shortcuts", det_h="Details", more_h="More apps",
            version="Version", lang_k="Language", lang_v="German or English – switch it in the app (default: the Windows language)",
            hub_note="Tip: with CX Hub, just download the ZIP – the Hub installs it.", win="Windows 10 &amp; 11",
            mock="Preview", mock_t="Recreated from the app’s layout – the real window looks the same",
            footer="CX Suite · German &amp; English · built for my own desktop, shared with everyone.", releases="All releases",
            close="Close", prev="Previous", next="Next", other="Deutsch", other_short="DE", other_code="de"),
 "de": dict(all_apps="Alle Apps", install="Installieren", faq="FAQ", apps="Apps", shots_label="Screenshots", shots_h="Genauer hingeschaut",
            feat_label="Funktionen", feat_h="Was sie kann", keys_h="Tastenkürzel", det_h="Details", more_h="Weitere Apps",
            version="Version", lang_k="Sprache", lang_v="Deutsch oder Englisch – umschaltbar in der App (Standard: die Windows-Sprache)",
            hub_note="Tipp: Mit CX Hub lädst du einfach die ZIP herunter – der Hub installiert sie.", win="Windows 10 &amp; 11",
            mock="Vorschau", mock_t="Nach dem Layout der App nachgebaut – das echte Fenster sieht genauso aus",
            footer="CX Suite · Deutsch &amp; Englisch · für meinen eigenen Desktop gebaut, mit allen geteilt.", releases="Alle Releases",
            close="Schließen", prev="Zurück", next="Weiter", other="English", other_short="EN", other_code="en"),
}

def og_meta(title, desc, url, img, lang):
    """Link previews (Discord, Slack, X, …): large image card in the CX accent colour."""
    return "\n".join([
        '<meta name="theme-color" content="#ff5a3c">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="CX Suite">',
        f'<meta property="og:locale" content="{"de_DE" if lang == "de" else "en_US"}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:image" content="{e(img)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{e(title)}">',
        '<meta name="twitter:card" content="summary_large_image">'])

def loc_shot(app_id, f, lang):
    base, ext = os.path.splitext(f)
    lf = f"{base}.{lang}{ext}"
    return lf if os.path.exists(os.path.join(ROOT, "apps", app_id, lf)) else f

def size_txt(size, lang):
    return size.replace(".", ",") if lang == "de" else size

# Language switch: remembers the choice; English pages send German browsers to /de/ once, unless English was chosen.
def lang_head(lang, other_href):
    if lang != "en":
        return ""
    return ('<script>try{if(!localStorage.getItem("cx-lang")&&/^de\\b/i.test((navigator.languages&&navigator.languages[0])||navigator.language||""))'
            f'location.replace("{other_href}"+location.hash)}}catch(e){{}}</script>')

def lang_link(L, href):
    return (f'<a class="lang" href="{href}" hreflang="{L["other_code"]}" lang="{L["other_code"]}" title="{L["other"]}" '
            f'onclick="try{{localStorage.setItem(\'cx-lang\',\'{L["other_code"]}\')}}catch(e){{}}">{L["other_short"]}</a>')

def page(a, c, apps, lang="en"):
    L = UI[lang]
    up = "../../" if lang == "en" else "../../../"          # to the site root
    home = "../../"                                           # to this language's start page
    shotdir = "" if lang == "en" else f"{up}apps/{a['id']}/"
    other_href = f"../../de/apps/{a['id']}/" if lang == "en" else f"../../../apps/{a['id']}/"
    shots = c.get("screenshots", [])
    if lang != "en":  # German screenshots (shot-1.de.webp) where they exist, else the English ones
        shots = [dict(s, file=loc_shot(a["id"], s["file"], lang)) for s in shots]
    def fig(i, s, cls=""):
        mock = f'<span class="mock" title="{L["mock_t"]}">{L["mock"]}</span>' if s.get("mock") else ""
        return (f'<figure class="shot {cls}" data-i="{i}"><img src="{e(shotdir + s["file"])}" alt="{e(s.get("caption",""))}" loading="{"eager" if i==0 else "lazy"}" width="1440" height="900">'
                f'{mock}<figcaption>{e(s.get("caption",""))}</figcaption></figure>')
    hero = fig(0, shots[0], "lead") if shots else ""
    gallery = "".join(fig(i, s) for i, s in enumerate(shots) if i > 0)
    feats = "".join(f'<div class="feat">{icon(f.get("icon"))}<h3>{e(f["title"])}</h3><p>{e(f["text"])}</p></div>' for f in c.get("features", []))
    sc = c.get("shortcuts") or []
    det = c.get("details") or []
    det_rows = "".join(f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in det)
    det_rows += f'<tr><td>{L["lang_k"]}</td><td>{L["lang_v"]}</td></tr>'
    det_rows += f'<tr><td>{L["version"]}</td><td>{e(a["ver"])}</td></tr>' if not any(k.lower()=="version" for k,_ in det) else ""
    sc_html = (f'<div class="box"><h3>{L["keys_h"]}</h3><table class="rows">' +
               "".join(f"<tr><td>{keys(k)}</td><td>{e(d)}</td></tr>" for k, d in sc) + "</table></div>") if sc else ""
    det_html = f'<div class="box"><h3>{L["det_h"]}</h3><table class="rows">{det_rows}</table></div>'
    lower = f'<div class="two">{sc_html}{det_html}</div>' if sc else f'<div class="two">{det_html}</div>'
    more = "".join(f'<a href="../{o["id"]}/"><img src="{up}assets/icons/{o["id"]}.png" alt="">{e(o["name"])}</a>' for o in apps if o["id"] != a["id"])
    hub_note = "" if a.get("hub") else f'<div class="meta" style="color:var(--dim);font-size:13px">{L["hub_note"]}</div>'
    shots_js = json.dumps([{"src": shotdir + s["file"], "cap": s.get("caption", "")} for s in shots], ensure_ascii=False).replace("</", "<\\/")
    desc = c.get("tagline") or a["text"]
    en_url, de_url = f'{SITE}apps/{a["id"]}/', f'{SITE}de/apps/{a["id"]}/'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(a["name"])} · CX Suite</title>
{lang_head(lang, other_href)}
<meta name="description" content="{e(a["name"])} – {e(desc)}">
{og_meta(f'{a["name"]} · CX Suite', desc, de_url if lang == "de" else en_url, f'{SITE}og/{a["id"]}-{lang}.jpg', lang)}
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="de" href="{de_url}">
<link rel="icon" href="{up}assets/icons/{a["id"]}.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="stylesheet" href="{up}assets/app.css">
</head>
<body>

<nav><div class="wrap">
  <a class="brand" href="{home}"><img src="{up}assets/cx-logo-orange.svg" alt="">CX Suite</a>
  <div class="links">
    <a href="{home}#apps" class="keep">{L["all_apps"]}</a>
    <a href="{home}#start">{L["install"]}</a>
    <a href="{home}#fragen">{L["faq"]}</a>
    {lang_link(L, other_href)}
  </div>
</div></nav>

<header class="apphero"><div class="wrap">
  <div class="crumbs"><a href="{home}#apps">{L["apps"]}</a> / {e(a["name"])}</div>
  <div style="height:22px"></div>
  <div class="apphead">
    <img class="icon" src="{up}assets/icons/{a["id"]}.png" alt="">
    <div>
      <span class="label">{e(a["tag"])}</span>
      <h1>{e(a["name"])}</h1>
      <p class="tagline">{e(c.get("tagline", ""))}</p>
    </div>
    <div class="side">
      <a class="btn primary" href="{REL + a["file"]}">{DL_SVG}Download · {e(size_txt(a["size"], lang))}</a>
      <span class="ver">v{e(a["ver"])} · {L["win"]}</span>
    </div>
  </div>
  <p class="intro">{e(c.get("intro", ""))}</p>
  {hub_note}
  {hero}
</div></header>

{f'<section><div class="wrap"><div class="head"><div><span class="label">{L["shots_label"]}</span><h2>{L["shots_h"]}</h2></div></div><div class="gallery">{gallery}</div></div></section>' if gallery else ""}

<section><div class="wrap">
  <div class="head"><div><span class="label">{L["feat_label"]}</span><h2>{L["feat_h"]}</h2></div></div>
  <div class="feats">{feats}</div>
</div></section>

<section><div class="wrap">
  {lower}
</div></section>

<section><div class="wrap">
  <div class="head"><div><span class="label">CX Suite</span><h2>{L["more_h"]}</h2></div></div>
  <div class="more">{more}</div>
</div></section>

<footer><div class="wrap">
  <span>{L["footer"]}</span>
  <span><a href="https://github.com/crussong/cx-suite/releases">{L["releases"]}</a></span>
</div></footer>

<div class="lb" id="lb" role="dialog" aria-modal="true"><button class="x" aria-label="{L["close"]}">×</button><button class="prev" aria-label="{L["prev"]}">‹</button><img alt=""><div class="cap"></div><button class="next" aria-label="{L["next"]}">›</button></div>
<script>
const SHOTS = {shots_js};
const lb = document.getElementById("lb"), im = lb.querySelector("img"), cap = lb.querySelector(".cap");
let cur = 0;
function show(i){{ cur = (i + SHOTS.length) % SHOTS.length; im.src = SHOTS[cur].src; im.alt = cap.textContent = SHOTS[cur].cap; lb.classList.add("on"); }}
function hide(){{ lb.classList.remove("on"); }}
document.querySelectorAll(".shot").forEach(f => f.addEventListener("click", () => show(+f.dataset.i)));
lb.querySelector(".prev").onclick = ev => {{ ev.stopPropagation(); show(cur - 1); }};
lb.querySelector(".next").onclick = ev => {{ ev.stopPropagation(); show(cur + 1); }};
lb.querySelector(".x").onclick = hide;
lb.addEventListener("click", ev => {{ if (ev.target === lb) hide(); }});
addEventListener("keydown", ev => {{ if (!lb.classList.contains("on")) return;
  if (ev.key === "Escape") hide(); else if (ev.key === "ArrowLeft") show(cur - 1); else if (ev.key === "ArrowRight") show(cur + 1); }});
</script>
</body>
</html>
"""

def de_app(a, cde):
    """The apps.json entry with the German card text."""
    d = dict(a)
    card = cde.get("card") or {}
    for k in ("tag", "text", "chips"):
        if k in card: d[k] = card[k]
    d["size"] = size_txt(a["size"], "de")
    return d

def check_de(a, c, cde):
    """content.de.json must mirror content.json, so a page can't silently miss a translation."""
    for k in ("screenshots", "features", "shortcuts", "details"):
        if len(c.get(k) or []) != len(cde.get(k) or []):
            sys.exit(f"{a['id']}: content.de.json has {len(cde.get(k) or [])} {k}, content.json {len(c.get(k) or [])}")
    for s, t in zip(c.get("screenshots", []), cde.get("screenshots", [])):
        if s["file"] != t["file"]: sys.exit(f"{a['id']}: German screenshot list differs ({t['file']})")
    if not all(k in (cde.get("card") or {}) for k in ("tag", "text", "chips")):
        sys.exit(f"{a['id']}: content.de.json needs card.tag/text/chips")

def fill(path, apps, built):
    h = open(path, encoding="utf-8").read()
    # no "New" badges on the site (owner's wish): isNew is never passed on
    grid = [{k: v for k, v in a.items() if k not in ("hub", "isNew")} for a in apps if not a.get("hub")]
    for a in grid: a["page"] = a["id"] in built
    sizes = {a["file"]: a["size"] for a in apps}
    data = ("// @apps-begin (generated by tools/build_pages.py from apps/apps.json)\n"
            f"const SIZES = {json.dumps(sizes, ensure_ascii=False)};\n"
            f"const HUB_PAGE = {json.dumps('hub' in built)};\n"
            f"const APPS = {json.dumps(grid, ensure_ascii=False, indent=1)};\n// @apps-end")
    h, n = re.subn(r"// @apps-begin.*?// @apps-end", lambda m: data, h, flags=re.S)
    if n != 1: sys.exit(f"{path}: markers not found")
    open(path, "w", encoding="utf-8").write(h)

def main():
    apps = json.load(open(os.path.join(ROOT, "apps", "apps.json"), encoding="utf-8"))
    open(os.path.join(ROOT, "assets", "app.css"), "w", encoding="utf-8").write(PAGE_CSS.lstrip())
    built, missing, apps_de = [], [], []
    for a in apps:
        p = os.path.join(ROOT, "apps", a["id"], "content.json")
        pde = os.path.join(ROOT, "apps", a["id"], "content.de.json")
        if not os.path.exists(p):
            missing.append(a["id"]); apps_de.append(de_app(a, {})); continue
        c = json.load(open(p, encoding="utf-8"))
        for s in c.get("screenshots", []):
            if not os.path.exists(os.path.join(ROOT, "apps", a["id"], s["file"])):
                sys.exit(f"{a['id']}: missing {s['file']}")
        if not os.path.exists(pde):
            sys.exit(f"{a['id']}: missing content.de.json")
        cde = json.load(open(pde, encoding="utf-8"))
        check_de(a, c, cde)
        apps_de.append(de_app(a, cde))
        open(os.path.join(ROOT, "apps", a["id"], "index.html"), "w", encoding="utf-8").write(page(a, c, apps))
        os.makedirs(os.path.join(ROOT, "de", "apps", a["id"]), exist_ok=True)
        built.append(a["id"])
    for a, ade in zip(apps, apps_de):
        if a["id"] not in built: continue
        cde = json.load(open(os.path.join(ROOT, "apps", a["id"], "content.de.json"), encoding="utf-8"))
        open(os.path.join(ROOT, "de", "apps", a["id"], "index.html"), "w", encoding="utf-8").write(page(ade, cde, apps_de, "de"))
    # app data for the start pages
    fill(os.path.join(ROOT, "index.html"), apps, built)
    fill(os.path.join(ROOT, "de", "index.html"), apps_de, built)
    print("built:", ", ".join(built) or "-", "| no content yet:", ", ".join(missing) or "-")

if __name__ == "__main__":
    main()
