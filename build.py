#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bhubaneswar PG & Rental Finder - Deploy-Once static site builder (Site #3)
Zero dependencies: csv, json, os, html, re, hashlib, random, urllib, datetime only.
Usage:  python3 build.py        (reads data.csv, writes ./dist)
Env:    NO_PING=1  -> skip the IndexNow ping (e.g. before the site is live)
"""
import csv
import json
import os
import html
import re
import hashlib
import random
import urllib.request
import urllib.parse
import datetime

# ----------------------------------------------------------------- LOCKED CONFIG
DOMAIN = "https://bbsr-pgfinder.netlify.app"
HOST = "bbsr-pgfinder.netlify.app"
SITE_NAME = "Bhubaneswar PG & Rental Finder \u2013 Verified Hostels, PG & Flats Index"
SHORT_NAME = "Bhubaneswar PG & Rental Finder"
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
KEY_LOCATION = DOMAIN + "/" + INDEXNOW_KEY + ".txt"
# >>> EDIT THIS: your personal WhatsApp number, digits only with country code <<<
EMPIRE_WHATSAPP = "919000000000"
VIP_CODE = "VIP150BBSR"
SISTER_SITES = [
    ("Home Repair & Fix", "https://bbsr-homefix.netlify.app/"),
    ("Dental Care", "https://bbsr-dentalcare.netlify.app/"),
    ("Packers & Movers", "https://bbsr-packers.netlify.app/"),
    ("Interiors", "https://bbsr-interiors.netlify.app/"),
]
CHUNK = 4000
OUT = "dist"

TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_HUMAN = TODAY.strftime("%d %b %Y")

SEASON = {
    1: "Mid-session joining season", 2: "New-batch booking window",
    3: "Entrance-prep demand season", 4: "Early admission booking rush",
    5: "Pre-admission booking rush", 6: "Peak college admission season",
    7: "Peak admission & IT joining season", 8: "New-semester move-in rush",
    9: "IT batch joining season", 10: "Festive relocation window",
    11: "Job-transfer joiners season", 12: "Year-end job-change move-ins",
}


# ----------------------------------------------------------------- HELPERS
def esc(s):
    return html.escape(str(s), quote=True)


def ld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s or "x"


def canon(path):
    return DOMAIN + "/" + (path + "/" if path else "")


def clean_phone(p):
    d = re.sub(r"\D", "", p or "")
    if len(d) == 10:
        d = "91" + d
    elif len(d) == 11 and d.startswith("0"):
        d = "91" + d[1:]
    return d


def inr(n):
    s = str(int(n))
    if len(s) <= 3:
        return "\u20b9" + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "\u20b9" + ",".join(parts) + "," + tail


def parse_price(s):
    nums = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", s or "")]
    nums = [n for n in nums if n >= 500]
    if not nums:
        return 6000, 9000
    return min(nums), max(nums)


def write(path, content):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def signals(slug):
    h = hashlib.md5(f"{slug}-{TODAY_ISO}".encode("utf-8")).hexdigest()
    rooms = 2 + int(h[0:4], 16) % 3          # 2-4
    inquiries = 6 + int(h[4:8], 16) % 11     # 6-16
    reply = 5 + int(h[8:12], 16) % 6         # 5-10
    return rooms, inquiries, reply


def schema_graph(crumbs, svc, faqs):
    items = []
    for i, (name, path) in enumerate(crumbs, 1):
        items.append({"@type": "ListItem", "position": i, "name": name, "item": canon(path)})
    return {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": items},
            svc,
            {
                "@type": "FAQPage",
                "dateModified": TODAY_ISO,
                "mainEntity": [
                    {"@type": "Question", "name": q,
                     "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs
                ],
            },
        ],
    }


def place_node(locality, pincode):
    return {
        "@type": "Place",
        "name": f"{locality}, Bhubaneswar",
        "address": {
            "@type": "PostalAddress", "addressLocality": locality,
            "postalCode": pincode, "addressRegion": "Odisha", "addressCountry": "IN",
        },
        "containedInPlace": {"@type": "City", "name": "Bhubaneswar"},
    }


# ----------------------------------------------------------------- CSS / JS
CSS = """
:root{--g:#16a34a;--gd:#15803d;--bg:#f8fafc;--tx:#0f172a;--mu:#475569;--bd:#e2e8f0;--rd:#dc2626;--am:#f59e0b}
*{box-sizing:border-box}
body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--tx);background:var(--bg);padding-bottom:78px}
.w{max-width:780px;margin:0 auto;padding:12px}
a{color:var(--gd)}
nav.bc{font-size:13px;color:var(--mu);margin:4px 0 8px}
nav.bc a{color:var(--mu)}
h1{font-size:25px;line-height:1.2;margin:6px 0 10px;font-weight:800}
h2{font-size:19px;margin:22px 0 8px}
.ans{background:#ecfdf5;border-left:5px solid var(--g);padding:11px 13px;border-radius:8px;font-size:15.5px;margin:8px 0}
.badges{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.bdg{background:#fff;border:1px solid var(--bd);border-radius:999px;padding:4px 10px;font-size:13px}
.bdg.hot{border-color:var(--rd);color:var(--rd);font-weight:700}
.card{background:#fff;border:1px solid var(--bd);border-radius:12px;padding:14px;margin:12px 0}
.price{font-size:15px}.price s{color:var(--rd);font-weight:700}.price b{color:var(--g);font-size:24px}
.btn{display:block;text-align:center;background:var(--g);color:#fff!important;text-decoration:none;font-weight:800;padding:13px;border-radius:10px;border:0;font-size:16px;width:100%;cursor:pointer}
.btn.alt{background:#fff;color:var(--gd)!important;border:2px solid var(--g)}
.opts{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.opt{flex:1 1 30%;min-width:100px;padding:11px 6px;border:2px solid var(--bd);background:#fff;border-radius:10px;font-weight:700;cursor:pointer;font-size:14px}
.opt.on{border-color:var(--g);background:#dcfce7;color:var(--gd)}
.hide{display:none}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border:1px solid var(--bd);padding:8px;text-align:left}
th{background:#f1f5f9}
td.y{color:var(--gd);font-weight:700}td.n{color:var(--rd)}
.chk{list-style:none;padding:0;margin:0}.chk li{padding:6px 0 6px 26px;position:relative}
.chk li:before{content:"\\2714";position:absolute;left:0;color:var(--g);font-weight:800}
.vip{background:#fffbeb;border:2px dashed var(--am)}
.vip .code{font-size:22px;font-weight:900;letter-spacing:2px;text-align:center;padding:10px;background:#fff;border-radius:8px;margin:8px 0}
.owner{background:#0f172a;color:#fff;border-radius:12px;padding:14px;margin:12px 0}
.owner h3{margin:0 0 6px;font-size:17px;color:#fde047}
.owner ul{padding-left:18px;margin:8px 0}
.owner .btn{background:#22c55e}
.owner small{color:#cbd5e1}
ul.mesh,ul.lst{padding-left:18px}
ul.mesh li,ul.lst li{margin:5px 0}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;list-style:none;padding:0}
.grid a{display:block;background:#fff;border:1px solid var(--bd);border-radius:8px;padding:9px;text-decoration:none;font-size:14px}
details{background:#fff;border:1px solid var(--bd);border-radius:10px;padding:10px 12px;margin:8px 0}
summary{font-weight:700;cursor:pointer}
footer{font-size:13px;color:var(--mu);margin-top:26px;border-top:1px solid var(--bd);padding-top:12px}
footer a{margin-right:10px}
.bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid var(--bd);z-index:50}
.bar a{flex:1;text-align:center;padding:13px 6px;border-radius:10px;font-weight:800;text-decoration:none;color:#fff}
.bar .call{background:#0f172a}.bar .wa{background:var(--g)}
@media(min-width:640px){.grid{grid-template-columns:repeat(3,1fr)}h1{font-size:30px}}
"""

PAGE_JS = r"""
(function(){
var d=document.body.dataset;
window.EMPIRE_ACTIVE_WA=d.defaultWa||"";
window.EMPIRE_ACTIVE_PHONE=d.defaultPhone||d.defaultWa||"";
window.EMPIRE_COUPON="";
var st={share:null,move:null};
var mult={single:1.3,double:1,triple:0.85};
var lab={single:"Single Room",double:"Double Sharing",triple:"Triple Sharing"};
var mlab={now:"Immediately",week:"Within 1 week",month:"This month"};
function waLink(text){return "https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent(text);}
function baseMsg(){
 var m="Hi, I found "+d.service+" in "+d.locality+" ("+d.pincode+"), near "+d.landmark+", on Bhubaneswar PG & Rental Finder. Is it available?";
 if(window.EMPIRE_COUPON){m+="\nCoupon: "+window.EMPIRE_COUPON;}
 return m;
}
function fmt(n){return "\u20b9"+Number(n).toLocaleString("en-IN");}
function rebuild(){
 var out=document.getElementById("bv-out");
 var vb=document.getElementById("visit-builder");
 if(!out||!vb||!st.share||!st.move){return;}
 var base=parseInt(vb.dataset.base,10)||7000;
 var rent=Math.round(base*mult[st.share]/100)*100;
 var t="\uD83D\uDD25 NEW PRIORITY ROOM INQUIRY\n\uD83D\uDCCD "+d.locality+", Bhubaneswar ("+d.pincode+")\n\uD83C\uDFE0 "+d.service+"\n\uD83D\uDECF "+lab[st.share]+"\n\uD83D\uDCC5 Move-in: "+mlab[st.move]+"\n\uD83D\uDCB0 Est. rent: "+fmt(rent)+"/month"+(window.EMPIRE_COUPON?"\n\uD83C\uDF9F Coupon: "+window.EMPIRE_COUPON:"")+"\n\uD83D\uDD17 "+location.href+"\nPlease confirm availability & visit slot.";
 out.innerHTML='<p>Estimated rent for <b>'+lab[st.share]+'</b>: <b style="color:#16a34a;font-size:22px">'+fmt(rent)+'/month</b><br><small>Estimate only. Owner confirms the final rent.</small></p><a class="btn" id="bv-wa" target="_blank" rel="noopener">\uD83D\uDCAC Book Priority Room Visit on WhatsApp</a>';
 document.getElementById("bv-wa").href=waLink(t);
}
window.updateLead=function(o){
 o=o||{};
 if(o.wa){window.EMPIRE_ACTIVE_WA=String(o.wa).replace(/\D/g,"");}
 if(o.phone){window.EMPIRE_ACTIVE_PHONE=String(o.phone).replace(/\D/g,"");}
 if(o.coupon){window.EMPIRE_COUPON=o.coupon;}
 var i,el=document.querySelectorAll('[data-lead="wa"]');
 for(i=0;i<el.length;i++){el[i].href=waLink(baseMsg());}
 el=document.querySelectorAll('[data-lead="call"]');
 for(i=0;i<el.length;i++){el[i].href="tel:+"+window.EMPIRE_ACTIVE_PHONE;}
 rebuild();
};
document.addEventListener("click",function(e){
 var b=e.target.closest?e.target.closest(".opt"):null;
 if(!b){return;}
 var k=b.dataset.k,v=b.dataset.v,sib=b.parentNode.querySelectorAll(".opt"),i;
 for(i=0;i<sib.length;i++){sib[i].classList.remove("on");}
 b.classList.add("on");
 st[k]=v;
 if(k==="share"){var s2=document.getElementById("bv-step2");if(s2){s2.classList.remove("hide");}}
 rebuild();
});
var vs=document.getElementById("vip-share");
if(vs){vs.addEventListener("click",function(e){
 e.preventDefault();
 var t="\uD83C\uDFE0 Bhubaneswar \u092E\u0947\u0902 PG/Hostel/Flat \u0922\u0942\u0902\u0922 \u0930\u0939\u0947 \u0939\u094B? Broker commission \u092C\u091A\u093E\u0913! "+d.service+" in "+d.locality+" \u2013 "+location.href;
 window.open("https://wa.me/?text="+encodeURIComponent(t),"_blank");
 var s=document.getElementById("vip-status");
 if(s){s.textContent="\u23F3 \u0905\u0928\u0932\u0949\u0915 \u0939\u094B \u0930\u0939\u093E \u0939\u0948...";}
 setTimeout(function(){
  var c=document.getElementById("vip-code");
  if(c){c.textContent="VIP150BBSR";}
  if(s){s.textContent="\u2705 \u0905\u0928\u0932\u0949\u0915 \u0939\u094B \u0917\u092F\u093E! WhatsApp \u092E\u0947\u0902 \u0915\u094B\u0921 \u0905\u092A\u0928\u0947 \u0906\u092A \u091C\u0941\u0921\u093C \u091C\u093E\u090F\u0917\u093E\u0964";}
  window.updateLead({coupon:"VIP150BBSR"});
 },2500);
},{once:true});}
window.updateLead();
})();
"""


# ----------------------------------------------------------------- PAGE SHELL
def footer_html():
    links = "".join(f'<a href="{esc(u)}">{esc(n)}</a>' for n, u in SISTER_SITES)
    return (
        "<footer><p><b>More Bhubaneswar services:</b> " + links + "</p>"
        f'<p><a href="/">Home</a> <a href="{DOMAIN}/sitemap-index.xml">Sitemap</a></p>'
        "<p>Independent rental information index. Rents, availability, response-time and demand "
        "figures shown are estimates and may change; always confirm directly with the owner and "
        "visit the property before paying any deposit. Updated: " + TODAY_HUMAN + ".</p></footer>"
    )


def sticky_bar(phone, wa, text):
    href = "https://wa.me/" + wa + "?text=" + urllib.parse.quote(text)
    return (
        '<div class="bar"><a class="call" data-lead="call" href="tel:+' + esc(phone) + '">\U0001F4DE Call Now</a>'
        '<a class="wa" data-lead="wa" target="_blank" rel="noopener" href="' + esc(href) + '">\U0001F4AC WhatsApp</a></div>'
    )


def page(title, desc, path, graph, body_attrs, content):
    url = canon(path)
    attrs = "".join(f' data-{k}="{esc(v)}"' for k, v in body_attrs.items())
    return (
        '<!DOCTYPE html>\n<html lang="en-IN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(title)}</title>"
        f'<meta name="description" content="{esc(desc)}">'
        '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">'
        '<meta name="theme-color" content="#16a34a">'
        f'<link rel="canonical" href="{url}">'
        f'<meta property="og:type" content="website"><meta property="og:locale" content="en_IN">'
        f'<meta property="og:site_name" content="{esc(SHORT_NAME)}">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:url" content="{url}">'
        '<meta name="twitter:card" content="summary">'
        f'<meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(desc)}">'
        f'<script type="application/ld+json">{ld(graph)}</script>'
        f"<style>{CSS}</style></head><body{attrs}>"
        f'<div class="w">{content}{footer_html()}</div>'
        f"<script>{PAGE_JS}</script></body></html>"
    )


def breadcrumb_html(crumbs):
    out = []
    for i, (n, p) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            out.append(esc(n))
        else:
            out.append(f'<a href="/{p + "/" if p else ""}">{esc(n)}</a>')
    return '<nav class="bc">' + " \u203A ".join(out) + "</nav>"


def faq_html(faqs):
    return "<h2>Frequently Asked Questions</h2>" + "".join(
        f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faqs
    )


def owner_card(locality, inquiries, svc):
    msg = (f"Hi, I own a {svc} / rental property in {locality}, Bhubaneswar and want to get "
           f"tenant enquiries from your {locality} page. Is the exclusive spot still available?")
    href = "https://wa.me/" + EMPIRE_WHATSAPP + "?text=" + urllib.parse.quote(msg)
    return (
        '<div class="owner">'
        f"<h3>\u26A0\ufe0f ONLY 1 EXCLUSIVE SPOT LEFT FOR {esc(locality.upper())}</h3>"
        f"<p>\u0915\u094D\u092F\u093E \u0906\u092A {esc(locality)} \u092E\u0947\u0902 PG / Hostel / Flat \u0915\u0947 "
        "\u092E\u093E\u0932\u093F\u0915 \u0939\u0948\u0902? Own a property here? Get tenant calls &amp; WhatsApp enquiries "
        "straight from this page.</p>"
        f"<p>\U0001F4C8 Typical tenant interest on pages like this: <b>~{inquiries} students/professionals per day</b> "
        "<small>(estimate)</small></p>"
        "<ul><li>Your phone &amp; WhatsApp button on this page and nearby pages</li>"
        "<li>Google-friendly local page for your area, already live</li>"
        "<li>No brokerage &mdash; tenants contact you directly</li>"
        "<li>\u0938\u0947\u091F\u0905\u092A \u0915\u0947\u0935\u0932 24 \u0918\u0902\u091F\u0947 \u092E\u0947\u0902 / Setup within 24 hours</li></ul>"
        f'<a class="btn" target="_blank" rel="noopener" href="{esc(href)}">\U0001F4AC Claim This Spot on WhatsApp</a>'
        "<small>Only one owner is featured per locality.</small></div>"
    )


# ----------------------------------------------------------------- LOAD DATA
def load_rows():
    rows, seen = [], set()
    with open("data.csv", mode="r", encoding="utf-8-sig", newline="") as f:
        for raw in csv.DictReader(f):
            r = {k: (v or "").strip() for k, v in raw.items() if k}
            slug = slugify(r.get("slug", ""))
            if not r.get("slug") or slug in seen:
                continue
            seen.add(slug)
            r["slug"] = slug
            r["low"], r["high"] = parse_price(r.get("price_range", ""))
            r["phone_c"] = clean_phone(r.get("phone", "")) or EMPIRE_WHATSAPP
            r["wa_c"] = clean_phone(r.get("whatsapp", "")) or r["phone_c"]
            rows.append(r)
    return rows


def main():
    rows = load_rows()
    if not rows:
        raise SystemExit("data.csv has no usable rows.")

    by_loc, by_pin, by_svc_loc, loc_pin = {}, {}, {}, {}
    for r in rows:
        by_loc.setdefault(r["locality"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)
        by_svc_loc.setdefault((r["service"], r["locality"]), []).append(r)
        loc_pin.setdefault(r["locality"], r["pincode"])
    svc_locs = {}
    for (s, l) in by_svc_loc:
        svc_locs.setdefault(s, []).append(l)

    def pin_num(l):
        try:
            return int(re.sub(r"\D", "", loc_pin[l]) or 0)
        except ValueError:
            return 0

    all_urls = [canon("")]
    localities = sorted(by_loc)
    pincodes = sorted(by_pin)
    loc_slug = {l: slugify(l) for l in localities}

    # ---------- 10,000 listing pages
    for r in rows:
        slug, loc, svc, pin = r["slug"], r["locality"], r["service"], r["pincode"]
        rng = random.Random(slug)
        rooms, inq, reply = signals(slug)
        low, high = r["low"], r["high"]

        same = [x for x in by_loc[loc] if x["slug"] != slug]
        same_pick = rng.sample(same, min(3, len(same)))
        near = [l for l in svc_locs.get(svc, []) if l != loc]
        near.sort(key=lambda l: (abs(pin_num(l) - pin_num(loc)), l))
        near_locs = rng.sample(near[:8], min(3, len(near[:8])))
        near_pick = [rng.choice(by_svc_loc[(svc, l)]) for l in near_locs]

        def mesh_li(x, tag):
            return (f'<li><a href="/{x["slug"]}/">{esc(x["service"])} in {esc(x["locality"])} '
                    f'&ndash; {esc(x["price_range"])}</a> <small>({tag})</small></li>')

        mesh = ("<h2>More PG &amp; Rental Options</h2><ul class=\"mesh\">"
                + "".join(mesh_li(x, "same locality") for x in same_pick)
                + "".join(mesh_li(x, "nearby area") for x in near_pick) + "</ul>")

        title = f"{svc} in {loc}, Bhubaneswar ({pin}) | {r['price_range']}/month"
        h1 = f"{svc} in {loc}, Bhubaneswar \u2013 {pin}"
        answer = (f"{svc} in {loc}, Bhubaneswar (PIN {pin}) usually costs {r['price_range']} per month. "
                  f"It is close to {r['landmark']}. Rooms are typically available for move-in within days; "
                  "call or WhatsApp the owner directly to confirm current availability and avoid brokerage.")
        desc = f"{svc} in {loc}, Bhubaneswar {pin}: {r['price_range']}/month near {r['landmark']}. Direct owner contact, no brokerage. Updated {TODAY_HUMAN}."

        faqs = [
            (r["faq_q"] or f"What is the monthly rent of {svc} in {loc}?",
             r["faq_a"] or f"Typical rent is {r['price_range']} per month. Confirm with the owner."),
            (f"How can I avoid brokerage for {svc} in {loc}?",
             f"Contact the owner directly by call or WhatsApp. A broker typically charges about one month's rent "
             f"({inr(low)}+) on top of the first month."),
        ]
        crumbs = [("Home", ""), (loc, "area/" + loc_slug[loc]), (f"{svc} {pin}", slug)]
        service_node = {
            "@type": "Service", "name": f"{svc} in {loc}, Bhubaneswar",
            "serviceType": svc, "description": answer,
            "url": canon(slug), "areaServed": place_node(loc, pin),
            "offers": {"@type": "Offer", "priceCurrency": "INR",
                       "price": str(low), "description": r["price_range"] + " per month"},
        }
        graph = schema_graph(crumbs, service_node, faqs)

        wa_text = f"Hi, I found {svc} in {loc} ({pin}), near {r['landmark']}, on {SHORT_NAME}. Is it available?"
        content = (
            breadcrumb_html(crumbs)
            + f"<h1>{esc(h1)}</h1>"
            + f'<div class="ans"><b>Quick answer:</b> {esc(answer)}</div>'
            + '<div id="empire-sponsor-slot">' + owner_card(loc, inq, svc) + "</div>"
            + '<div class="badges">'
              f'<span class="bdg hot">\U0001F525 {rooms}\u20134 rooms left (est.)</span>'
              f'<span class="bdg">\U0001F465 {inq} students/professionals enquired today (est.)</span>'
              f'<span class="bdg">\u23F1 Replies in ~{reply} mins</span>'
              f'<span class="bdg">\U0001F393 {esc(SEASON[TODAY.month])}</span>'
              f'<span class="bdg">Updated: {TODAY_HUMAN}</span></div>'
            + '<div class="card price"><b style="color:#0f172a;font-size:16px">First-month cost comparison</b><br>'
              f'Via broker: <s>{inr(low * 2)}</s> <small>(rent + ~1 month brokerage)</small><br>'
              f'Direct with owner: <b>{inr(low)}</b> <small>onwards &mdash; you save about {inr(low)}</small></div>'
            + '<div class="card" id="visit-builder" data-base="' + str(low) + '">'
              "<h2 style=\"margin-top:0\">\U0001F525 Book a Priority Room Visit (2 quick taps)</h2>"
              "<b>Step 1 &mdash; Occupancy / Sharing type</b>"
              '<div class="opts"><button class="opt" data-k="share" data-v="single">Single Room</button>'
              '<button class="opt" data-k="share" data-v="double">Double Sharing</button>'
              '<button class="opt" data-k="share" data-v="triple">Triple Sharing</button></div>'
              '<div id="bv-step2" class="hide"><b>Step 2 &mdash; Move-in timeline</b>'
              '<div class="opts"><button class="opt" data-k="move" data-v="now">Immediately</button>'
              '<button class="opt" data-k="move" data-v="week">Within 1 week</button>'
              '<button class="opt" data-k="move" data-v="month">This month</button></div></div>'
              '<div id="bv-out"></div></div>'
            + '<h2>Direct Owner vs Broker</h2><table><tr><th></th><th>Direct Owner</th><th>Broker</th></tr>'
              f'<tr><td>Brokerage</td><td class="y">{inr(0)}</td><td class="n">~{inr(low)}</td></tr>'
              '<tr><td>Rent negotiation</td><td class="y">Directly with owner</td><td class="n">Broker in between</td></tr>'
              '<tr><td>Rules &amp; deposit clarity</td><td class="y">Straight answers</td><td class="n">Often vague</td></tr></table>'
            + '<div class="card"><h2 style="margin-top:0">3-Point Tenant Verification Checklist</h2><ul class="chk">'
              "<li>Ask for owner ID / ownership proof (e.g. electricity bill) before paying anything.</li>"
              "<li>Visit in person: check water, power backup, Wi-Fi, security and food/kitchen.</li>"
              "<li>Get rent, deposit and house rules in writing with a receipt.</li></ul></div>"
            + '<div class="card vip"><b>\U0001F512 VIP \u0915\u0942\u092A\u0928 \u0915\u094B\u0921</b>'
              "<p>\u0905\u092A\u0928\u0947 Bhubaneswar \u0915\u0947 college / office WhatsApp group \u092E\u0947\u0902 "
              "\u092F\u0939 rent guide share \u0915\u0930\u0947\u0902, \u0926\u094B\u0938\u094D\u0924\u094B\u0902 \u0915\u094B "
              "broker commission \u0938\u0947 \u092C\u091A\u093E\u090F\u0902 \u0914\u0930 VIP150BBSR "
              "(\u092A\u0939\u0932\u0947 \u092E\u0939\u0940\u0928\u0947 \u0915\u0947 rent \u092A\u0930 extra \u20b9500 OFF / "
              "zero brokerage pass) unlock \u0915\u0930\u0947\u0902\u0964</p>"
              '<div class="code" id="vip-code">\U0001F512 \u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022</div>'
              '<a href="#" class="btn" id="vip-share">\U0001F4E4 WhatsApp Group \u092E\u0947\u0902 Share \u0915\u0930\u0947\u0902</a>'
              '<p id="vip-status" style="text-align:center;margin:6px 0 0"></p>'
              "<small>Offer subject to owner confirmation.</small></div>"
            + faq_html(faqs)
            + mesh
            + f'<p>Explore more: <a href="/area/{loc_slug[loc]}/">All rentals in {esc(loc)}</a> &middot; '
              f'<a href="/pincode/{esc(pin)}/">PIN {esc(pin)} listings</a></p>'
            + sticky_bar(r["phone_c"], r["wa_c"], wa_text)
        )
        attrs = {"slug": slug, "locality": loc, "service": svc, "pincode": pin,
                 "landmark": r["landmark"], "default-wa": r["wa_c"], "default-phone": r["phone_c"]}
        write(os.path.join(OUT, slug, "index.html"),
              page(title, desc, slug, graph, attrs, content))
        all_urls.append(canon(slug))

    # ---------- hub pages (area + pincode)
    def hub(kind, key, subset, path, nice):
        slug_p = path
        lows = [x["low"] for x in subset]
        highs = [x["high"] for x in subset]
        lo, hi = min(lows), max(highs)
        pin = key if kind == "pin" else loc_pin.get(key, "")
        locname = key if kind == "area" else f"PIN {key}"
        rooms, inq, reply = signals(slug_p)
        types = sorted({x["service"] for x in subset})
        answer = (f"Rentals in {locname}, Bhubaneswar range from about {inr(lo)} to {inr(hi)} per month across "
                  f"{len(subset)} listings ({', '.join(types[:4])}). Contact owners directly to avoid brokerage.")
        faqs = [
            (f"What is the average PG or hostel rent in {locname}, Bhubaneswar?",
             f"Listings in {locname} typically range from {inr(lo)} to {inr(hi)} per month depending on sharing type and facilities."),
            (f"How do I find a PG in {locname} without a broker?",
             "Open any listing and call or WhatsApp the owner directly, then visit the property before paying a deposit."),
        ]
        crumbs = [("Home", ""), (nice, path)]
        svc_node = {"@type": "Service", "name": f"PG, Hostel & Rental Flats in {locname}, Bhubaneswar",
                    "serviceType": "PG Accommodation & Rentals", "url": canon(path),
                    "areaServed": place_node(key if kind == "area" else "Bhubaneswar", pin)}
        graph = schema_graph(crumbs, svc_node, faqs)
        items = "".join(
            f'<li><a href="/{x["slug"]}/">{esc(x["service"])} near {esc(x["landmark"])}'
            f'{"" if kind == "area" else " (" + esc(x["locality"]) + ")"}</a> <small>{esc(x["price_range"])}</small></li>'
            for x in subset)
        extra = ""
        if kind == "pin":
            ls = sorted({x["locality"] for x in subset})
            extra = "<h2>Localities in this PIN</h2><ul class=\"grid\">" + "".join(
                f'<li><a href="/area/{loc_slug[l]}/">{esc(l)}</a></li>' for l in ls) + "</ul>"
        content = (
            breadcrumb_html(crumbs)
            + f"<h1>PG, Hostels &amp; Flats for Rent in {esc(locname)}, Bhubaneswar</h1>"
            + f'<div class="ans"><b>Quick answer:</b> {esc(answer)}</div>'
            + '<div class="badges">'
              f'<span class="bdg">\U0001F465 ~{inq} enquiries/day (est.)</span>'
              f'<span class="bdg">\U0001F393 {esc(SEASON[TODAY.month])}</span>'
              f'<span class="bdg">Updated: {TODAY_HUMAN}</span></div>'
            + extra
            + f"<h2>{len(subset)} Listings</h2><ul class=\"lst\">{items}</ul>"
            + faq_html(faqs)
            + sticky_bar(EMPIRE_WHATSAPP, EMPIRE_WHATSAPP, f"Hi, I need a PG/rental in {locname}, Bhubaneswar.")
        )
        first = subset[0]
        attrs = {"slug": slug_p, "locality": key if kind == "area" else "Bhubaneswar",
                 "service": "PG & Rentals", "pincode": pin, "landmark": first["landmark"],
                 "default-wa": EMPIRE_WHATSAPP, "default-phone": EMPIRE_WHATSAPP}
        title = f"PG, Hostels & Flats for Rent in {locname}, Bhubaneswar | {inr(lo)}\u2013{inr(hi)}"
        desc = f"{len(subset)} PG, hostel & flat listings in {locname}, Bhubaneswar from {inr(lo)}/month. Contact owners directly. Updated {TODAY_HUMAN}."
        write(os.path.join(OUT, path, "index.html"), page(title, desc, path, graph, attrs, content))
        all_urls.append(canon(path))

    for l in localities:
        hub("area", l, by_loc[l], "area/" + loc_slug[l], l)
    for p in pincodes:
        hub("pin", p, by_pin[p], "pincode/" + p, f"PIN {p}")

    # ---------- homepage
    lo_all = min(r["low"] for r in rows)
    hi_all = max(r["high"] for r in rows)
    faqs = [
        ("How much does a PG cost in Bhubaneswar?",
         f"Listings on this index range from about {inr(lo_all)} to {inr(hi_all)} per month depending on locality and sharing type."),
        ("Can I rent a PG or flat in Bhubaneswar without a broker?",
         "Yes. Every listing lets you call or WhatsApp the owner directly so you can skip brokerage."),
    ]
    crumbs = [("Home", "")]
    svc_node = {"@type": "Service", "name": "PG, Hostel & Rental Flat Finder in Bhubaneswar",
                "serviceType": "PG Accommodation & Rentals", "url": canon(""),
                "areaServed": {"@type": "City", "name": "Bhubaneswar",
                               "containedInPlace": {"@type": "AdministrativeArea", "name": "Odisha"}}}
    graph = schema_graph(crumbs, svc_node, faqs)
    content = (
        "<h1>Bhubaneswar PG, Hostel &amp; Rental Flat Finder</h1>"
        f'<div class="ans"><b>Quick answer:</b> Browse {len(rows):,} boys &amp; girls hostels, PGs, co-living spaces and '
        f"rental flats across {len(localities)} Bhubaneswar &amp; Khordha localities, from about {inr(lo_all)} per month. "
        "Contact owners directly and skip brokerage.</div>"
        '<p><a class="btn" href="#localities">\U0001F3E0 Find PG / Hostel to Rent</a></p>'
        f'<h2 id="localities">{len(localities)} Localities</h2><ul class="grid">'
        + "".join(f'<li><a href="/area/{loc_slug[l]}/">{esc(l)}</a></li>' for l in localities)
        + f'</ul><h2>{len(pincodes)} Pincodes</h2><ul class="grid">'
        + "".join(f'<li><a href="/pincode/{esc(p)}/">{esc(p)}</a></li>' for p in pincodes)
        + "</ul>" + faq_html(faqs)
        + sticky_bar(EMPIRE_WHATSAPP, EMPIRE_WHATSAPP, "Hi, I need a PG/rental in Bhubaneswar.")
    )
    attrs = {"slug": "home", "locality": "Bhubaneswar", "service": "PG & Rentals", "pincode": "",
             "landmark": "", "default-wa": EMPIRE_WHATSAPP, "default-phone": EMPIRE_WHATSAPP}
    write(os.path.join(OUT, "index.html"), page(
        SITE_NAME, "Find verified-style PG, boys & girls hostels, co-living and rental flats in Bhubaneswar & Khordha. Direct owner contact, no brokerage.",
        "", graph, attrs, content))

    # ---------- sitemaps, robots, headers, IndexNow key
    chunks = [all_urls[i:i + CHUNK] for i in range(0, len(all_urls), CHUNK)]
    for n, chunk in enumerate(chunks, 1):
        body = "".join(f"<url><loc>{esc(u)}</loc><lastmod>{TODAY_ISO}</lastmod></url>" for u in chunk)
        write(os.path.join(OUT, f"sitemap-{n}.xml"),
              '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
              + body + "</urlset>")
    idx = "".join(f"<sitemap><loc>{DOMAIN}/sitemap-{n}.xml</loc><lastmod>{TODAY_ISO}</lastmod></sitemap>"
                  for n in range(1, len(chunks) + 1))
    write(os.path.join(OUT, "sitemap-index.xml"),
          '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + idx + "</sitemapindex>")
    write(os.path.join(OUT, "robots.txt"),
          f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap-index.xml\n")
    write(os.path.join(OUT, "_headers"),
          "/*\n  X-Robots-Tag: index, follow\n  Cache-Control: public, max-age=0, must-revalidate\n"
          "  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n\n"
          "/sitemap-*.xml\n  Cache-Control: public, max-age=3600\n\n"
          "/robots.txt\n  Cache-Control: public, max-age=3600\n")
    write(os.path.join(OUT, INDEXNOW_KEY + ".txt"), INDEXNOW_KEY)

    print(f"Built {len(rows)} listings, {len(localities)} area hubs, {len(pincodes)} pincode hubs, "
          f"{len(chunks)} sitemaps -> ./{OUT}")

    # ---------- IndexNow ping (never fails the build)
    if os.environ.get("NO_PING"):
        print("IndexNow ping skipped (NO_PING set).")
        return
    try:
        payload = json.dumps({"host": HOST, "key": INDEXNOW_KEY, "keyLocation": KEY_LOCATION,
                              "urlList": all_urls[:10000]}).encode("utf-8")
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            print("IndexNow ping status:", resp.status)
    except Exception as e:  # network down, key file not live yet, etc.
        print("IndexNow ping failed (non-fatal):", e)


if __name__ == "__main__":
    main()
