#!/usr/bin/env python3
"""Builds a country Stack site from src/site.json (French Stack, UAE Stack; 17 Dec 2026).

One generator, one config per country. It writes the home page, the sovereign AI page (and its
editions in other languages), /deploy/ with one page per open weight model, the four Hyper
Anthologies platform pages, /about/, /contact/, the sitemap, robots.txt, llms.txt and a Markdown
copy of every page. Run again after any change to src/site.json:  python3 build.py
Rules that bind this file are in ~/.claude/scheduled-tasks/pakistan-stack-daily/SKILL.md.
"""
import datetime, html, json, os, re, subprocess, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "src", "site.json")))
ORIGIN, STACK, DOMAIN = "https://" + S["domain"], S["stack"], S["domain"]
CONTACT_API = "https://lcll5vyvjrrxp36bihshi3bqoy0sccmd.lambda-url.us-east-1.on.aws/"  # shared contact backend; this domain must be in its allowed origins before the form works
DEPLOY_DAY = S["facts_read"]
DEPLOY, PLAT_FIT = S["models"], S["fit"]
PAGES, TITLES, ALT = [], {}, {}  # ALT: path -> {lang: path} for hreflang
VERIFY = {"google5c8034f5c559d4ab.html": "google-site-verification: google5c8034f5c559d4ab.html",
          "BingSiteAuth.xml": '<?xml version="1.0"?>\n<users>\n\t<user>46BBC66EF7F3D4373C1B99162097366F</user>\n</users>\n'}
GA_ID = S.get("ga4", "")
GA = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n'
      f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA_ID}')</script>\n") if GA_ID else ""
MARK = ('<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M3 17.5 12 22l9-4.5" fill="none" stroke="currentColor" stroke-width="1.5"/>'
        f'<path d="M3 12.5 12 17l9-4.5" fill="none" stroke="{S["mark"][0]}" stroke-width="1.5"/><path d="M12 2 3 6.5 12 11l9-4.5z" fill="{S["mark"][1]}"/></svg>')
HEAD = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{origin}{path}">
{extra}<script>document.documentElement.className='js'</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@200;300;400;500&family=Geist+Mono:wght@400&display=swap" rel="stylesheet">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/styles.css">
</head>
"""
NAV = [(S["sov"]["path"], "Sovereignty"), ("/deploy/", "Deploy"), ("/hyper-ontology/", "Hyper Ontology"), ("/hyper-pragma/", "Hyper Pragma"),
       ("/hyper-engram/", "Hyper Engram"), ("/hyper-noesis/", "Hyper Noesis"), ("/blog/", "Blog"), ("/about/", "About")]
ORG = {"@type": "Organization", "@id": ORIGIN + "/#org", "name": STACK, "alternateName": S["alt_name"], "url": ORIGIN + "/",
       "logo": ORIGIN + "/brand/logo.png", "description": S["faq"][0][1], "parentOrganization": {"@type": "Organization", "name": "CodeNinja"}}


def e(s):
    return html.escape(str(s), quote=True)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>\n"


def nav(active=""):
    links = "".join(f'    <a href="{p}"{" class=\"on\" aria-current=\"page\"" if p == active else ""}>{t}</a>\n' for p, t in NAV)
    a, b = S["logo"]
    return f'''<header class="nav" id="nav">
  <a class="logo" href="/" aria-label="{e(STACK)}">{MARK}<span>{a} <b>{b}</b></span><small>(a project of CodeNinja)</small></a>
  <nav class="links" id="links">
{links}    <a class="m-only" href="/contact/">Talk to us</a>
  </nav>
  <a class="btn white" href="/contact/">Talk to us</a>
  <button class="burger" type="button" aria-label="Menu" aria-controls="links"><i></i><i></i></button>
</header>'''


def footer():
    a, b = S["logo"]
    models = "".join(f'<a href="/deploy/{m["slug"]}/">{e(m["name"])}</a>' for m in DEPLOY)
    langs = "".join(f'<a href="{p}">{e(t)}</a>' for p, t in S.get("lang_links", []))
    return f'''<footer class="foot">
  <div class="foot-in">
    <div class="brand">
      <a class="logo" href="/">{MARK}<span>{a} <b>{b}</b></span></a>
      <p>{e(S["foot_line"])}</p>
    </div>
    <div><p class="mono">Platforms</p><a href="/hyper-ontology/">Hyper Ontology</a><a href="/hyper-pragma/">Hyper Pragma</a><a href="/hyper-engram/">Hyper Engram</a><a href="/hyper-noesis/">Hyper Noesis</a></div>
    <div><p class="mono">Deploy</p><a href="/deploy/">Every model we deploy</a>{models}<a href="/deploy/releases/">Release record</a></div>
    <div><p class="mono">The Stack</p><a href="{S["sov"]["path"]}">{e(S["sov"]["nav"])}</a>{langs}</div>
    <div><p class="mono">Company</p><a href="/about/">About</a><a href="/blog/">Blog</a><a href="/contact/">Contact</a></div>
  </div>
  <p class="mono legal">© 2026 {e(STACK)}</p>
</footer>'''


def meta_tags(path, title, desc, lang="en"):
    url, name = ORIGIN + path, title.split(" | ")[0]
    out = (f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{e(STACK)}">\n'
           f'<meta property="og:title" content="{e(name)}">\n<meta property="og:description" content="{e(desc)}">\n'
           f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{ORIGIN}/brand/og.png">\n'
           f'<meta name="twitter:card" content="summary_large_image">\n')
    for lg, p in ALT.get(path, {}).items():
        out += f'<link rel="alternate" hreflang="{lg}" href="{ORIGIN}{p}">\n'
    if path == "/":
        out += ld({"@context": "https://schema.org", "@graph": [ORG, {"@type": "WebSite", "@id": ORIGIN + "/#site", "name": STACK, "url": ORIGIN + "/", "publisher": {"@id": ORIGIN + "/#org"}}]})
    else:
        parts = [x for x in path.strip("/").split("/") if x]
        crumbs = [{"@type": "ListItem", "position": 1, "name": STACK, "item": ORIGIN + "/"}]
        for i, part in enumerate(parts):
            crumbs.append({"@type": "ListItem", "position": i + 2, "name": name if i == len(parts) - 1 else part.replace("-", " ").title(),
                           "item": ORIGIN + "/" + "/".join(parts[:i + 1]) + "/"})
        out += ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs})
    if S.get("feed"):  # move 64 (24 Dec 2026): the release feed, linked from every page head
        out += f'<link rel="alternate" type="application/atom+xml" title="{e(S["feed"]["title"])}" href="{ORIGIN}/deploy/releases/feed.xml">\n'
    return out + GA


def write(path, title, desc, body, active="", cls="sub", head="", lang="en"):
    out = os.path.join(HERE, path.strip("/"))
    os.makedirs(out, exist_ok=True)
    PAGES.append(path)
    TITLES[path] = (title, desc, lang)
    with open(os.path.join(out, "index.html"), "w") as f:
        f.write(HEAD.format(lang=lang, title=e(title), desc=e(desc), origin=ORIGIN, path=path, extra=meta_tags(path, title, desc, lang) + head)
                + f'<body class="{cls}">\n' + nav(active) + '\n<main id="top">\n' + renumber(body) + "\n</main>\n" + footer()
                + '\n<script src="/site.js"></script>\n</body>\n</html>\n')


def renumber(htm):
    n = [0]

    def f(m):
        n[0] += 1
        return f"<b>§{n[0]:02d}</b>"
    return re.sub(r"<b>§00</b>", f, htm)


def hero(kicker, title, lead, extra="", img=""):
    pic = f' style="--pic:url({img})"' if img else ""
    return f"""<section class="film short pagehero{' pic' if img else ''}">
  <div class="plate"{pic} aria-hidden="true"></div>
  <div class="inner">
    <p class="mono">{e(kicker)}</p>
    <h1>{e(title)}</h1>
    <p class="filmlead">{e(lead)}</p>
    {extra}
  </div>
</section>"""


def sec(label, title, lead, extra="", cls="", sid=""):
    i = f' id="{sid}"' if sid else ""
    return f"""<section class="sec {cls}"{i}>
  <div class="lab mono"><b>§00</b> {label} <i></i></div>
  <div class="body" data-glide>
    <h2 class="h">{title}</h2>
    <p class="lead">{lead}</p>
    {extra}
  </div>
</section>"""


def cta_end(lang="en"):
    t = S["cta"][lang]
    return f"""<section class="film short end" id="start">
  <div class="plate" aria-hidden="true"></div>
  <div class="inner" data-glide>
    <p class="mono">{e(t[0])}</p>
    <h2>{e(t[1])}</h2>
    <p class="filmlead">{e(t[2])}</p>
    <div class="cta"><a class="btn white" href="/contact/">{e(t[3])}</a><a class="btn line" href="/deploy/">{e(t[4])}</a></div>
  </div>
</section>"""


FEAT_JS = """<script>(function(){var r=document.getElementById('platform');if(!r)return;var t=r.querySelector('.ftrack'),cs=[].slice.call(t.querySelectorAll('.card')),ch=[].slice.call(r.querySelectorAll('.chips a')),pv=r.querySelector('.prev'),nx=r.querySelector('.next');
function cur(){var x=t.scrollLeft,b=0,d=1e9;cs.forEach(function(c,i){var q=Math.abs(c.offsetLeft-cs[0].offsetLeft-x);if(q<d){d=q;b=i}});return b}
function to(i){i=Math.max(0,Math.min(cs.length-1,i));t.scrollTo({left:cs[i].offsetLeft-cs[0].offsetLeft,behavior:'smooth'})}
function mark(){var i=cur();ch.forEach(function(a,j){a.classList.toggle('on',j===i)});pv.disabled=t.scrollLeft<4;nx.disabled=t.scrollLeft+t.clientWidth>=t.scrollWidth-4}
ch.forEach(function(a,j){a.addEventListener('click',function(e){e.preventDefault();to(j)})});pv.addEventListener('click',function(){to(cur()-1)});nx.addEventListener('click',function(){to(cur()+1)});
t.addEventListener('scroll',function(){requestAnimationFrame(mark)},{passive:true});
var down=false,sx=0,sl=0,moved=false;t.addEventListener('pointerdown',function(e){if(e.pointerType!=='mouse')return;down=true;moved=false;sx=e.clientX;sl=t.scrollLeft});
window.addEventListener('pointermove',function(e){if(!down)return;var dx=e.clientX-sx;if(Math.abs(dx)>4){moved=true;t.classList.add('drag')}t.scrollLeft=sl-dx});
window.addEventListener('pointerup',function(){if(!down)return;down=false;if(moved){t.classList.remove('drag');to(cur())}});
t.addEventListener('click',function(e){if(moved){e.preventDefault();moved=false}},true);
var DWELL=3200,el=0,seen=false,still=matchMedia('(prefers-reduced-motion: reduce)').matches;
function touch(){el=0;paint()}function paint(){var i=cur();ch.forEach(function(a,j){a.style.setProperty('--p',j===i?Math.min(1,el/DWELL):0)})}
['wheel','touchstart','pointerdown','keydown'].forEach(function(ev){r.addEventListener(ev,touch,{passive:true})});
if('IntersectionObserver' in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting},{threshold:.4}).observe(t);else seen=true;
var lt=0;function loop(ts){var dt=lt?Math.min(ts-lt,100):0;lt=ts;if(seen&&!document.hidden&&!down){el+=dt;if(el>=DWELL){el=0;var i=cur();to(i>=cs.length-1?0:i+1)}paint()}requestAnimationFrame(loop)}if(!still)requestAnimationFrame(loop);
mark()})();</script>"""

GLIDE_JS = """<script>(function(){function init(){if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
var els=[].slice.call(document.querySelectorAll('[data-glide]'));if(!els.length)return;
var S=els.map(function(e){e.style.willChange='transform,opacity';e.style.transformOrigin='50% 0';
 var tx=[].slice.call(e.querySelectorAll('h2')).map(function(t){var cs=getComputedStyle(t),lh=parseFloat(cs.lineHeight);if(isNaN(lh))lh=parseFloat(cs.fontSize)*1.15;return {el:t,lh:lh}});
 return {el:e,cur:-1,tgt:0,tx:tx}});
function ease(x){return 1-Math.pow(1-x,3)}
function paint(o){var p=o.cur,e=o.el;e.style.transform='translate3d(0,'+((1-p)*170).toFixed(1)+'px,0) scale('+(.95+.05*p).toFixed(4)+')';e.style.opacity=(.18+.82*p).toFixed(3);
 o.tx.forEach(function(t){t.el.style.lineHeight=(t.lh*(1+.3*(1-p))).toFixed(1)+'px'})}
function measure(){var vh=window.innerHeight;S.forEach(function(o){var top=o.el.parentElement.getBoundingClientRect().top;o.tgt=ease(Math.max(0,Math.min(1,(vh-top)/(vh*.9))));if(o.cur<0||document.hidden){o.cur=o.tgt;paint(o)}})}
var run=false;function loop(){var busy=false;S.forEach(function(o){var d=o.tgt-o.cur;if(Math.abs(d)>.0008){o.cur+=d*.11;busy=true;paint(o)}else if(d){o.cur=o.tgt;paint(o)}});if(busy)requestAnimationFrame(loop);else run=false}
function kick(){measure();if(!run&&!document.hidden){run=true;requestAnimationFrame(loop)}}
window.addEventListener('scroll',kick,{passive:true});window.addEventListener('resize',kick);measure()}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init()})();</script>"""

PLAT = [  # (key, name, layer, path, what it is)
    ("pragma", "Hyper Pragma", "The Agentic Layer", "/hyper-pragma/",
     "Hyper Pragma turns the context of your operation into governed action. Agents run inside your boundary, on weights you hold, and a named person approves every action that matters."),
    ("ontology", "Hyper Ontology", "The Foundation Layer", "/hyper-ontology/",
     "Hyper Ontology carries what your operation means and how it moves: every object, field and link with a meaning an agent can read, and only the actions that are legal right now under the rules you set."),
    ("engram", "Hyper Engram", "The Memory Layer", "/hyper-engram/",
     "Hyper Engram keeps the decisions and the judgment created through the work, as memory that never leaves your boundary. When there is enough of it, that judgment is distilled into model weights you own."),
    ("noesis", "Hyper Noesis", "The Interpretability Layer", "/hyper-noesis/",
     "Hyper Noesis makes the intelligence you own inspectable. It opens the model, surfaces the concepts it judges with, and watches them for drift. It is possible only because the weights are yours."),
]
PTITLE = {"pragma": "Hyper Pragma: Governed AI Agents on Open Weights", "ontology": "Hyper Ontology: Your Operation Written Down as Code",
          "engram": "Hyper Engram: The AI Memory You Own", "noesis": "Hyper Noesis: Inspect the AI Model You Hold"}


def plat_block(lang="en"):
    d = S["plat"][lang]
    rows = "".join(f'<li><a href="{path}"><h3><span>Hyper</span> {e(name.split(" ", 1)[1])}</h3><p>{e(d[key])}</p><i class="mono" aria-hidden="true">/0.{i}</i></a></li>'
                   for i, (key, name, _l, path, _w) in enumerate(PLAT, 1))
    return (f'<section class="plat" id="platforms"><div class="plat-in" data-glide><p class="mono plat-k">Hyper Anthologies · {e(S["plat_label"][lang])}</p>'
            f'<ul role="list">{rows}</ul></div></section>')


def featured(lang="en"):
    F = S["featured"][lang]
    arrow = lambda d: f'<svg viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="{d}" stroke="currentColor" stroke-width="1.2"/></svg>'
    return ('<section class="featured" id="platform" aria-label="The platform"><div data-glide><div class="fhead"><div class="chips">'
            + "".join(f'<a href="#f{i}" class="{"on" if i == 0 else ""}">{e(c[0])}</a>' for i, c in enumerate(F))
            + f'</div><div class="fnav"><button type="button" class="prev" aria-label="Previous">{arrow("M9 2 4 7l5 5")}</button><button type="button" class="next" aria-label="Next">{arrow("M5 2l5 5-5 5")}</button></div></div><div class="ftrack">'
            + "".join(f'<a class="card" id="f{i}" href="{c[3]}" draggable="false"><img src="/assets/featured/f{i}.jpg" alt="" width="1600" height="752" loading="{"eager" if i < 2 else "lazy"}" decoding="async" draggable="false">'
                      f'<div class="lbl"><p class="ear">{e(c[1])}</p><h3>{e(c[2])} <span aria-hidden="true">↗</span></h3></div></a>' for i, c in enumerate(F))
            + "</div></div></section>" + FEAT_JS)


def home(lang="en", path="/"):
    h = S["home"][lang]
    heroh = f"""<section class="film hero graph">
  <div class="plate" aria-hidden="true"></div>
  <video class="hv" autoplay muted loop playsinline preload="metadata" poster="/assets/home.jpg" aria-label="{e(S["video_alt"])}"><source src="/assets/home.mp4" type="video/mp4"></video>
  <div class="inner">
    <p class="mono kick">{e(STACK)}</p>
    <h1>{e(h["h1"])}</h1>
    <p class="sub">{e(h["sub"])}</p>
    <p class="mono tagline">{e(h["tagline"])}</p>
    <div class="cta center">
      <a class="btn white" href="/contact/">{e(h["b1"])}</a>
      <a class="btn line" href="/deploy/">{e(h["b2"])}</a>
    </div>
  </div>
  <a class="scroll mono" href="#platform">{e(h["scroll"])}<span>↓</span></a>
</section>"""
    c3 = "".join(f'<article><p class="mono"><span>0{i}</span> {e(k)}</p><h3>{e(t)}</h3><p>{e(p)}</p></article>' for i, (k, t, p) in enumerate(h["three"], 1))
    sov = (sec(h["sov_label"], h["sov_h"], e(h["sov_p"]), sid="sovereignty",
               extra=f'<div class="cta"><a class="btn dark" href="{h["sov_link"][0]}">{e(h["sov_link"][1])}</a></div>')
           + f'<section class="found" style="padding-top:64px"><div data-glide><p class="mono">{e(h["three_label"])}</p><div class="cards3">{c3}</div></div></section>')
    body = "\n\n".join([heroh, featured(lang), sov, plat_block(lang), cta_end(lang)]) + GLIDE_JS
    write(path, h["title"], h["desc"], body, cls="", lang=lang)


def sovereign(lang="en"):
    v = S["sov"] if lang == "en" else S["sov_" + lang]
    qa = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in v["qa"][1:])
    facts = "".join(f'<li><p class="mono">{e(d)}</p><h3>{e(t)}</h3><p>{e(p)} <a href="{e(u)}">{e(l)}</a></p></li>' for d, t, p, u, l in v["facts"])
    lay = "".join(f'<tr><td><b>{e(a)}</b></td><td>{e(b)}</td><td>{e(c)}</td></tr>' for a, b, c in v["layers"])
    head = ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in v["qa"]]})
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["qa"][0][1]),
        sec(v["l1"], v["h_answers"], e(v["qa"][0][1]), extra=f'<div class="faq">{qa}</div>' + ('<div class="cta">' + "".join(f'<a class="btn out" href="{u}">{e(t)}</a>' for u, t in v.get("more", [])) + "</div>" if v.get("more") else ""), sid="answers"),
        timeline() if (S.get("timeline") and lang == "en") else "",
        sec(v["l2"], v["h_facts"], e(v["facts_lead"]), extra=f'<ol class="steps">{facts}</ol><p class="mono" style="margin-top:18px;font-size:12px">{e(v["facts_read"])}</p>', cls="tint"),
        sec(v["l3"], v["h_layers"], e(v["layers_lead"]),
            extra=f'<div class="reg"><table><thead><tr>{"".join(f"<th>{e(x)}</th>" for x in v["layers_head"])}</tr></thead><tbody>{lay}</tbody></table></div>'),
        sec(v["l4"], v["h_models"], e(v["models_lead"]),
            extra='<div class="cta">' + "".join(f'<a class="btn out" href="/deploy/{m["slug"]}/">{e(m["name"])}</a>' for m in DEPLOY) + f'<a class="btn dark" href="/deploy/">{e(v["deploy_btn"])}</a></div>', cls="tint"),
        plat_block(lang), cta_end(lang)]) + GLIDE_JS
    if S.get("timeline") and lang == "en":
        head += timeline_ld()
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], head=head, lang=lang)


def timeline():
    """Move 65 (24 Dec 2026): a dated line of every open weight release named in site.json timeline, on the sovereign AI page. On only when site.json has timeline.
    Revert: git revert the commit."""
    t = S["timeline"]
    pts = "".join(f'<li><p class="mono">{e(p["when"])}</p><h3><a href="{e(p["url"])}">{e(p["name"])}</a></h3><p>{e(p["maker"])}. {e(p["what"])}'
                  + (f' <a href="/deploy/{p["deploy"]}/">How we deploy it</a>' if p.get("deploy") else "") + '</p></li>' for p in t["points"])
    return sec(t["label"], t["h"], e(t["lead"]), extra=f'<ol class="tl" aria-label="{e(t["aria"])}">{pts}</ol><p class="mono" style="margin-top:18px;font-size:12px">{e(t["read"])}</p>', sid="timeline")


def timeline_ld():
    t = S["timeline"]
    return ld({"@context": "https://schema.org", "@type": "ItemList", "name": t["aria"], "url": ORIGIN + S["sov"]["path"] + "#timeline",
               "itemListElement": [{"@type": "ListItem", "position": i, "name": f'{p["name"]} ({p["when"]})', "url": p["url"]} for i, p in enumerate(t["points"], 1)]})


def feed():
    """Move 64 (24 Dec 2026): /deploy/releases/feed.xml, an Atom feed with one entry per model added or refreshed. On only when site.json has feed.
    Revert: git revert the commit."""
    f = S["feed"]
    ms = sorted(DEPLOY, key=lambda m: m.get("read", DEPLOY_DAY), reverse=True)
    iso = lambda d: (d if len(d) > 10 else d + "T00:00:00Z")
    ents = "".join(f'<entry><title>{e(m["name"])}, by {e(m["maker"])}</title><link href="{ORIGIN}/deploy/{m["slug"]}/"/><id>{ORIGIN}/deploy/{m["slug"]}/</id>'
                   f'<published>{iso(m.get("added", m.get("read", DEPLOY_DAY)))}</published><updated>{iso(m.get("read", DEPLOY_DAY))}</updated>'
                   f'<summary>{e(m["what"])} Released by its maker: {e(m["released"])}. Licence: {e(m["licence"])}.</summary></entry>\n' for m in ms)
    upd = iso(ms[0].get("read", DEPLOY_DAY)) if ms else iso(DEPLOY_DAY)
    xml = (f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>{e(f["title"])}</title><subtitle>{e(f["subtitle"])}</subtitle>'
           f'<link href="{ORIGIN}/deploy/releases/feed.xml" rel="self"/><link href="{ORIGIN}/deploy/releases/"/><id>{ORIGIN}/deploy/releases/feed.xml</id>'
           f'<updated>{upd}</updated><author><name>{e(STACK)}</name></author>\n{ents}</feed>\n')
    os.makedirs(os.path.join(HERE, "deploy", "releases"), exist_ok=True)
    open(os.path.join(HERE, "deploy", "releases", "feed.xml"), "w").write(xml)


def deploy_pages():
    who, place = S["who"], S["place"]
    envs = ('<div class="faq"><h3>On premises</h3><p>In your own server room, on servers you own.</p>'
            '<h3>Air gapped</h3><p>No network path out. Updates are carried in and checked by you.</p>'
            f'<h3>In country data centre</h3><p>A hall in {e(place)}, under a contract in your own name.</p></div>')
    plinks = '<div class="cta">' + "".join(f'<a class="btn out" href="{p}">{e(n)}</a>' for _k, n, _l, p, _w in PLAT) + "</div>"
    for m in DEPLOY:
        n = m["name"]
        start = urllib.parse.quote("Deploy: " + n)
        layers = '<div class="faq">' + "".join(f'<h3>{e(nm)} and {e(n)}</h3><p>{e(PLAT_FIT[k][m["slug"]])}</p>' for k, nm, _l, _p, _w in [PLAT[1], PLAT[0], PLAT[2], PLAT[3]]) + "</div>" + plinks
        rows = [("Weeks 1 to 2", "Simulate", "We model one operation in Hyper Praxis and agree the measure with you before anything is installed."),
                ("Weeks 2 to 4", "Install", f"We load {n} on hardware you hold and prove that no call leaves your boundary."),
                ("Weeks 3 to 6", "Write the ontology", "Our engineers sit with yours and write the operation down in Hyper Ontology."),
                ("Weeks 6 to 12", "Run the agents", f"Hyper Pragma agents draft on {n}. A named {S['approver']} approves every action that matters."),
                ("Day 90", "Measure and hand over", "The operation is measured against its own baseline, and you hold everything that was built.")]
        steps = '<ol class="steps">' + "".join(f'<li><p class="mono">{e(w)}</p><h3>{e(t)}</h3><p>{e(d)}</p></li>' for w, t, d in rows) + "</ol>"
        facts = ('<div class="faq">' f'<h3>Maker and origin</h3><p>{e(m["maker"])}. Origin: {e(m["origin"])}.</p><h3>Size</h3><p>{e(m["size"])}</p><h3>Licence</h3><p>{e(m["licence"])}</p>'
                 f'<p class="mono">Read on {m.get("read", DEPLOY_DAY)}: <a href="{e(m["src"])}">{e(m["src_label"])}</a></p></div>')
        cost = ('<div class="faq">' + "".join(f'<p>{e(t)} <a href="{e(u)}">{e(l)}</a></p>' for t, u, l in m["cost"])
                + '<p>Servers are quoted by your hardware vendor against the hardware above. Our fee is quoted for each deployment, for one operation at a time.</p></div>')
        holds = ('<div class="faq">' + "".join(f"<p>{e(x)}.</p>" for x in [
            f"The weights of {n}, on your own hardware", "The ontology of the operation, as code in your own repository", "The agents, their rules and the record of every action",
            "The memory, and any weights distilled from it", "The means to inspect and correct what the model has learned"]) + "</div>"
            f'<div class="cta"><a class="btn dark" href="/contact/?start={start}">Request this deployment</a><a class="btn out" href="/deploy/">Every model we deploy</a></div>')
        write(f'/deploy/{m["slug"]}/', f'Deploy {n} {S["page_tail"]} | {STACK}',
              f'How {STACK} deploys {n} on hardware you hold in {place}: the hardware, the environments, the stack above it, the steps and the cost.',
              "\n\n".join([hero(f'Deploy · {m["tier"]} model', f"{n}, deployed inside your walls.", m["what"], img=f'/assets/featured/f{DEPLOY.index(m) % 5}.jpg'),
                           sec("The model", f"What {e(n)} is, <em>from its maker.</em>", "Every fact below is read from the maker's own page and linked.", extra=facts),
                           sec("Hardware", "What it <em>runs on.</em>", e(m["hardware"]), cls="tint"),
                           sec("Environments", "Where we <em>deploy it.</em>", f"Three environments, all of them yours. The {e(who)} chooses, and the weights never leave it.", extra=envs),
                           sec("The deployment design", f"The stack above <em>{e(n)}.</em>", f"A model alone runs nothing. This is how the four platforms of Hyper Anthologies sit on {e(n)} inside your {e(who)}.", extra=layers, cls="tint"),
                           sec("Steps and timeline", "Ninety days, <em>one operation.</em>", "We deploy as a managed engagement. Our engineers work inside your environment with yours.", extra=steps),
                           sec("Indicative cost", "What you pay for, <em>in public figures.</em>", "Open weights change the bill: you pay for hardware, power and the work, with no token meter on your own servers.", extra=cost, cls="tint"),
                           sec("Run it locally", "The same stack, <em>on one machine.</em>", e(m["local"])),
                           sec("What you hold", "On the last day, <em>it is all yours.</em>", "Nothing built from your operation belongs to a vendor.", extra=holds, cls="tint"),
                           cta_end()]) + GLIDE_JS, active="/deploy/")
    rows = "".join(f'<tr><td><b><a href="/deploy/{m["slug"]}/">{e(m["name"])}</a></b></td><td>{e(m["maker"])}</td><td>{e(m["origin"])}</td><td>{e(m["tier"])}</td><td>{e(m["hw_short"])}</td><td class="mono">{e(m["released"])}</td></tr>' for m in DEPLOY)
    table = ('<section class="wide"><div class="reg"><table><thead><tr><th>Model</th><th>Maker</th><th>Origin</th><th>Track</th><th>Runs on</th><th>Released</th></tr></thead><tbody>'
             + rows + f'</tbody></table><p class="mono">{e(S["model_rule"])} Facts read on {DEPLOY_DAY}. <a href="/deploy/releases/">The release record</a></p></div></section>')
    comp = "".join(f'<h3>{e(t)}</h3><p>{e(p)} <a href="{e(u)}">{e(l)}</a></p>' for t, p, u, l in S["compute"])
    items = ld({"@context": "https://schema.org", "@type": "ItemList", "name": f"Open weight models deployed by {STACK}",
                "itemListElement": [{"@type": "ListItem", "position": i, "name": m["name"], "url": f'{ORIGIN}/deploy/{m["slug"]}/'} for i, m in enumerate(DEPLOY, 1)]})
    write("/deploy/", S["hub_title"], S["hub_desc"],
          "\n\n".join([hero("Deploy", S["hub_h1"], S["hub_lead"], img="/assets/featured/f0.jpg"),
                       sec("Models we deploy", "Pick the model. <em>We deploy it where you are.</em>", "Each model has its own page: the hardware, the environments, the stack above it, the steps and the cost."),
                       table,
                       sec("Where it runs", S["compute_h"], e(S["compute_lead"]), extra=f'<div class="faq">{comp}</div>' + envs, cls="tint"),
                       plat_block(),
                       sec("How we work", "A managed deployment, <em>inside your environment.</em>", "Our engineers work beside yours for ninety days on one operation. At the end you hold the weights, the ontology, the agents, the memory and the means to inspect them.",
                           extra='<div class="cta"><a class="btn dark" href="/contact/?start=' + urllib.parse.quote("Deploy: help us choose a model") + '">Request a deployment</a><a class="btn out" href="/deploy/releases/">The release record</a></div>'),
                       cta_end()]) + GLIDE_JS, active="/deploy/", head=items)
    rr = "".join(f'<tr><td class="mono">{m.get("read", DEPLOY_DAY)}</td><td><b><a href="/deploy/{m["slug"]}/">{e(m["name"])}</a></b></td><td>{e(m["maker"])}</td><td class="mono">{e(m["released"])}</td><td><a href="{e(m["src"])}">{e(m["src_label"])}</a></td></tr>' for m in DEPLOY)
    write("/deploy/releases/", f"Model Release Record | {STACK}",
          f"The dated record of open weight models {STACK} deploys: when each was added, who makes it, when it was released and where its facts were read.",
          "\n\n".join([hero("Deploy · Release record", "Every model, dated.", f"When a new open weight model ships, {STACK} reads the maker's page, works out how to deploy it, and adds it here.", img="/assets/featured/f2.jpg"),
                       '<section class="wide"><div class="reg"><table><thead><tr><th>Added</th><th>Model</th><th>Maker</th><th>Maker\'s release</th><th>Source</th></tr></thead><tbody>'
                       + rr + '</tbody></table><p class="mono">A model is added once its maker has published the weights and a model card.</p></div></section>', cta_end()]) + GLIDE_JS, active="/deploy/")


def _win(title, side, rows):
    out = []
    for r in rows:
        kind, a, b = (list(r) + ["", ""])[:3]
        if kind == "h": out.append(f'<p class="w-h">{e(a)}</p>')
        elif kind == "msg": out.append(f'<p class="w-msg">{e(a)}</p>')
        elif kind == "say": out.append(f'<p class="w-say">{e(a)}</p>')
        elif kind == "ok": out.append(f'<p class="w-ok"><i></i>{e(a)}<span>{e(b)}</span></p>')
        elif kind == "card": out.append(f'<div class="w-card"><b>{e(a)}</b><span>{e(b)}</span></div>')
        elif kind == "rule": out.append(f'<p class="w-rule">{e(a)}</p>')
        elif kind == "kv": out.append(f'<p class="w-kv"><span>{e(a)}</span><b>{e(b)}</b></p>')
        elif kind == "bar": out.append(f'<div class="w-bar"><span>{e(a)}</span><u><i style="width:{int(b)}%"></i></u></div>')
        elif kind == "spark": out.append('<svg class="w-spark" viewBox="0 0 300 70" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="currentColor" stroke-width="2" points="0,40 30,38 60,41 90,37 120,39 150,36 180,38 210,30 240,22 270,16 300,12"/></svg>')
    sd = "".join(f'<li class="{"on" if i == 0 else ""}">{e(x)}</li>' for i, x in enumerate(side))
    return (f'<div class="pp-win" aria-hidden="true"><div class="w-bar-top"><i></i><i></i><i></i><span class="mono">{e(title)}</span></div>'
            f'<div class="w-body"><ul class="w-side">{sd}</ul><div class="w-main">{"".join(out)}</div></div></div>')


def _steps(items):
    return '<ol class="pp-steps">' + "".join(f'<li><b>{"ABCD"[i]}</b><p>{e(t)}</p></li>' for i, t in enumerate(items)) + "</ol>"


def platform_pages():
    P = S["pp"]
    fr = next((m for m in DEPLOY if m["tier"] == "Frontier"), DEPLOY[0]); lo = next((m for m in DEPLOY if m["tier"] == "Local"), DEPLOY[-1])
    F, L, op, objs, appr, who, place = fr["name"], lo["name"], P["op"], P["objs"], P["approver"], S["who"], S["place"]
    D = {
     "pragma": dict(short="Pragma", how_h="Agents that run the operation, and learn from every run.",
        how_l=f"Hyper Pragma puts {F} to work as agents that read your ontology, take governed actions and get better after every run.",
        win=("Pragma", ["New chat", "Chats", "Projects", "Tasks"], [("msg", f"Run the {op.lower()} check and draft what is needed."), ("say", "I will read the ontology first, then pull the open records."),
             ("ok", "search the ontology", f"{objs[0]}, {objs[1]}"), ("ok", f"read {objs[2]} records", "inside your boundary"), ("card", "Draft ready for approval", f"Routed to the {appr}"), ("kv", "Model", f"{F} · on your hardware")]),
        steps=["Before it acts, the agent reads the ontology: what each object means, and which actions it may take.", "It checks what already exists, so it never does the same work twice.",
               f"It drafts through the ontology's own actions, cites the records, and leaves the decision to the {appr}."],
        feats=[("Built on your ontology", ["An agent never guesses what a record means. It reads the ontology first: every object, every link and the actions your operation allows.", "The rules travel with the agent. Every agent carries the same rules, enforced on every run."],
                ("Ontology", ["Objects", "Rules"], [("h", f"{op} ontology")] + [("card", o, "An object every agent reads before it acts") for o in objs[:3]] + [("rule", "Never close a record. Only propose it."), ("rule", "Never act twice on one case. Check first.")])),
               ("The right model for each job", [f"{F} takes the long reasoning in the data centre. {L} runs on one machine at the site.", "Hyper Pragma routes each job to the model that fits it. Swap a model and the context, the memory and the rules stay."],
                ("Routing", ["Models", "Routes"], [("h", "Which model does what"), ("kv", "Long reasoning", F), ("kv", "At the site, no link out", L), ("kv", "Approval", appr.capitalize()), ("rule", "Swap the model. Keep the context.")])),
               ("A fleet on a schedule", ["Each agent has one job: watch, triage, gather evidence, maintain, audit.", "They run on their own schedule, inside your walls, and every agent carries the same hard rules."],
                ("Scheduled", ["Tasks", "Runs"], [("h", "Scheduled tasks"), ("kv", "intake", "every 30 minutes"), ("kv", "triage", "twice an hour"), ("kv", "evidence", "hourly"), ("kv", "maintainer", "hourly"), ("kv", "audit", "weekly")])),
               ("Better after every run", ["After each run a judge grades the work against the workflow's own instructions, with a reason.", "The workflow writes a lesson from the grade and starts its next run with its best lessons. A person can stop any lesson."],
                ("Memory", ["Runs", "Lessons"], [("h", "Self improving memory"), ("kv", "Latest run", "Strong"), ("bar", "Score", 92), ("rule", "Lesson: end every run with one line of counts."), ("rule", "Lesson: look for an existing record before creating one.")]))]),
     "ontology": dict(short="Ontology", how_h="Write the operation down once. Every model reads it.",
        how_l="Hyper Ontology is the governed context every application and agent reads from and writes to: what the operation means, and which actions are legal right now.",
        win=("Ontology", ["Objects", "Links", "Actions", "Rules"], [("h", f"{op} ontology")] + [("card", o, "Object · meaning written for people and agents") for o in objs] + [("rule", "Only the actions that are legal right now are possible.")]),
        steps=["Semantics: every object, field and link is given a meaning an agent can read.", "Kinetics: the rules you set decide which actions are possible at each moment.",
               f"Together they are the context {F} reads before it does anything inside your {who}."],
        feats=[("Semantics: what the operation means", ["A record is only useful when everyone, person or agent, reads it the same way.", "Each object carries its meaning, its source system and the page or field it came from."],
                ("Objects", ["All", "Sources"], [("h", "Objects")] + [("kv", o, "meaning, source, owner") for o in objs])),
               ("Kinetics: how the operation moves", ["An action that is not legal right now cannot be taken, by a person or by an agent.", "The rules are yours, written once and enforced everywhere."],
                ("Actions", ["Legal now", "Blocked"], [("h", "Actions"), ("ok", "Propose", "legal now"), ("ok", "Approve", f"{appr} only"), ("rule", "Close without approval: blocked by rule.")])),
               ("Ontology as Code", ["The ontology is delivered as code in a repository you own.", "Your engineers read it, change it and review it like any other code."],
                ("Repository", ["Files", "History"], [("h", "Your repository"), ("kv", "Format", "Ontology as Code"), ("kv", "Held by", f"The {who}"), ("kv", "Changed by", "Your own engineers")])),
               ("Built with your engineers", ["Aineko, our coding agent, drafts the ontology from a description of the operation.", "Your engineers sit beside ours, and they own what is built."],
                ("Aineko", ["Draft", "Review"], [("msg", f"Describe the {op.lower()} in plain words."), ("say", "Drafting objects, links and actions."), ("ok", "objects drafted", str(len(objs))), ("card", "Ready for review", "By your engineers")]))]),
     "engram": dict(short="Engram", how_h="Every decision kept. Then turned into a model you own.",
        how_l="Hyper Engram records what your people and agents decide, keeps it inside your boundary, and distills it into weights that belong to you.",
        win=("Engram", ["Decisions", "Corrections", "Lessons", "Distillation"], [("h", "Decision record"), ("card", f"{op}: draft approved", f"{appr.capitalize()} · reason recorded"), ("card", f"{op}: draft changed", "The correction is kept as a lesson"),
             ("kv", "Kept inside", P["placecap"]), ("bar", "Decisions toward distillation", 64), ("kv", "Teacher", F), ("kv", "Distilled into", L)]),
        steps=["Every draft, approval, change and rejection is kept, with who decided and why.", "The record never leaves your boundary, and no training data is exported.",
               "When there are enough decisions, they are distilled into a model that carries your own expertise."],
        feats=[("Every decision, on the record", ["Agents draft and people decide. Both sides of that exchange are kept.", f"A correction by the {appr} is worth more than a thousand documents, so it is never lost."],
                ("Decisions", ["All", "Changed"], [("h", "This week"), ("card", "Approved as drafted", "Kept with the approver's name"), ("card", "Changed before approval", "Kept with the reason"), ("card", "Rejected", "Kept, and never drafted that way again")])),
               ("Inside your boundary", ["Memory builds up in your own environment, on storage you hold.", f"Nothing learned from your operation leaves {place}."],
                ("Boundary", ["Store", "Access"], [("h", "Where the memory lives"), ("kv", "Memory store", "Your own servers"), ("kv", "Country", P["placecap"]), ("kv", "Exported training data", "None"), ("kv", "Held by", f"The {who}")])),
               ("From a frontier model to one you own", [f"{F} does the work first, and every correction is kept.", f"That judgment is distilled into a small model such as {L}, which runs on one machine."],
                ("Distillation", ["Teacher", "Student"], [("h", "Distillation"), ("kv", "Teacher", F), ("bar", "Decision density", 64), ("kv", "Student", L), ("rule", "The student belongs to you.")])),
               ("Yours outright", ["The decision archive and the distilled model are yours.", "They stay when a contract ends, and they move with you to the next model."],
                ("Holdings", ["Assets"], [("h", "What you hold"), ("ok", "The decision archive", ""), ("ok", "The lessons", ""), ("ok", "The distilled weights", ""), ("ok", "The right to inspect them", "")]))]),
     "noesis": dict(short="Noesis", how_h="Open the model. See what it judges with.",
        how_l="Hyper Noesis opens the weights you hold, surfaces the concepts the model uses, and watches them for drift.",
        win=("Noesis", ["Models", "Concepts", "Drift", "Corrections"], [("h", "Concepts in use"), ("bar", f"{objs[0]} overdue", 82), ("bar", f"{objs[3]} missing", 67), ("bar", "approval outstanding", 41),
             ("kv", "Model", f"{L} · weights you hold"), ("card", "Drift watch", "No concept moved this week")]),
        steps=["It opens a model you hold: the one Hyper Engram distilled, or an open weight model you run.", "It surfaces the concepts the model uses when it judges a case.",
               "It watches those concepts over time and tells you when one drifts."],
        feats=[("Only possible on weights you hold", ["A model behind someone else's service cannot be opened.", f"{L} ships with open weights, so the model can be read as well as run."],
                ("Models", ["Held", "Inspect"], [("h", "Models you can open"), ("kv", L, "Open weights, held by you"), ("kv", F, "Open weights, held by you"), ("kv", "Your distilled model", "Yours outright"), ("rule", "A model you hold is a model you can study.")])),
               ("Concepts, in plain words", ["Each concept is named in the words of your own operation.", "Your engineers see which concepts fired on a case, and how strongly."],
                ("Concepts", ["Case", "All"], [("h", "On this case"), ("bar", f"{objs[0]} overdue", 82), ("bar", f"{objs[1]} worn", 58), ("bar", f"{objs[3]} missing", 67), ("bar", "approval outstanding", 41)])),
               ("Drift, caught early", ["A concept that shifts is a model that is changing its mind.", "Hyper Noesis flags the shift before it reaches a decision."],
                ("Drift", ["Watch", "Alerts"], [("h", f"{objs[0]} overdue · twelve weeks"), ("spark", "", ""), ("kv", "Status", "Rising, flagged"), ("kv", "Sent to", appr.capitalize())])),
               ("Correct it and carry it forward", ["What you find goes back to Hyper Engram as a correction.", "The next distilled model carries the fix."],
                ("Corrections", ["Open", "Closed"], [("h", "Corrections"), ("ok", "Concept reviewed", ""), ("ok", "Correction recorded in Hyper Engram", ""), ("ok", "Carried into the next model", "")]))]),
    }
    for key, name, layer, path, what in PLAT:
        d = D[key]; a, b = P["st"][key]; start = urllib.parse.quote(name + ": ")
        idx = "".join(f'<li><a href="#{h}">{e(t)}</a></li>' for h, t in [("how", "How it works"), ("models", "The model stack"), ("f1", d["feats"][0][0]), ("mission", "The mission")])
        heroh = (f'<section class="pp-hero"><div class="pp-stage">{_win(*d["win"])}</div><div class="pp-foot"><div><p class="mono">{e(STACK)} · Hyper Anthologies · {e(layer)}</p>'
                 f'<h1 class="pp-wm"><span>Hyper</span> {e(d["short"])}.</h1><p class="pp-d">{e(S["plat"]["en"][key])}.</p></div><ul class="pp-idx mono">{idx}<li><a href="/contact/?start={start}">Request a deployment →</a></li></ul></div></section>')
        state = (f'<section class="pp-state"><div class="pp-top mono"><span>Hyper <i>{{</i> {e(d["short"])} <i>}}</i></span><a href="/contact/?start={start}">Request a deployment</a></div>'
                 f'<h2 data-glide><span>{e(a)}</span> <span class="m">{e(b)}</span></h2><p class="mono pp-sf">{e(what)}</p></section>')
        howh = (f'<section class="pp-blk" id="how"><div class="pp-in" data-glide><p class="pp-eye">How it works</p><div class="pp-two"><h2>{e(d["how_h"])}</h2><p class="pp-lede">{e(d["how_l"])}</p></div>'
                f'<div class="pp-demo">{_win(*d["win"])}{_steps(d["steps"])}</div><p class="mono pp-cap">Illustrative screen. Operation shown: {e(op.lower())}.</p></div></section>')
        rows = "".join(f'<li><div><p class="mono">{e(m["tier"])} model</p><h3><a href="/deploy/{m["slug"]}/">{e(m["name"])}</a></h3><p class="pp-hw">{e(m["hw_short"])}</p></div><p>{e(PLAT_FIT[key][m["slug"]])}</p></li>' for m in DEPLOY)
        models = (f'<section class="pp-blk pp-models" id="models"><div class="pp-in" data-glide><p class="pp-eye">The model stack</p><div class="pp-two"><h2>How {e(S["models_phrase"])} fit {e(name)}.</h2>'
                  f'<p class="pp-lede">Each model we deploy is served differently, because each one is different. This is the deployment design for the models on {e(STACK)} today.</p></div><ul class="pp-mrows">{rows}</ul>'
                  '<p class="mono pp-cap"><a href="/deploy/">Every model we deploy</a></p></div></section>')
        feats = "".join(f'<section class="pp-blk pp-f{" alt" if i % 2 == 0 else ""}" id="f{i}"><div class="pp-in" data-glide><div class="pp-fgrid"><div><p class="mono pp-num">/0.{i}</p><h3>{e(t)}</h3>{_steps(st)}</div>{_win(*w)}</div></div></section>'
                        for i, (t, st, w) in enumerate(d["feats"], 1))
        mission = (f'<section class="pp-mission" id="mission"><div class="pp-in" data-glide><p class="mono">The mission</p><h2>{e(S["home"]["en"]["h1"])}</h2>'
                   f'<p>{e(name)} is one of the four platforms {e(STACK)} deploys toward it, on hardware the {e(who)} holds in {e(place)}.</p>'
                   f'<div class="cta"><a class="btn white" href="/contact/?start={start}">Request a deployment</a><a class="btn line" href="{S["sov"]["path"]}">{e(S["sov"]["nav"])}</a></div></div></section>')
        write(path, f"{PTITLE[key]} | {STACK}", S["plat"]["en"][key] + f". {name}: {layer.lower()} of Hyper Anthologies.",
              "\n\n".join([heroh, state, howh, models, feats, mission, plat_block(), cta_end()]) + GLIDE_JS, active=path, cls="sub pp")


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def inline(t):
    t = e(t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)


def md(text):
    """Headings, quoted lines, lists and paragraphs of one or two lines."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.rstrip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        if lines[0].startswith("## "):
            out.append(f"<h2>{inline(lines[0][3:])}</h2>")
        elif all(l.startswith("> ") for l in lines):
            out.append("<blockquote><p>" + "<br>".join(inline(l[2:]) for l in lines) + "</p></blockquote>")
        elif all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        else:
            out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


def posts():
    """Posts are data: src/posts/<slug>.md, front matter of key: value lines, then a Markdown body. Newest first."""
    d = os.path.join(HERE, "src", "posts")
    out = []
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not name.endswith(".md"):
            continue
        _, fm, body = open(os.path.join(d, name)).read().split("---\n", 2)
        meta = dict(l.split(": ", 1) for l in fm.strip().splitlines() if ": " in l)
        meta["slug"], meta["body"] = name[:-3], body.strip()
        out.append(meta)
    return sorted(out, key=lambda m: m["date"], reverse=True)


def post_cards(items):
    return '<section class="wide"><div class="posts">' + "".join(
        f'<a href="/blog/{m["slug"]}/"><img src="{e(m["cover_photo"])}" alt="{e(m["cover_alt"])}" loading="lazy" width="1600" height="900">'
        f'<span class="mono">{e(nice_date(m["date"]))} · {e(m["institution"])}</span><h3>{e(m["title"])}</h3>'
        f'<p>{e(m["description"])}</p><i>→</i></a>' for m in items) + "</div></section>"


def blog():
    """Move of 18 Dec 2026: the blog every Stack carries. One public problem in the country per post, the design that solves it, the sovereign AI page."""
    ps = posts()
    if not ps:
        return ps
    sp = S["sov"]["path"]
    for m in ps:
        url = f'{ORIGIN}/blog/{m["slug"]}/'
        art = {"@context": "https://schema.org", "@type": "Article", "headline": m["title"], "description": m["description"],
               "datePublished": m["date"], "dateModified": m["date"], "image": [ORIGIN + m["cover_photo"]], "mainEntityOfPage": url,
               "author": {"@type": "Person", "name": "Muhammad Umar"},
               "publisher": {"@type": "Organization", "name": STACK, "url": ORIGIN, "logo": {"@type": "ImageObject", "url": ORIGIN + "/brand/logo.png"}}}
        links = f'<a class="btn dark" href="{e(m["architecture_url"])}">{e(m.get("architecture_label", "Read the reference design"))}</a><a class="btn out" href="{sp}">{e(S["sov"]["nav"])}</a>'
        if m.get("deploy_url"):
            links += f'<a class="btn out" href="{e(m["deploy_url"])}">{e(m.get("deploy_label", "Deploy the model"))}</a>'
        body = "\n\n".join([
            hero(f'Blog · {m["institution"]}', m["title"], m["subtitle"]),
            f"""<section class="post">
  <article class="post-in">
    <figure class="cover"><img src="{e(m["cover_photo"])}" alt="{e(m["cover_alt"])}" width="1600" height="900">
      <figcaption class="mono">{e(m["cover_credit"])}</figcaption></figure>
    <p class="mono by">{e(nice_date(m["date"]))} · Muhammad Umar · Cofounder, {e(STACK)}</p>
{md(m["body"])}
    <div class="cta">{links}</div>
  </article>
</section>""", cta_end()]) + GLIDE_JS
        write(f'/blog/{m["slug"]}/', f'{m.get("seo_title") or m["title"]} | {STACK}', m["description"], body, active="/blog/", head=ld(art))
    write("/blog/", S["blog"]["title"], S["blog"]["desc"],
          "\n\n".join([hero("Blog", S["blog"]["h1"], S["blog"]["lead"], img="/assets/featured/f3.jpg"), post_cards(ps), cta_end()]) + GLIDE_JS, active="/blog/")
    return ps


def definition(lang="en"):
    """Move 34 (18 Dec 2026): a citable, versioned definition of the country's sovereign AI, four tests, DefinedTerm data; one page per language."""
    v = S["definition"] if lang == "en" else S["definition_" + lang]
    url = ORIGIN + v["path"]
    tests = "".join(f"<h3>{i}. {e(t)}</h3><p>{e(d)}</p>" for i, (t, d) in enumerate(v["tests"], 1))
    plain = f'Muhammad Umar. {v["cite_title"]}, version {v["version"]}. {STACK}, {v["date_text"]}. {url}'
    bib = ("@misc{" + DOMAIN.split(".")[0] + "_definition_" + v["version"].replace(".", "_") + ",\n  author = {Umar, Muhammad},\n  title = {" + v["cite_title"] + ", version " + v["version"]
           + "},\n  publisher = {" + STACK + "},\n  year = {2026},\n  month = dec,\n  url = {" + url + "}\n}")
    cite = f'<div class="faq"><h3>{e(v["l_plain"])}</h3><p class="mono">{e(plain)}</p><h3>BibTeX</h3><pre class="mono">{e(bib)}</pre></div>'
    log = (f'<section class="wide"><div class="reg"><table><thead><tr>{"".join(f"<th>{e(x)}</th>" for x in v["log_head"])}</tr></thead><tbody>'
           f'<tr><td class="mono">{e(v["version"])}</td><td class="mono">{e(v["date_text"])}</td><td>{e(v["log_first"])}</td></tr></tbody></table></div></section>')
    head = ld({"@context": "https://schema.org", "@type": "DefinedTerm", "name": v["term"], "description": v["text"], "url": url, "inLanguage": lang,
               "termCode": v["code"], "version": v["version"], "dateModified": v["date"],
               "inDefinedTermSet": {"@type": "DefinedTermSet", "name": f"{STACK} definitions", "url": ORIGIN + S["sov"]["path"]},
               "author": {"@type": "Person", "name": "Muhammad Umar"}, "publisher": {"@type": "Organization", "name": STACK, "url": ORIGIN}})
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["text"]),
        sec(v["l1"], v["h_tests"], e(v["tests_lead"]), extra=f'<div class="faq">{tests}</div>'),
        sec(v["l2"], v["h_cite"], e(v["cite_lead"]), extra=cite, cls="tint"),
        log,
        sec(v["l3"], v["h_next"], e(v["next_lead"]),
            extra='<div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div>"),
        cta_end(lang)]) + GLIDE_JS
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], head=head, lang=lang)


def glossary(lang="en"):
    """Move 39 (20 Dec 2026): twelve terms of the country's sovereign AI, one sentence each, DefinedTermSet data; one page per language."""
    v = S["glossary"] if lang == "en" else S["glossary_" + lang]
    url = ORIGIN + v["path"]
    slug = lambda t: re.sub(r"[^a-z0-9]+", "-", __import__("unicodedata").normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip("-")
    items = "".join(f'<h3 id="{slug(t)}">{e(t)}</h3><p>{e(dfn)}</p>' for t, dfn in v["terms"])
    head = ld({"@context": "https://schema.org", "@type": "DefinedTermSet", "name": v["set_name"], "url": url, "inLanguage": lang, "dateModified": v["date"],
               "author": {"@type": "Person", "name": "Muhammad Umar"}, "publisher": {"@type": "Organization", "name": STACK, "url": ORIGIN},
               "hasDefinedTerm": [{"@type": "DefinedTerm", "name": t, "description": dfn, "url": url + "#" + slug(t)} for t, dfn in v["terms"]]})
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["lead"]),
        sec(v["l2"], v["h2"], e(v["lead"]), extra=f'<div class="faq">{items}</div>' + '<div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div>"),
        cta_end(lang)]) + GLIDE_JS
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], head=head, lang=lang)


def register():
    """Move 40 (20 Dec 2026): a dated register of open weight models made in the country, one row each, Dataset JSON-LD, each row linked to its /deploy/ page."""
    v = S["register"]
    url = ORIGIN + v["path"]
    ms = [m for m in S["models"] if m.get("origin") == v["origin"]]
    H = [e(h) for h in v["head"]]
    rows = "".join(f'<tr><td data-label="{H[0]}"><a href="/deploy/{m["slug"]}/"><b>{e(m["name"])}</b></a></td><td data-label="{H[1]}">{e(m["maker"])}</td><td data-label="{H[2]}">{e(m["size"])}</td><td data-label="{H[3]}">{e(m["licence"])}</td>'
                   f'<td class="mono" data-label="{H[4]}">{e(m["released"])}</td><td data-label="{H[5]}"><a href="{e(m["src"])}">{e(m.get("src_label", "The maker"))}</a></td></tr>' for m in ms)
    table = (f'<section class="wide"><div class="reg stack"><table><thead><tr>{"".join(f"<th>{e(h)}</th>" for h in v["head"])}</tr></thead><tbody>{rows}</tbody></table>'
             f'<p class="mono">{e(v["note"])}</p></div></section>')
    head = ld({"@context": "https://schema.org", "@type": "Dataset", "name": v["title"].split(" | ")[0], "description": v["desc"], "url": url, "dateModified": v["date"],
               "license": "https://creativecommons.org/licenses/by/4.0/", "creator": {"@type": "Person", "name": "Muhammad Umar"},
               "publisher": {"@type": "Organization", "name": STACK, "url": ORIGIN}, "isBasedOn": sorted({m["src"] for m in ms}),
               "variableMeasured": v["head"][1:5]})
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["lead"]),
        sec(v["l2"], v["h2"], e(v["note"])),
        table,
        '<section class="wide"><div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div></section>",
        cta_end()]) + GLIDE_JS
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], head=head)


def clauses():
    """Move 35 (18 Dec 2026): AI clauses an officer pastes into a tender, Copy all, a plain text file and a prefilled request."""
    c = S["clauses"]
    txt = c["txt_title"] + "\nSource: " + ORIGIN + c["path"] + "\n\n" + "\n\n".join(
        f"{i}. {t}\nClause: {cl}\nThe bidder answers: {a}" for i, (t, cl, a) in enumerate(c["items"], 1)) + "\n"
    fname = c["path"].strip("/").split("/")[-1] + ".txt"
    open(os.path.join(HERE, fname), "w").write(txt)
    items = '<ol class="steps">' + "".join(
        f'<li><p class="mono">Clause {i}</p><h3>{e(t)}</h3><p>{e(cl)}</p><p class="mono">The bidder answers: {e(a)}</p></li>' for i, (t, cl, a) in enumerate(c["items"], 1)) + "</ol>"
    start = urllib.parse.quote(c["start"])
    tools = (f'<div class="cta"><button class="btn dark" id="tc-copy" type="button">Copy all clauses</button><a class="btn out" href="/{fname}" download>Download as plain text</a>'
             f'<a class="btn out" href="/contact/?start={start}">Request a deployment before the tender</a></div><p class="mono" id="tc-msg" aria-live="polite"></p>')
    js = ("<script>(function(){var T=" + json.dumps(txt) + ";var b=document.getElementById('tc-copy'),m=document.getElementById('tc-msg');"
          "b.addEventListener('click',function(){var ok=function(){m.textContent='All clauses copied. Paste them into your tender.';try{if(window.gtag)gtag('event','clauses_copied',{})}catch(x){}};"
          "if(navigator.clipboard){navigator.clipboard.writeText(T).then(ok,function(){m.textContent='Copy blocked by the browser. Use the plain text download.'})}else{m.textContent='Use the plain text download.'}})})();</script>")
    body = "\n\n".join([
        hero(c["kicker"], c["h1"], c["lead"]),
        sec("The clauses", c["h_items"], e(c["items_lead"]), extra=items + tools + js),
        sec("Before the tender", c["h_next"], e(c["next_lead"]),
            extra='<div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(c["next"])) + "</div>", cls="tint"),
        cta_end()]) + GLIDE_JS
    write(c["path"], c["title"], c["desc"], body, active=S["sov"]["path"])


def model_data(lang="en"):
    """Move 59 (23 Dec 2026): the models on /deploy/ as a machine readable register at /data/<file>, and a dated table on the chooser page.
    On only when site.json has "data". Revert: git revert the commit that adds this."""
    v = S.get("data")
    if not v:
        return ""
    if lang == "en":
        rows = [{"name": m["name"], "maker": m["maker"], "origin": m["origin"], "released": m["released"], "size": m["size"], "licence": m["licence"],
                 "maker_page": m["src"], "facts_read": m.get("read", DEPLOY_DAY), "deploy_page": f'{ORIGIN}/deploy/{m["slug"]}/'} for m in DEPLOY]
        os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
        json.dump({"name": v["name"], "url": f'{ORIGIN}/data/{v["file"]}', "as_of": v["as_of"], "publisher": STACK, "license": "CC BY 4.0",
                   "source": "each row is read from the maker's own page, linked in maker_page, on the date in facts_read", "models": rows},
                  open(os.path.join(HERE, "data", v["file"]), "w"), indent=1, ensure_ascii=False)
    H = [e(h) for h in v["head"][lang]]
    trs = "".join(f'<tr><td data-label="{H[0]}"><a href="/deploy/{m["slug"]}/"><b>{e(m["name"])}</b></a></td><td data-label="{H[1]}">{e(m["licence"].split(". ")[0].rstrip("."))}</td>'
                  f'<td class="mono" data-label="{H[2]}">{e(m["released"])}</td><td data-label="{H[3]}"><a href="{e(m["src"])}">{e(m.get("src_label", "The maker"))}</a></td></tr>' for m in DEPLOY)
    return (f'<section class="wide" id="register"><div class="reg stack"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in H)}</tr></thead><tbody>{trs}</tbody></table>'
            f'<p class="mono">{e(v["note"][lang])} <a href="/data/{v["file"]}">JSON</a></p></div></section>')


def chooser(lang="en"):
    """Move 44 (21 Dec 2026): a guided choice in the browser; four questions point to one model on /deploy/, with the reason from that model's own facts; one page per language."""
    v = S["chooser"] if lang == "en" else S["chooser_" + lang]
    names = {m["slug"]: m["name"] for m in DEPLOY}
    qs = "".join(f'<li><p class="mono">{i:02d}</p><h3>{e(l)}</h3><p class="rd-a" role="radiogroup" aria-label="{e(l)}">'
                 + "".join(f'<label><input type="radio" name="ch-{k}" value="{e(val)}"{" checked" if j == 0 else ""}> {e(t)}</label>' for j, (val, t) in enumerate(opts)) + '</p></li>'
                 for i, (k, l, opts) in enumerate(v["qs"], 1))
    rules = [{"w": w, "s": sl, "n": names.get(sl, sl), "why": why} for w, sl, why in v["rules"] if sl in names]
    box = (f'<ol class="steps">{qs}</ol><div id="ch-out" class="faq" aria-live="polite"></div>'
           f'<div class="cta"><a class="btn dark" id="ch-req" href="/contact/">{e(v["req"])}</a><a class="btn out" id="ch-open" href="/deploy/">{e(v["open"])}</a></div>'
           f'<noscript><p>{e(v["noscript"])}</p></noscript>')
    js = ("<script>(function(){var R=" + json.dumps(rules, ensure_ascii=False) + ",K=" + json.dumps([k for k, l, o in v["qs"]]) + ",OK=" + json.dumps(v["out_k"], ensure_ascii=False) + ",ST=" + json.dumps(v["start"]) + ";"
          "function g(i){return document.getElementById(i)}function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML}"
          "function show(){var a={};K.forEach(function(k){var x=document.querySelector('input[name=ch-'+k+']:checked');a[k]=x?x.value:''});"
          "var r=R.filter(function(r){return Object.keys(r.w).every(function(k){return a[k]===r.w[k]})})[0]||R[R.length-1];"
          "g('ch-out').innerHTML='<p class=\"mono\">'+esc(OK)+'</p><h3>'+esc(r.n)+'</h3><p>'+esc(r.why)+'</p>';"
          "g('ch-open').href='/deploy/'+r.s+'/';g('ch-req').href='/contact/?start='+encodeURIComponent(ST+r.n);g('ch-req').dataset.m=r.s}"
          "document.querySelectorAll('.rd-a input').forEach(function(x){x.addEventListener('change',show)});"
          "g('ch-req').addEventListener('click',function(){try{if(window.gtag)gtag('event','deploy_request',{model:this.dataset.m,from:'chooser'})}catch(x){}});show()})();</script>")
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["lead"]),
        sec(v["l2"], v["h2"], e(v["q_lead"]), extra=box + js),
        model_data(lang),
        '<section class="wide"><div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div></section>",
        cta_end(lang)]) + GLIDE_JS
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], lang=lang)


def arabic():
    """Move 45 (21 Dec 2026): which open weight models made in the country serve Arabic, one row each with what the maker's page says, read that run; makers named as makers only."""
    v = S["arabic"]
    H = [e(h) for h in v["head"]]
    rows = "".join(f'<tr><td data-label="{H[0]}">' + (f'<a href="{e(r["link"])}"><b>{e(r["name"])}</b></a>' if r.get("link") else f'<b>{e(r["name"])}</b>') + f'</td><td data-label="{H[1]}">{e(r["maker"])}</td>'
                   f'<td data-label="{H[2]}">{e(r["arabic"])}</td><td data-label="{H[3]}">{e(r["sizes"])}</td><td class="mono" data-label="{H[4]}">{e(r["date"])}</td><td data-label="{H[5]}"><a href="{e(r["src"])}">{e(r["src_label"])}</a></td></tr>' for r in v["rows"])
    table = (f'<section class="wide"><div class="reg stack"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in H)}</tr></thead><tbody>{rows}</tbody></table>'
             f'<p class="mono">{e(v["note"])}</p></div></section>')
    head = ld({"@context": "https://schema.org", "@type": "Dataset", "name": v["title"].split(" | ")[0], "description": v["desc"], "url": ORIGIN + v["path"], "dateModified": v["date"],
               "creator": {"@type": "Person", "name": "Muhammad Umar"}, "publisher": {"@type": "Organization", "name": STACK, "url": ORIGIN},
               "isBasedOn": sorted({r["src"] for r in v["rows"]}), "variableMeasured": v["head"][1:5]})
    body = "\n\n".join([
        hero(v["kicker"], v["h1"], v["lead"]),
        sec(v["l2"], v["h2"], e(v["l2_lead"])),
        table,
        sec(v["l3"], v["h3"], e(v["l3_lead"]), cls="tint"),
        '<section class="wide"><div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div></section>",
        cta_end()]) + GLIDE_JS
    write(v["path"], v["title"], v["desc"], body, active=S["sov"]["path"], head=head)


def about():
    qa = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in S["faq"])
    head = ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in S["faq"]]}) + ld(dict({"@context": "https://schema.org"}, **ORG))
    write("/about/", f"About {STACK} | {S['about_tail']}", S["about_desc"],
          "\n\n".join([hero("About", S["home"]["en"]["h1"], S["faq"][0][1]),
                       sec("In brief", f"{e(STACK)}, <em>in plain answers.</em>", e(S["faq"][0][1]), extra=f'<div class="faq">{qa}</div><p class="mono foot-note">{e(STACK)} is a fully owned subsidiary of CodeNinja.</p>'),
                       plat_block(), cta_end()]) + GLIDE_JS, active="/about/", head=head)


def contact():
    form = """<form class="trial" id="trial-form" novalidate>
<label>Name<input name="fullname" required autocomplete="name"></label>
<label>Work email<input name="email" type="email" required autocomplete="email"></label>
<label>Organization<input name="org" required autocomplete="organization"></label>
<label>Your role<input name="role" autocomplete="organization-title"></label>
<label class="full">Which operation would you like to start with?<textarea name="message" required rows="5"></textarea></label>
<input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<p class="status" role="status" aria-live="polite"></p>
<button class="btn dark" type="submit" data-label="Send request">Send request</button>
<p class="note">A person reads every request and replies by email. We use this form only to reply to you.</p>
</form>
<script>
(function(){var f=document.getElementById('trial-form');if(!f)return;var t0=Date.now(),s=f.querySelector('.status'),b=f.querySelector('button');
try{var st=new URLSearchParams(location.search).get('start');if(st&&!f.message.value)f.message.value='I would like to start with: '+st.slice(0,200)}catch(x){}
var from='';try{var r=document.referrer?new URL(document.referrer):null;if(r&&r.hostname.indexOf('__DOMAIN__')>-1)from=r.pathname}catch(x){}
f.addEventListener('submit',function(e){e.preventDefault();
var d={name:f.fullname.value,email:f.email.value,company:f.org.value,role:f.role.value,message:'[__STACK__] '+f.message.value+(from?' (from page '+from+')':''),website:f.website.value,elapsed:Date.now()-t0,page:location.origin+location.pathname+(from?' from '+from:'')};
b.disabled=true;b.textContent='Sending';s.textContent='';
fetch('__API__',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(d)}).then(function(r){return r.json()}).then(function(j){
if(j.ok){try{if(window.gtag)gtag('event','generate_lead',{form_id:'trial-form',page_path:from||location.pathname})}catch(x){}
var w=document.createElement('div');w.className='sent';var h=document.createElement('h3');h.textContent='Thank you. Your request is with the __STACK__ team.';var p=document.createElement('p');p.textContent='We will reply by email to '+d.email+'.';w.appendChild(h);w.appendChild(p);f.replaceWith(w);return}
s.textContent=j.error||'Something went wrong. Please try again.';b.disabled=false;b.textContent=b.dataset.label})
.catch(function(){s.textContent='We could not send your request. Please try again in a moment.';b.disabled=false;b.textContent=b.dataset.label})});})();
</script>""".replace("__DOMAIN__", DOMAIN).replace("__STACK__", STACK).replace("__API__", CONTACT_API)
    write("/contact/", f"Request a Deployment | Talk to {STACK}", f"Ask {STACK} for a deployment: one operation, one team, ninety days, on open weight models and hardware you hold in {S['place']}.",
          "\n\n".join([hero("Talk to us", "Bring one operation and one team.", f"Tell us which operation you would start with. A person at {STACK} reads every request."),
                       sec("Request a deployment", "One operation. <em>Ninety days.</em>", "We reply by email and arrange a first session with your team.", extra=form)]), active="/contact/")


class _Text(__import__("html.parser").parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.on, self.skip = [], False, 0

    def handle_starttag(self, tag, attrs):
        if tag == "main": self.on = True
        if tag in ("script", "style", "svg", "button", "form"): self.skip += 1
        if self.on and not self.skip:
            if tag in ("h1", "h2", "h3"): self.out.append("\n\n" + "#" * int(tag[1]) + " ")
            elif tag in ("p", "li", "tr"): self.out.append("\n\n" + ("- " if tag == "li" else ""))
            elif tag in ("td", "th", "span", "a", "b"): self.out.append(" ")

    def handle_endtag(self, tag):
        if tag == "main": self.on = False
        if tag in ("script", "style", "svg", "button", "form"): self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if self.on and not self.skip and data.strip(): self.out.append(data.strip() + " ")


def page_text(path):
    t = _Text(); t.feed(re.sub(r'<div class="pp-win".*?</div></div></div>', "", open(os.path.join(HERE, path.strip("/"), "index.html")).read(), flags=re.S))
    return re.sub(r"\n\s*\n\s*", "\n\n", re.sub(r"[ \t]+", " ", "".join(t.out))).strip()


def outputs():
    today = datetime.date.today().isoformat()
    r = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=HERE, capture_output=True, text=True).stdout.strip() or today
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    mod = today if dirty else r
    with open(os.path.join(HERE, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{ORIGIN}{p}</loc><lastmod>{mod}</lastmod></url>\n" for p in PAGES) + "</urlset>\n")
    open(os.path.join(HERE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n")
    open(os.path.join(HERE, S["indexnow"] + ".txt"), "w").write(S["indexnow"])
    open(os.path.join(HERE, "CNAME"), "w").write(DOMAIN + "\n")
    open(os.path.join(HERE, ".nojekyll"), "w").write("")
    for name, text in VERIFY.items():
        open(os.path.join(HERE, name), "w").write(text)
    lines = [f"# {STACK}", "", "> " + S["faq"][0][1], ""]
    for q, a in S["faq"]:
        lines += [f"## {q}", "", a, ""]
    lines += ["## Pages", ""]
    full = list(lines[:4])
    for p in PAGES:
        title, desc, _lang = TITLES[p]
        body = page_text(p)
        lines.append(f"- [{title.split(' | ')[0]}]({ORIGIN}{p}index.md): {desc}")
        open(os.path.join(HERE, p.strip("/"), "index.md"), "w").write(f"Canonical: {ORIGIN}{p}\n\n{body}\n")
        full += ["", "---", "", f"Source: {ORIGIN}{p}", "", body]
    if S.get("data"):
        lines += ["", "## Data", "", f'- [{S["data"]["name"]} (JSON)]({ORIGIN}/data/{S["data"]["file"]}): {S["data"]["llms"]}']
    if S.get("feed"):
        lines += ["", "## Feed", "", f'- [{S["feed"]["title"]} (Atom)]({ORIGIN}/deploy/releases/feed.xml): {S["feed"]["subtitle"]}']
    lines += ["", "## Contact", "", f"- [Talk to us]({ORIGIN}/contact/)", ""]
    open(os.path.join(HERE, "llms.txt"), "w").write("\n".join(lines))
    open(os.path.join(HERE, "llms-full.txt"), "w").write("\n".join(full) + "\n")
    print(f"{STACK}: {len(PAGES)} pages, sitemap, llms")


def sector(key):
    """Moves 49 and 50 (22 Dec 2026): one sector page from site.json sectors[key]: the current state with dated sources, the tests or layers applied to the sector, the models that fit (from the Deploy pages), an optional record built in the browser, and what the operator holds."""
    v = S["sectors"][key]
    lang = v.get("lang", "en")
    H = [e(h) for h in v["rows_head"]]
    rows = "".join("<tr>" + "".join(f'<td data-label="{H[i]}">' + (f"<b>{e(c)}</b>" if i == 0 else e(c)) + "</td>" for i, c in enumerate(r)) + "</tr>" for r in v["rows"])
    table = f'<div class="reg stack"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in H)}</tr></thead><tbody>{rows}</tbody></table><p class="mono">{e(v["rows_note"])}</p></div>'
    mods = {m["slug"]: m for m in DEPLOY}
    ml = "".join(f'<li><p class="mono">{e(mods[sl]["maker"])}</p><h3><a href="/deploy/{sl}/">{e(mods[sl]["name"])}</a></h3><p>{e(line)}</p></li>' for sl, line in v["models"] if sl in mods)
    parts = [hero(v["kicker"], v["h1"], v["lead"]),
             sec(v["l1"], v["h_state"], v["state"]),
             sec(v["l2"], v["h_rows"], e(v["rows_lead"]), extra=table, cls="tint"),
             sec(v["l3"], v["h_models"], e(v["models_lead"]), extra=f'<ol class="steps">{ml}</ol>')]
    r = v.get("record")
    if r:
        flds = ""
        for f in r["fields"]:
            if f.get("options"):
                inp = f'<select id="rc-{f["id"]}">' + "".join(f"<option>{e(o)}</option>" for o in f["options"]) + "</select>"
            else:
                inp = f'<input id="rc-{f["id"]}" type="text" maxlength="40" placeholder="{e(f.get("placeholder", ""))}">'
            flds += f'<p><label for="rc-{f["id"]}"><b>{e(f["label"])}</b></label><br>{inp}</p>'
        ids = json.dumps([f["id"] for f in r["fields"]]); labs = json.dumps([f["label"] for f in r["fields"]])
        box = (f'<div class="builder">{flds}<div id="rc-out" class="rc-paper" aria-live="polite"></div>'
               f'<div class="cta"><button class="btn dark" id="rc-print" type="button">{e(r["btn_print"])}</button><a class="btn out" id="rc-req" href="/contact/">{e(r["btn_req"])}</a></div></div>'
               f'<noscript><p>{e(r["noscript"])}</p></noscript>')
        js = ("<script>(function(){var I=" + ids + ",L=" + labs + ",T=" + json.dumps(r["paper_title"]) + ",N=" + json.dumps(r["note"]) + ",P=" + json.dumps(r["prefix"]) + ",U=" + json.dumps(DOMAIN + v["path"]) + ",X=" + json.dumps(r["empty"]) + ";"
              "function g(i){return document.getElementById('rc-'+i)}function esc(s){var x=document.createElement('div');x.textContent=s;return x.innerHTML}"
              "function show(){var h='<p class=\"mono\">'+esc(T)+'</p><ul>';I.forEach(function(i,k){h+='<li><b>'+esc(L[k])+':</b> '+esc(g(i).value||X)+'</li>'});"
              "h+='</ul><p>'+esc(N)+'</p><p class=\"mono\">'+esc(U)+'</p>';g('out').innerHTML=h;g('req').href='/contact/?start='+encodeURIComponent(P+g(I[0]).value)}"
              "I.forEach(function(i){g(i).addEventListener('input',show);g(i).addEventListener('change',show)});"
              "g('print').addEventListener('click',function(){try{if(window.gtag)gtag('event','record_printed')}catch(x){}window.print()});"
              "g('req').addEventListener('click',function(){try{if(window.gtag)gtag('event','deploy_request',{page:U})}catch(x){}});show()})();</script>")
        parts.append(sec(r["l"], r["h"], e(r["lead"]), extra=box + js, cls="tint"))
    parts.append(sec(v["l4"], v["h_value"], e(v["value"]),
                     extra='<div class="cta">' + "".join(f'<a class="btn {"dark" if i == 0 else "out"}" href="{u}">{e(t)}</a>' for i, (u, t) in enumerate(v["next"])) + "</div>"))
    parts.append(cta_end(lang))
    write(v["path"], v["title"], v["desc"], "\n\n".join(parts) + GLIDE_JS, active=S["sov"]["path"], lang=lang)


def main():
    for lang, v in S.get("editions", {}).items():  # paired pages, for hreflang
        for a, b in v:
            ALT.setdefault(a, {"en": a})[lang] = b
            ALT[b] = ALT[a]
    home()
    sovereign()
    for lang in S.get("langs", []):
        home(lang, S["home"][lang]["path"])
        sovereign(lang)
    if "definition" in S:
        definition()
        for lang in S.get("langs", []):
            if "definition_" + lang in S:
                definition(lang)
    if "clauses" in S:
        clauses()
    if "register" in S:
        register()
    if "glossary" in S:
        glossary()
        for lang in S.get("langs", []):
            if "glossary_" + lang in S:
                glossary(lang)
    if "chooser" in S:
        chooser()
        for lang in S.get("langs", []):
            if "chooser_" + lang in S:
                chooser(lang)
    if "arabic" in S:
        arabic()
    for k in S.get("sectors", {}):
        sector(k)
    deploy_pages()
    if S.get("feed"):
        feed()
    platform_pages()
    blog()
    about()
    contact()
    outputs()


if __name__ == "__main__":
    main()
