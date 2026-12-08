"""GrowthMind AI - Local, no-API marketing copilot.
Answers from supplied audit/strategy data using deterministic rules and summaries.
"""
from collections import Counter

def build_context(seo_result=None,competitor_result=None,content_result=None,ads_result=None):
    return {"seo":seo_result or {},"competitors":competitor_result or {},"content":content_result or {},"ads":ads_result or {}}

def answer_question(question,context):
    q=(question or "").lower().strip()
    seo=context.get("seo") or {}; comp=context.get("competitors") or {}; content=context.get("content") or {}; ads=context.get("ads") or {}
    out=[]
    if not q: return "Enter a question about the loaded marketing reports."
    if any(x in q for x in ["seo","technical","meta description","h1","audit"]):
        pages=seo.get("pages",[])
        if pages:
            issues=Counter(issue for p in pages for issue in p.get("issues",[]))
            out.append(f"SEO audit: {seo.get('website','website')} — {len(pages)} pages analyzed.")
            out.append("Most frequent findings: "+("; ".join(f"{k} ({v} pages)" for k,v in issues.most_common(8)) or "No recorded issues")+".")
            out.append("Prioritize missing titles/descriptions, H1 problems, canonical/noindex issues and broken crawl paths; review each affected URL.")
        else: out.append("No SEO audit data is loaded yet. Run SEO Intelligence and then ask again.")
    if any(x in q for x in ["competitor","keyword gap","content gap","market"]):
        gaps=comp.get("keyword_gaps",[])
        rows=comp.get("comparison",[])
        if rows:
            out.append("Competitor comparison: "+", ".join(f"{r['domain']} (heuristic score {r['average_heuristic_score']}, {r['pages_crawled']} pages)" for r in rows)+".")
            out.append("Crawl-derived keyword themes missing from your crawled pages: "+(", ".join(gaps[:25]) if gaps else "No gap identified in this limited crawl")+".")
            out.append("These are page-text candidates, not verified ranking keywords or search volumes.")
        else: out.append("No competitor report is loaded. Run Competitor Intelligence first.")
    if any(x in q for x in ["blog","content","calendar","article"]):
        if content: out.append(f"Latest content draft: {content.get('title','Untitled')}. Editorial verification and source checking are required before publication.")
        else: out.append("Generate a blog draft or content calendar in AI Content Studio first.")
    if any(x in q for x in ["ads","advertising","campaign","ctr","cpc","roas"]):
        summary=(ads.get("summary") or {})
        if summary: out.append("Uploaded ads report: "+", ".join(f"{k}={v}" for k,v in summary.items() if v is not None)+".")
        else: out.append("No campaign CSV analysis is loaded. Upload an export in Ads Intelligence to calculate metrics.")
    if not out:
        out=["I can summarize loaded SEO audits, crawl-based competitor comparisons, content drafts and uploaded ad-performance CSVs.",
             "Try asking: 'What are the highest-priority SEO issues?', 'What keyword themes are missing?', or 'Summarize my ad performance'.",
             "This assistant runs locally without an LLM API. It does not invent external research or live metrics."]
    return "\n\n".join(out)
