"""GrowthMind AI - Ads intelligence.
Public ad-library research links + CSV analysis. Does not scrape private ad accounts.
"""
from urllib.parse import quote
import pandas as pd

def build_ad_research(brand,industry,location,keywords=None,competitors=None):
    keywords=keywords or []; competitors=competitors or []
    terms=list(dict.fromkeys([brand,industry,*keywords,*competitors]))
    meta=[]
    google=[]
    for term in terms:
        meta.append({"search_term":term,"platform":"Meta","url":"https://www.facebook.com/ads/library/?active_status=active&ad_type=ALL&country=ALL&q="+quote(term)})
        google.append({"search_term":term,"platform":"Google","url":"https://adstransparency.google.com/?region=anywhere&query="+quote(term)})
    return {"brief":{"brand":brand,"industry":industry,"location":location,"research_terms":terms},
      "meta_ad_library":meta,"google_ads_transparency":google,
      "research_checklist":["Record advertiser and page name","Capture ad start date and active status if displayed","Record exact primary text, headline and CTA","Note image, video, carousel or search format","Record landing page URL and offer","Identify repeated hooks and positioning","Compare claims and proof points","Save observation date and source URL"],
      "limits":["Public ad libraries do not disclose ordinary advertisers' complete targeting, budgets, conversion rates or ROAS.","Results must be opened and reviewed; these links do not represent an automated full ad archive.","Availability and filters vary by country, platform and ad category."]}

def analyze_ads_csv(uploaded_file):
    df=pd.read_csv(uploaded_file)
    lower={c.lower().strip():c for c in df.columns}
    def find(*names):
        for n in names:
            if n in lower: return lower[n]
        return None
    impressions=find("impressions","impression")
    clicks=find("clicks","link clicks")
    spend=find("spend","amount spent","cost")
    conversions=find("conversions","results","purchases","leads")
    revenue=find("revenue","purchase conversion value","conversion value")
    required=[("impressions",impressions),("clicks",clicks),("spend",spend)]
    missing=[n for n,c in required if c is None]
    if missing: raise ValueError("CSV must contain columns for: "+", ".join(missing))
    for c in [impressions,clicks,spend,conversions,revenue]:
        if c: df[c]=pd.to_numeric(df[c],errors="coerce").fillna(0)
    total_imp=df[impressions].sum(); total_click=df[clicks].sum(); total_spend=df[spend].sum()
    total_conv=df[conversions].sum() if conversions else None
    total_rev=df[revenue].sum() if revenue else None
    result={"rows_analyzed":len(df),"impressions":int(total_imp),"clicks":int(total_click),"spend":round(float(total_spend),2),
      "ctr_percent":round(float(total_click/total_imp*100),2) if total_imp else None,
      "cpc":round(float(total_spend/total_click),2) if total_click else None,
      "conversions":float(total_conv) if total_conv is not None else None,
      "cpa":round(float(total_spend/total_conv),2) if total_conv else None,
      "revenue":round(float(total_rev),2) if total_rev is not None else None,
      "roas":round(float(total_rev/total_spend),2) if total_rev is not None and total_spend else None}
    return {"summary":result,"data_preview":df.head(100),"column_mapping":{"impressions":impressions,"clicks":clicks,"spend":spend,"conversions":conversions,"revenue":revenue},
      "note":"Metrics are calculated from the uploaded file. Missing conversion or revenue columns are not estimated."}

def generate_campaign_brief(brand,product,industry,location,objective,budget,keywords=None):
    kws=keywords or []
    return {"campaign":brand+" | "+objective,"market":location,"product":product,"industry":industry,"objective":objective,"budget_input":budget,
      "ad_groups":[{"theme":"High-intent solution searches","keyword_seeds":kws[:10],"message_angle":"Problem + solution + proof + CTA"},
                   {"theme":"Industry and use-case searches","keyword_seeds":[industry+" "+product,product+" for "+industry],"message_angle":"Industry-specific operational value"},
                   {"theme":"Competitor and alternative research","keyword_seeds":["alternatives to "+product,product+" comparison"],"message_angle":"Differentiation supported by verifiable evidence"}],
      "creative_angles":["Risk/problem awareness","Operational efficiency","Evidence and proof","Use-case demonstration","Customer outcome (only if substantiated)"],
      "measurement":["Track qualified leads, not only clicks","Configure conversion events before launch","Use consistent UTM parameters","Review search terms and placements","Compare cost per qualified lead and downstream conversion"],
      "warning":"Keyword seeds and creative angles are planning suggestions, not measured search-volume or audience data."}
