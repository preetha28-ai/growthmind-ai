"""GrowthMind AI - Competitor Intelligence engine.
Uses public website crawling and sitemap discovery. It does not claim private
ranking, search-volume, paid-traffic or backlink metrics.
"""
import re, time, json
from collections import Counter
from urllib.parse import urljoin, urlparse, urldefrag
import requests
from bs4 import BeautifulSoup

HEADERS={"User-Agent":"GrowthMindAI-ResearchBot/1.0 (+public website analysis)"}
STOP=set("""about above after again against all also am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not of off on once only or other our ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why will with you your yours yourself yourselves""".split())

def _clean(url):
    url=url.strip()
    if not url.startswith(("http://","https://")): url="https://"+url
    p=urlparse(url)
    if not p.netloc: raise ValueError("Enter a valid website URL.")
    return url.rstrip("/")

def _same_domain(a,b):
    return urlparse(a).netloc.lower().removeprefix("www.") == urlparse(b).netloc.lower().removeprefix("www.")

def _extract_keywords(text, limit=35):
    words=re.findall(r"[a-zA-Z][a-zA-Z0-9-]{2,}",(text or "").lower())
    counts=Counter(w for w in words if w not in STOP and not w.isdigit())
    return [{"keyword":w,"occurrences":n} for w,n in counts.most_common(limit)]

def crawl_domain(url,max_pages=30,timeout=12):
    root=_clean(url); domain=urlparse(root).netloc
    session=requests.Session(); session.headers.update(HEADERS)
    queue=[root]; seen=set(); pages=[]; errors=[]; sitemap_urls=[]
    # Discover sitemap URLs from robots.txt and conventional sitemap.xml
    robots=urljoin(root+"/","robots.txt")
    try:
        rr=session.get(robots,timeout=timeout)
        if rr.ok:
            sitemap_urls += re.findall(r"(?im)^sitemap:\s*(\S+)",rr.text)
    except requests.RequestException: pass
    sitemap_urls.append(urljoin(root+"/","sitemap.xml"))
    for sm in list(dict.fromkeys(sitemap_urls))[:5]:
        try:
            sr=session.get(sm,timeout=timeout)
            if sr.ok and "xml" in sr.headers.get("content-type","").lower() or (sr.ok and sr.text.lstrip().startswith("<?xml")):
                xml=BeautifulSoup(sr.text,"xml")
                for loc in xml.find_all("loc"):
                    target=loc.get_text(strip=True)
                    if _same_domain(root,target): queue.append(target)
                    if len(queue)>=max_pages*4: break
        except Exception: pass
    while queue and len(pages)<max_pages:
        u=urldefrag(queue.pop(0))[0].rstrip("/")
        if u in seen or not _same_domain(root,u): continue
        seen.add(u)
        try:
            start=time.time(); resp=session.get(u,timeout=timeout,allow_redirects=True)
            elapsed=round((time.time()-start)*1000)
            if "text/html" not in resp.headers.get("content-type","").lower(): continue
            soup=BeautifulSoup(resp.text,"html.parser")
            title=soup.title.get_text(" ",strip=True) if soup.title else ""
            desc=soup.find("meta",attrs={"name":re.compile("^description$",re.I)})
            desc=(desc.get("content") or "").strip() if desc else ""
            headings={f"h{i}":[x.get_text(" ",strip=True) for x in soup.find_all(f"h{i}")] for i in range(1,7)}
            for x in soup(["script","style","noscript","svg","iframe"]): x.decompose()
            body=soup.get_text(" ",strip=True)
            canonical=soup.find("link",rel=lambda v: v and "canonical" in (v if isinstance(v,str) else " ".join(v)))
            canon=urljoin(resp.url,canonical.get("href","")) if canonical else ""
            imgs=soup.find_all("img")
            links=[]
            for a in soup.find_all("a",href=True):
                target=urldefrag(urljoin(resp.url,a["href"]))[0]
                if _same_domain(root,target) and target not in seen and target not in queue: queue.append(target)
                elif urlparse(target).scheme in ("http","https") and not _same_domain(root,target): links.append(target)
            schema=[]; schema_errors=[]
            for sc in soup.find_all("script",type=re.compile("ld\\+json",re.I)):
                try:
                    obj=json.loads(sc.string or sc.get_text())
                    objs=obj if isinstance(obj,list) else [obj]
                    for ob in objs:
                        if isinstance(ob,dict):
                            typ=ob.get("@type","Unknown")
                            schema.append({"type":", ".join(typ) if isinstance(typ,list) else str(typ),"name":ob.get("name",""),"valid_json":True})
                except Exception as e: schema_errors.append(str(e))
            visible_words=re.findall(r"\b[\w'-]+\b",body)
            robots_meta=soup.find("meta",attrs={"name":re.compile("^(robots|googlebot)$",re.I)})
            robots_content=(robots_meta.get("content","") if robots_meta else "")
            og=lambda prop: (soup.find("meta",property=prop) or {}).get("content","")
            page={"url":u,"final_url":resp.url,"status":resp.status_code,"response_time_ms":elapsed,
              "title":title,"title_length":len(title),"meta_description":desc,"description_length":len(desc),
              "headings":headings,"h1_count":len(headings["h1"]),"h1": " | ".join(headings["h1"]),
              "word_count":len(visible_words),"keywords":_extract_keywords(body),
              "canonical":canon,"robots_meta":robots_content,"noindex":"noindex" in robots_content.lower(),
              "https":resp.url.startswith("https://"),"image_count":len(imgs),
              "missing_alt_count":sum(1 for im in imgs if not im.get("alt","").strip()),
              "internal_links_count":sum(1 for x in queue if _same_domain(root,x)),
              "external_links_count":len(links),"schema_items":schema,"schema_json_errors":schema_errors,
              "issues":[]}
            if not title: page["issues"].append("Missing title tag")
            if not desc: page["issues"].append("Missing meta description")
            if not headings["h1"]: page["issues"].append("Missing H1")
            if len(headings["h1"])>1: page["issues"].append("Multiple H1 headings")
            if len(visible_words)<300: page["issues"].append("Low visible word count (under 300)")
            if not canon: page["issues"].append("Missing canonical")
            if page["missing_alt_count"]: page["issues"].append(f'{page["missing_alt_count"]} images missing alt text')
            if page["noindex"]: page["issues"].append("Noindex directive present")
            if not schema: page["issues"].append("No JSON-LD structured data detected")
            page["score"]=max(0,100-len(page["issues"])*9)
            pages.append(page)
        except Exception as e: errors.append({"url":u,"error":str(e)})
    return {"domain":domain,"root_url":root,"pages":pages,"errors":errors,"pages_crawled":len(pages)}

def compare_competitors(own_url,competitor_urls,max_pages=25):
    targets=[("Your website",own_url)]+[(f"Competitor {i}",u) for i,u in enumerate(competitor_urls,1) if u.strip()]
    crawls=[]
    for label,url in targets:
        data=crawl_domain(url,max_pages=max_pages)
        data["label"]=label
        crawls.append(data)
    keyword_sets={}
    for data in crawls:
        counter=Counter()
        for page in data["pages"]:
            counter.update({x["keyword"]:x["occurrences"] for x in page["keywords"]})
        keyword_sets[data["domain"]]=counter
    own=crawls[0]; own_terms=set(keyword_sets[own["domain"]])
    all_comp=set().union(*(set(keyword_sets[x["domain"]]) for x in crawls[1:])) if len(crawls)>1 else set()
    gaps=sorted(all_comp-own_terms)
    rows=[]
    for c in crawls:
        pages=c["pages"]; terms=keyword_sets[c["domain"]]
        rows.append({"label":c["label"],"domain":c["domain"],"pages_crawled":len(pages),
          "average_heuristic_score":round(sum(p["score"] for p in pages)/len(pages),1) if pages else 0,
          "keyword_candidates":len(terms),"total_visible_words":sum(p["word_count"] for p in pages),
          "pages_missing_meta":sum(not p["meta_description"] for p in pages),
          "pages_missing_h1":sum(not p["h1_count"] for p in pages),
          "pages_without_schema":sum(not p["schema_items"] for p in pages)})
    recommendations=[]
    if gaps: recommendations.append({"priority":"High","opportunity":"Competitor keyword themes not found on your crawled pages","detail":", ".join(gaps[:40]),"action":"Validate search intent and search demand, then create or improve relevant pages."})
    for p in own["pages"]:
        for issue in p["issues"]:
            recommendations.append({"priority":"High" if issue in ("Missing title tag","Missing meta description","Missing H1") else "Medium","opportunity":issue,"detail":p["final_url"],"action":"Review and fix this page-level issue."})
    return {"comparison":rows,"crawls":crawls,"keyword_gaps":gaps,
      "keyword_evidence":"Keyword candidates are extracted from visible text on crawled pages; they are not verified Google rankings or search volumes.",
      "recommendations":recommendations,
      "limitations":["No private competitor analytics are accessed.","Exact ranking positions, search volume, keyword difficulty and backlink counts require separate data providers or authorized owner accounts.","Crawl coverage depends on public access, robots rules, JavaScript rendering and the selected page limit."]}
