import re, json, time, requests
from collections import deque, Counter
from urllib.parse import urljoin, urlparse, urldefrag, parse_qsl, urlencode, urlunparse
from bs4 import BeautifulSoup

UA = "GrowthMindAI-SEO-Audit/2.0"

def normalize_url(url):
    url = (url or "").strip()
    if not url: raise ValueError("Please enter a website URL.")
    if not url.startswith(("http://", "https://")): url = "https://" + url
    if not urlparse(url).netloc: raise ValueError("Please enter a valid website URL.")
    return url.rstrip("/")

def clean_url(url):
    url = urldefrag(url)[0]
    x = urlparse(url)
    q = [(k,v) for k,v in parse_qsl(x.query, keep_blank_values=True)
         if k.lower() not in {"utm_source","utm_medium","utm_campaign","utm_term","utm_content","gclid","fbclid"}]
    return urlunparse((x.scheme.lower(),x.netloc.lower(),x.path or "/", "",urlencode(q),"")).rstrip("/")

def meta(soup, name=None, prop=None):
    attr = {"name": name} if name else {"property": prop}
    tag = soup.find("meta", attrs=attr)
    return (tag.get("content") or "").strip() if tag else ""

def extract_schema(soup):
    found, errors = [], []
    for tag in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
        raw = tag.string or tag.get_text()
        try:
            obj = json.loads(raw)
            for item in (obj if isinstance(obj,list) else [obj]):
                if isinstance(item,dict):
                    typ = item.get("@type","Unknown")
                    found.append({"type": ", ".join(typ) if isinstance(typ,list) else str(typ),
                                  "name": item.get("name",""), "valid_json": True})
        except Exception as e:
            errors.append(str(e))
            found.append({"type":"Invalid JSON-LD","name":"","valid_json":False})
    return found, errors

def keywords(text, limit=15):
    stop = set("the and for with from this that your you are was were has have had can will our their they them into about after before also not but all any more most".split())
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9-]{2,}", text.lower())
    return [{"keyword":w,"occurrences":n} for w,n in Counter(w for w in words if w not in stop).most_common(limit)]

def audit_page(session, url, domain):
    t0=time.perf_counter()
    r=session.get(url,timeout=15,allow_redirects=True)
    elapsed=round((time.perf_counter()-t0)*1000)
    out={"url":url,"final_url":r.url,"status":r.status_code,"response_time_ms":elapsed,
         "content_type":r.headers.get("Content-Type",""),"issues":[],"warnings":[],"recommendations":[]}
    if "text/html" not in out["content_type"].lower():
        out.update({"is_html":False,"score":0})
        out["issues"].append("URL did not return HTML.")
        return out,[]
    soup=BeautifulSoup(r.text,"html.parser")
    title=soup.title.get_text(" ",strip=True) if soup.title else ""
    desc=meta(soup,name="description")
    hs={f"h{i}":[x.get_text(" ",strip=True) for x in soup.find_all(f"h{i}")] for i in range(1,7)}
    can=soup.find("link",rel=lambda v:v and ("canonical" in v if isinstance(v,list) else "canonical" in str(v).lower()))
    canonical=urljoin(r.url,can.get("href","")) if can and can.get("href") else ""
    robots=(meta(soup,name="robots")+" "+meta(soup,name="googlebot")).lower()
    viewport=meta(soup,name="viewport")
    lang=soup.html.get("lang","") if soup.html else ""
    imgs=soup.find_all("img")
    missing=[x.get("src","") for x in imgs if not (x.get("alt") or "").strip()]
    clean=BeautifulSoup(r.text,"html.parser")
    for x in clean(["script","style","noscript","svg","iframe","nav","footer","header"]): x.decompose()
    text=clean.get_text(" ",strip=True)
    wc=len(re.findall(r"\b[\w'-]+\b",text))
    internal=set(); external=set()
    for a in soup.find_all("a",href=True):
        href=a["href"].strip()
        if href.startswith(("mailto:","tel:","javascript:")): continue
        target=clean_url(urljoin(r.url,href))
        if urlparse(target).scheme not in ("http","https"): continue
        (internal if urlparse(target).netloc.lower()==domain else external).add(target)
    schema,schema_errors=extract_schema(soup)
    ogt,ogd,ogi=meta(soup,prop="og:title"),meta(soup,prop="og:description"),meta(soup,prop="og:image")
    issues=out["issues"]; warnings=out["warnings"]; rec=out["recommendations"]
    if r.status_code>=400: issues.append(f"HTTP status is {r.status_code}.")
    if not title:
        issues.append("Title tag is missing."); rec.append("Add a unique, descriptive title tag (approximately 50–60 characters).")
    elif len(title)<30 or len(title)>60:
        warnings.append(f"Title length is {len(title)} characters; review the 50–60 character guideline.")
        rec.append("Rewrite the title to place the primary topic first and keep it concise (approximately 50–60 characters).")
    if not desc:
        issues.append("Meta description is missing."); rec.append("Write a unique, compelling meta description (approximately 140–160 characters).")
    elif len(desc)<70 or len(desc)>160:
        warnings.append(f"Meta description length is {len(desc)} characters; review the 140–160 character guideline.")
        rec.append("Rewrite the meta description to clearly communicate the page value and call to action.")
    if not hs["h1"]: issues.append("H1 heading is missing."); rec.append("Add one clear H1 describing the page's primary topic.")
    elif len(hs["h1"])>1: warnings.append(f'{len(hs["h1"])} H1 headings detected.'); rec.append("Review heading hierarchy and use one primary H1.")
    if wc<300: warnings.append(f"Visible content is relatively short ({wc} words); assess search intent and content completeness.")
    if not canonical: warnings.append("Canonical tag is missing."); rec.append("Add the preferred canonical URL for this page.")
    if "noindex" in robots: issues.append("A noindex directive is present.")
    if not viewport: warnings.append("Viewport meta tag is missing.")
    if not lang: warnings.append("HTML lang attribute is missing.")
    if missing: warnings.append(f"{len(missing)} images have missing or empty alt text."); rec.append("Add meaningful alt text to informative images; keep decorative image alt attributes empty.")
    if not schema: warnings.append("No JSON-LD structured data detected."); rec.append("Assess accurate Schema.org markup such as Organization, WebSite, BreadcrumbList, Article or Product.")
    if schema_errors: warnings.append("One or more JSON-LD blocks could not be parsed.")
    if not (ogt and ogd): warnings.append("Open Graph title or description is missing.")
    if not ogi: warnings.append("Open Graph image is missing.")
    if not meta(soup,name="twitter:card"): warnings.append("Twitter/X card metadata is missing.")
    if not internal: warnings.append("No crawlable internal links found.")
    if r.url.startswith("http://"): issues.append("Final URL does not use HTTPS.")
    score=max(0,100-min(25,len(issues)*12)-min(45,len(warnings)*5))
    topic=(hs["h1"][0] if hs["h1"] else title or urlparse(r.url).path.strip("/").replace("-"," ") or domain).strip()
    out.update({"is_html":True,"title":title,"title_length":len(title),"meta_description":desc,
      "description_length":len(desc),"h1":" | ".join(hs["h1"]),"h1_count":len(hs["h1"]),
      "h2":" | ".join(hs["h2"]),"h2_count":len(hs["h2"]),"h3_count":len(hs["h3"]),
      "h4_count":len(hs["h4"]),"h5_count":len(hs["h5"]),"h6_count":len(hs["h6"]),
      "heading_hierarchy":" > ".join(x.name.upper() for x in soup.find_all(re.compile(r"^h[1-6]$"))[:40]),
      "word_count":wc,"image_count":len(imgs),"missing_alt_count":len(missing),
      "missing_alt_examples":" | ".join(missing[:10]),"canonical":canonical,"robots_meta":robots,
      "noindex":"noindex" in robots,"viewport":viewport,"html_lang":lang,
      "https":r.url.startswith("https://"),"internal_links_count":len(internal),
      "external_links_count":len(external),"internal_links":sorted(internal),
      "schema_types":", ".join(sorted({x["type"] for x in schema})),"schema_count":len(schema),
      "schema_items":schema,"schema_json_errors":" | ".join(schema_errors),
      "og_title":ogt,"og_description":ogd,"og_image":ogi,"keywords":keywords(text),
      "issues":issues,"warnings":warnings,"recommendations":rec,"score":score,
      "suggested_title":(f"{topic} | {domain.split('.')[0].title()}")[:60],
      "suggested_meta_description":(f"Explore {topic.lower()}. Discover useful information, services and solutions from {domain.split('.')[0].title()}. Visit our website to learn more.")[:160]})
    return out,sorted(internal)

def get_sitemap_urls(session, base, domain, cap):
    found=[]; candidates=[urljoin(base+"/","sitemap.xml")]
    try:
        rr=session.get(urljoin(base+"/","robots.txt"),timeout=10)
        if rr.ok:
            candidates=[line.split(":",1)[1].strip() for line in rr.text.splitlines() if line.lower().startswith("sitemap:")]+candidates
    except requests.RequestException: pass
    seen=set()
    while candidates and len(found)<cap and len(seen)<25:
        sm=candidates.pop(0)
        if sm in seen: continue
        seen.add(sm)
        try:
            rr=session.get(sm,timeout=12)
            if not rr.ok: continue
            xml=BeautifulSoup(rr.text,"xml")
            for loc in xml.find_all("loc"):
                u=loc.get_text(strip=True)
                if u.endswith(".xml"): candidates.append(u)
                elif urlparse(u).netloc.lower()==domain: found.append(clean_url(u))
                if len(found)>=cap: break
        except Exception: pass
    return list(dict.fromkeys(found))[:cap]

def audit_website(website_url,max_pages=100,progress_callback=None):
    base=normalize_url(website_url); domain=urlparse(base).netloc.lower()
    session=requests.Session(); session.headers.update({"User-Agent":UA})
    sitemap=get_sitemap_urls(session,base,domain,max_pages)
    queue=deque([base]+sitemap); queued=set(queue); pages={}; errors=[]
    while queue and len(pages)<max_pages:
        url=clean_url(queue.popleft())
        if url in pages or urlparse(url).netloc.lower()!=domain: continue
        try:
            page,links=audit_page(session,url,domain); pages[url]=page
            for link in links:
                if link not in queued and link not in pages and len(queued)<max_pages*5:
                    queue.append(link); queued.add(link)
        except requests.RequestException as e: errors.append({"url":url,"error":str(e)})
        except Exception as e: errors.append({"url":url,"error":f"Analysis error: {e}"})
        if progress_callback: progress_callback(len(pages),max_pages)
    page_list=list(pages.values()); html=[p for p in page_list if p.get("is_html")]
    issue_rows=[]
    for p in page_list:
        for x in p["issues"]: issue_rows.append({"Severity":"Critical","Page":p.get("final_url",p["url"]),"Finding":x})
        for x in p["warnings"]: issue_rows.append({"Severity":"Warning","Page":p.get("final_url",p["url"]),"Finding":x})
    summary={"website":domain,"audit_date":time.strftime("%Y-%m-%d %H:%M:%S"),
      "pages_crawled":len(page_list),"html_pages":len(html),
      "average_score":round(sum(p["score"] for p in html)/len(html),1) if html else 0,
      "critical_issues":sum(x["Severity"]=="Critical" for x in issue_rows),
      "warnings":sum(x["Severity"]=="Warning" for x in issue_rows),
      "crawl_errors":len(errors),"sitemap_urls_discovered":len(sitemap)}
    return {"summary":summary,"website":domain,"pages":page_list,"issues":issue_rows,"errors":errors,
      "limitations":["Score is a GrowthMind heuristic, not a Google ranking score.",
      "JavaScript-rendered content may not be fully visible to this HTML crawler.",
      "Keyword candidates come from page text; no search volume, ranking or difficulty data is included.",
      "Backlinks, Google index coverage and field Core Web Vitals require connected data sources.",
      "JSON-LD is checked for presence and JSON parsing; use Google's Rich Results Test for rich-result validation.",
      "Only publicly accessible pages within the selected crawl limit are analyzed."]}
