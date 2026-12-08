import streamlit as st
import pandas as pd
import json
from io import BytesIO
from pathlib import Path
from datetime import datetime
from seo_engine import audit_website
from competitor_engine import compare_competitors
from content_engine import generate_blog, make_content_calendar, create_social_derivatives
from ads_engine import build_ad_research, analyze_ads_csv, generate_campaign_brief
from ai_assistant import build_context, answer_question

PROJECT_DIR = Path(__file__).parent
WORKFLOW_FILE = PROJECT_DIR / "workflows.json"

def load_workflows():
    if WORKFLOW_FILE.exists():
        try:
            with open(WORKFLOW_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []

def save_workflows(workflows):
    with open(WORKFLOW_FILE, "w", encoding="utf-8") as f:
        json.dump(workflows, f, indent=4, ensure_ascii=False)

st.set_page_config(page_title="GrowthMind AI | SEO Intelligence", page_icon="🚀", layout="wide")
st.markdown("""
<style>
.stApp{background:#f4f7fb}.block-container{padding-top:1.5rem}
[data-testid="stSidebar"]{background:#101828}[data-testid="stSidebar"] *{color:white}
.hero{padding:22px 26px;border-radius:16px;background:linear-gradient(110deg,#101828,#243b63);color:white;margin-bottom:18px}
.hero h1{color:white;margin:0}.hero p{color:#dbe5f5;margin:8px 0 0}
.metric{background:white;border:1px solid #e5eaf2;border-radius:13px;padding:15px;min-height:100px}
.metric small{color:#667085}.metric h2{color:#101828;margin:5px 0}
</style>""",unsafe_allow_html=True)

st.sidebar.title("🚀 GrowthMind AI")
st.sidebar.caption("Marketing Intelligence Platform")
menu=st.sidebar.radio("NAVIGATION",["Dashboard","Marketing Automation","SEO Intelligence","Competitor Analysis","AI Content Studio","Image & Video Studio","Google Ads & Meta Ads","AI Assistant"])
if "seo_result" not in st.session_state: st.session_state.seo_result=None

def metric(label,value,sub=""):
    st.markdown(f'<div class="metric"><small>{label}</small><h2>{value}</h2><small>{sub}</small></div>',unsafe_allow_html=True)

def page_dataframe(pages):
    rows=[]
    for p in pages:
        rows.append({
          "Page URL":p.get("final_url",p.get("url")),"HTTP Status":p.get("status"),
          "SEO Score":p.get("score"),"Title Tag":p.get("title"),"Title Length":p.get("title_length"),
          "Meta Description":p.get("meta_description"),"Description Length":p.get("description_length"),
          "H1 Count":p.get("h1_count"),"H1 Text":p.get("h1"),"H2 Count":p.get("h2_count"),
          "H3 Count":p.get("h3_count"),"H4 Count":p.get("h4_count"),"H5 Count":p.get("h5_count"),
          "H6 Count":p.get("h6_count"),"Heading Hierarchy":p.get("heading_hierarchy"),
          "Word Count":p.get("word_count"),"Images":p.get("image_count"),
          "Missing Alt":p.get("missing_alt_count"),"Canonical":p.get("canonical"),
          "Robots Meta":p.get("robots_meta"),"Noindex":p.get("noindex"),"HTTPS":p.get("https"),
          "Response Time ms":p.get("response_time_ms"),"Internal Links":p.get("internal_links_count"),
          "External Links":p.get("external_links_count"),"Schema Types":p.get("schema_types"),
          "OG Title":p.get("og_title"),"OG Description":p.get("og_description"),
          "Issues":" | ".join(p.get("issues",[])),"Warnings":" | ".join(p.get("warnings",[])),
          "Suggested Title":p.get("suggested_title"),
          "Suggested Meta Description":p.get("suggested_meta_description")})
    return pd.DataFrame(rows)

def excel_report(result):
    buffer=BytesIO()
    with pd.ExcelWriter(buffer,engine="openpyxl") as writer:
        pd.DataFrame([result["summary"]]).to_excel(writer,sheet_name="Overview",index=False)
        page_dataframe(result["pages"]).to_excel(writer,sheet_name="Page Audit",index=False)
        pd.DataFrame(result["issues"]).to_excel(writer,sheet_name="Issues",index=False)
        schema=[]
        for page in result["pages"]:
            for item in page.get("schema_items",[]):
                schema.append({"Page":page.get("final_url",page.get("url")),**item})
        pd.DataFrame(schema).to_excel(writer,sheet_name="Structured Data",index=False)
        pd.DataFrame(result["errors"]).to_excel(writer,sheet_name="Crawl Errors",index=False)
        links=[]
        for page in result["pages"]:
            for link in page.get("internal_links",[]):
                links.append({"Source Page":page.get("final_url",page.get("url")),"Internal Link":link})
        pd.DataFrame(links).to_excel(writer,sheet_name="Internal Links",index=False)
    buffer.seek(0)
    return buffer.getvalue()

if menu=="Dashboard":
    st.markdown('<div class="hero"><h1>🚀 Marketing Intelligence Dashboard</h1><p>Your AI-powered marketing workspace for SEO, campaigns, content and growth.</p></div>',unsafe_allow_html=True)
    result=st.session_state.seo_result
    cols=st.columns(4)
    with cols[0]: metric("Latest SEO Audit","Available" if result else "Not run")
    with cols[1]: metric("Pages Crawled",result["summary"]["pages_crawled"] if result else "—")
    with cols[2]: metric("Average SEO Score",f'{result["summary"]["average_score"]}/100' if result else "—")
    with cols[3]: metric("Critical Findings",result["summary"]["critical_issues"] if result else "—")
    st.subheader("Marketing Modules")
    st.write("⚙️ Marketing Automation  ·  🔍 SEO Intelligence  ·  📊 Competitor Analysis  ·  ✍️ AI Content Studio  ·  📢 Advertising Intelligence")

elif menu=="SEO Intelligence":
    st.markdown('<div class="hero"><h1>🔍 SEO Intelligence & Website Audit</h1><p>On-page SEO, technical SEO, content, structured data and internal-link diagnostics — page by page.</p></div>',unsafe_allow_html=True)
    st.info("This version analyzes publicly accessible HTML pages. Search rankings, backlink data, Google index coverage and field Core Web Vitals are not fabricated; they require connected data sources.")
    with st.form("seo_audit_form"):
        url=st.text_input("Website URL",placeholder="https://example.com")
        limit=st.select_slider("Maximum pages to crawl",options=[10,25,50,100,250,500],value=50)
        run=st.form_submit_button("🚀 Start Full Website Audit",use_container_width=True)
    if run:
        if not url.strip(): st.error("Please enter a website URL.")
        else:
            bar=st.progress(0,text="Starting website crawl...")
            note=st.empty()
            def progress(done,total):
                bar.progress(min(done/max(total,1),1.0),text=f"Pages analyzed: {done} / up to {total}")
                note.caption(f"Successfully analyzed {done} page(s).")
            try:
                with st.spinner("Crawling website and checking SEO signals..."):
                    st.session_state.seo_result=audit_website(url, max_pages=limit, progress_callback=progress)
                bar.progress(1.0,text="Audit completed")
                st.success(f'Audit completed for {st.session_state.seo_result["website"]}.')
            except Exception as e: st.error(f"Audit failed: {e}")

    result=st.session_state.seo_result
    if result:
        s=result["summary"]; pages=result["pages"]; df=page_dataframe(pages)
        st.divider(); st.subheader(f'📊 Audit Overview — {result["website"]}')
        cols=st.columns(5)
        with cols[0]: metric("Average SEO Score",f'{s["average_score"]}/100',"GrowthMind diagnostic")
        with cols[1]: metric("Pages Crawled",s["pages_crawled"],f'{s["html_pages"]} HTML pages')
        with cols[2]: metric("Critical Issues",s["critical_issues"])
        with cols[3]: metric("Warnings",s["warnings"])
        with cols[4]: metric("Crawl Errors",s["crawl_errors"])
        st.progress(min(s["average_score"]/100,1.0))
        tabs=st.tabs(["Executive Summary","Page-by-Page SEO","Technical SEO","Content & Keywords","Schema Markup","Issues & Recommendations","Export"])
        with tabs[0]:
            st.markdown("#### Page score distribution")
            if not df.empty:
                chart=df[["Page URL","SEO Score"]].copy().set_index("Page URL")
                st.bar_chart(chart)
            st.dataframe(pd.DataFrame([{"Finding": "Critical issues","Count":s["critical_issues"]},{"Finding":"Warnings","Count":s["warnings"]},{"Finding":"Crawl errors","Count":s["crawl_errors"]}]),use_container_width=True,hide_index=True)
            st.caption("The score is a transparent heuristic indicator, not a Google score or ranking prediction.")
        with tabs[1]:
            st.markdown("#### Existing metadata and page structure")
            cols=["Page URL","HTTP Status","SEO Score","Title Tag","Title Length","Meta Description","Description Length","H1 Count","H1 Text","H2 Count","H3 Count","Word Count"]
            st.dataframe(df[cols],use_container_width=True,hide_index=True)
            st.markdown("#### Suggested metadata upgrades")
            st.dataframe(df[["Page URL","Title Tag","Suggested Title","Meta Description","Suggested Meta Description"]],use_container_width=True,hide_index=True)
            st.caption("Suggested titles and descriptions are draft recommendations. Review search intent, brand guidelines and target keywords before publishing.")
        with tabs[2]:
            st.markdown("#### Technical SEO signals")
            cols=["Page URL","HTTP Status","HTTPS","Response Time ms","Canonical","Robots Meta","Noindex","Missing Alt","Internal Links","External Links"]
            st.dataframe(df[cols],use_container_width=True,hide_index=True)
            tech=[]
            for p in pages:
                tech.append({"Page":p.get("final_url",p.get("url")),"Viewport present":bool(p.get("viewport")),
                  "HTML language":p.get("html_lang") or "Missing","Canonical present":bool(p.get("canonical")),
                  "Noindex":p.get("noindex"),"Open Graph complete":bool(p.get("og_title") and p.get("og_description")),
                  "Open Graph image":bool(p.get("og_image"))})
            st.dataframe(pd.DataFrame(tech),use_container_width=True,hide_index=True)
        with tabs[3]:
            st.markdown("#### Content depth and keyword candidates")
            st.dataframe(df[["Page URL","Word Count","H1 Text","H2 Count","H3 Count","H4 Count","H5 Count","H6 Count"]],use_container_width=True,hide_index=True)
            for p in pages:
                with st.expander(f'Keyword candidates — {p.get("final_url",p.get("url"))}'):
                    st.dataframe(pd.DataFrame(p.get("keywords",[])),use_container_width=True,hide_index=True)
            st.caption("Keyword candidates are extracted from visible text only. Search volume, ranking position and keyword difficulty require an SEO data provider.")
        with tabs[4]:
            schema=[]
            for p in pages:
                for item in p.get("schema_items",[]):
                    schema.append({"Page":p.get("final_url",p.get("url")),"Schema Type":item["type"],"Name":item["name"],"JSON Parsed":item["valid_json"]})
            if schema: st.dataframe(pd.DataFrame(schema),use_container_width=True,hide_index=True)
            else: st.warning("No JSON-LD structured data detected on the crawled pages.")
            for p in pages:
                if p.get("schema_json_errors"):
                    st.error(f'{p.get("url")}: {p["schema_json_errors"]}')
            st.caption("This checks JSON-LD presence and JSON parsing. It is not a full Schema.org or Google Rich Results validation.")
        with tabs[5]:
            issue_df=pd.DataFrame(result["issues"])
            if not issue_df.empty: st.dataframe(issue_df,use_container_width=True,hide_index=True)
            else: st.success("No findings were detected by the current checks.")
            for p in pages:
                if p.get("recommendations"):
                    with st.expander(f'Recommendations — {p.get("final_url",p.get("url"))}'):
                        for rec in p["recommendations"]: st.write("• "+rec)
        with tabs[6]:
            st.download_button("⬇️ Download Full Excel SEO Report",data=excel_report(result),file_name="growthmind_full_seo_audit.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
            st.download_button("⬇️ Download JSON Data",data=json.dumps(result,indent=2,ensure_ascii=False),file_name="growthmind_seo_audit.json",mime="application/json",use_container_width=True)
            st.download_button("⬇️ Download Page Audit CSV",data=df.to_csv(index=False).encode("utf-8-sig"),file_name="growthmind_page_audit.csv",mime="text/csv",use_container_width=True)
            st.markdown("#### Audit scope and limitations")
            for item in result["limitations"]: st.write("• "+item)
            if result["errors"]: st.dataframe(pd.DataFrame(result["errors"]),use_container_width=True,hide_index=True)

elif menu=="Marketing Automation":
    st.title("⚙️ Marketing Automation Center")
    st.write("Design and manage your marketing workflows.")
    workflows = load_workflows()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Workflows", len(workflows))
    c2.metric("Active Workflows", sum(1 for w in workflows if w.get("status") == "Active"))
    c3.metric("Automation Engine", "Not Connected")
    templates = {
        "Lead Follow-up Automation": {"trigger":"New lead received","actions":["Save lead to CRM","Send welcome email","Notify sales team"]},
        "Social Media Content Automation": {"trigger":"Scheduled publishing time","actions":["Generate social media caption","Prepare content for review","Publish approved post"]},
        "SEO Monitoring Automation": {"trigger":"Weekly schedule","actions":["Check website status","Collect SEO data","Generate SEO report","Send report by email"]},
        "Marketing Report Automation": {"trigger":"Daily schedule","actions":["Collect marketing data","Analyze campaign performance","Generate performance report","Send report by email"]}
    }
    triggers=["New lead received","New form submission","Scheduled publishing time","Daily schedule","Weekly schedule","New website update","Manual trigger"]
    actions=["Save lead to CRM","Send welcome email","Notify sales team","Generate social media caption","Prepare content for review","Publish approved post","Check website status","Collect SEO data","Generate SEO report","Collect marketing data","Analyze campaign performance","Generate performance report","Send report by email"]
    with st.form("workflow_form"):
        name=st.text_input("Workflow Name",placeholder="Example: Daily Lead Generation")
        template=st.selectbox("Choose Automation Template",list(templates.keys()))
        trigger=st.selectbox("Choose Trigger",triggers,index=triggers.index(templates[template]["trigger"]))
        selected=st.multiselect("Select Workflow Actions",actions,default=templates[template]["actions"])
        description=st.text_area("Workflow Description")
        submitted=st.form_submit_button("💾 Save Workflow",use_container_width=True)
        if submitted:
            if not name.strip(): st.error("Please enter a workflow name.")
            elif not selected: st.error("Please select at least one action.")
            else:
                workflows.append({"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"name":name.strip(),"template":template,"trigger":trigger,"actions":selected,"description":description,"status":"Draft","created_at":datetime.now().isoformat()})
                save_workflows(workflows)
                st.success("Workflow saved successfully!")
                st.rerun()
    st.divider()
    st.subheader("Your Saved Workflows")
    workflows=load_workflows()
    if workflows:
        for workflow in reversed(workflows):
            with st.expander(f'⚙️ {workflow.get("name","Unnamed")} — {workflow.get("status","Draft")}'):
                st.write("**Template:**",workflow.get("template",""))
                st.write("**Trigger:**",workflow.get("trigger",""))
                st.write("**Actions:**")
                for action in workflow.get("actions",[]): st.write("•",action)
                st.write("**Description:**",workflow.get("description",""))
                st.caption("Created: "+workflow.get("created_at",""))
                st.info("This workflow is saved as a draft. Connect an automation engine such as n8n to enable execution.")
        st.download_button("⬇️ Export Workflow Configurations",data=json.dumps(workflows,indent=4),file_name="growthmind_workflows.json",mime="application/json")
    else:
        st.info("No workflows created yet. Create your first workflow above.")

elif menu=="Competitor Analysis":
    st.markdown('<div class="hero"><h1>📊 Competitor Intelligence</h1><p>Compare public website content and on-page SEO signals with your competitors.</p></div>',unsafe_allow_html=True)
    st.info("This is a public-site crawl comparison. Keyword themes are extracted from visible page text; rankings, search volume, backlinks and traffic are not available without external data sources.")
    with st.form("competitor_form"):
        own_url=st.text_input("Your website URL",value="https://www.safvr.com/")
        competitor_urls=st.text_area("Competitor website URLs (one per line)",placeholder="https://competitor-one.com\nhttps://competitor-two.com")
        max_pages=st.select_slider("Maximum pages per website",options=[5,10,15,25],value=10)
        submitted=st.form_submit_button("🔎 Compare websites",type="primary",use_container_width=True)
    if submitted:
        urls=[u.strip() for u in competitor_urls.splitlines() if u.strip()]
        if not own_url.strip() or not urls:
            st.error("Enter your website and at least one competitor URL.")
        else:
            try:
                with st.spinner("Crawling public websites. This may take a few minutes..."):
                    st.session_state["competitor_result"]=compare_competitors(own_url,urls,max_pages=max_pages)
                st.success("Competitor comparison completed.")
            except Exception as e:
                st.error(f"Comparison failed: {e}")
    comp=st.session_state.get("competitor_result")
    if comp:
        st.subheader("Website comparison")
        st.dataframe(pd.DataFrame(comp["comparison"]),use_container_width=True,hide_index=True)
        st.subheader("Content keyword-theme opportunities")
        if comp["keyword_gaps"]:
            st.write(", ".join(comp["keyword_gaps"][:60]))
        else:
            st.info("No keyword-theme gaps were detected in this limited crawl.")
        st.caption(comp["keyword_evidence"])
        st.subheader("Recommendations")
        if comp["recommendations"]:
            st.dataframe(pd.DataFrame(comp["recommendations"]),use_container_width=True,hide_index=True)
        for limitation in comp["limitations"]: st.caption("• "+limitation)
        st.download_button("⬇️ Download competitor report (JSON)",json.dumps(comp,indent=2,ensure_ascii=False),file_name="growthmind_competitor_report.json",mime="application/json")

elif menu=="AI Content Studio":
    st.markdown('<div class="hero"><h1>✍️ AI Content Studio</h1><p>Create structured blog drafts, social content and editorial calendars.</p></div>',unsafe_allow_html=True)
    st.warning("Free-first draft mode: this module creates structured content templates locally. It is not connected to a generative AI model. Verify facts, statistics, product claims and sources before publishing.")
    tab_blog,tab_calendar=st.tabs(["Blog & Social Drafts","Content Calendar"])
    with tab_blog:
        with st.form("content_blog_form"):
            brand=st.text_input("Brand",value="SAFVR")
            industry=st.text_input("Industry",value="Construction safety technology")
            topic=st.text_input("Blog topic",value="AI-powered construction site safety")
            keyword=st.text_input("Primary keyword",value="AI construction safety")
            audience=st.text_input("Target audience",value="Construction CEOs, project directors and EHS managers")
            tone=st.selectbox("Tone",["Professional","Educational","Thought leadership","Conversational"])
            make=st.form_submit_button("Generate blog draft",type="primary",use_container_width=True)
        if make:
            try:
                st.session_state["content_draft"]=generate_blog(topic,keyword,audience,industry,tone,1200,brand)
                st.success("Structured blog draft created.")
            except Exception as e: st.error(f"Could not create draft: {e}")
        draft=st.session_state.get("content_draft")
        if draft:
            st.subheader(draft["title"])
            st.caption(draft["notice"])
            st.text_input("SEO title",value=draft["meta_title"])
            st.text_area("Meta description",value=draft["meta_description"],height=80)
            st.markdown(draft["content_markdown"])
            st.download_button("⬇️ Download blog draft (Markdown)",draft["content_markdown"],file_name=draft["slug"]+".md",mime="text/markdown")
            st.download_button("⬇️ Download Article schema (JSON)",draft["schema_jsonld"],file_name=draft["slug"]+"_schema.json",mime="application/json")
            summary=st.text_area("Short summary for social posts",value="A practical overview of the key considerations, evaluation questions and implementation steps.")
            if st.button("Create social post versions"):
                st.session_state["social_drafts"]=create_social_derivatives(draft["title"],summary,brand)
            for channel,copy in st.session_state.get("social_drafts",{}).items():
                st.text_area(channel.replace("_"," ").title(),value=copy,height=120)
    with tab_calendar:
        with st.form("content_calendar_form"):
            cal_topic=st.text_input("Campaign / content theme",value="Construction safety intelligence")
            weeks=st.slider("Calendar duration (weeks)",1,8,4)
            cal_submit=st.form_submit_button("Build content calendar",use_container_width=True)
        if cal_submit:
            st.session_state["content_calendar"]=make_content_calendar(cal_topic,weeks=weeks)
        calendar=st.session_state.get("content_calendar")
        if calendar:
            cal_df=pd.DataFrame(calendar)
            st.dataframe(cal_df,use_container_width=True,hide_index=True)
            st.download_button("⬇️ Download content calendar (CSV)",cal_df.to_csv(index=False).encode("utf-8-sig"),file_name="growthmind_content_calendar.csv",mime="text/csv")


elif menu=="Image & Video Studio":
    from creative_studio_ui import render_creative_studio
    render_creative_studio()
elif menu=="Google Ads & Meta Ads":
    st.markdown('<div class="hero"><h1>📢 Advertising Intelligence</h1><p>Research public ad examples, create campaign briefs and analyze exported campaign performance.</p></div>',unsafe_allow_html=True)
    st.info("This module does not connect to private Meta or Google Ads accounts. Upload an authorized CSV export for calculations, or open public ad-library research links.")
    research_tab,brief_tab,analysis_tab=st.tabs(["Ad Library Research","Campaign Planner","Performance CSV Analysis"])
    with research_tab:
        with st.form("ad_research_form"):
            brand=st.text_input("Brand",value="SAFVR")
            industry=st.text_input("Industry",value="Construction safety technology")
            location=st.text_input("Target market",value="Singapore")
            terms=st.text_input("Additional research keywords",value="AI safety, construction site safety, EHS software")
            competitors=st.text_input("Competitors (comma separated)",value="viAct, Intenseye, Protex AI")
            go=st.form_submit_button("Create public research links",use_container_width=True)
        if go:
            result=build_ad_research(brand,industry,location,[x.strip() for x in terms.split(",") if x.strip()],[x.strip() for x in competitors.split(",") if x.strip()])
            st.session_state["ad_research"]=result
        research=st.session_state.get("ad_research")
        if research:
            st.subheader("Meta Ad Library")
            for item in research["meta_ad_library"]: st.markdown(f"- [{item['search_term']}]({item['url']})")
            st.subheader("Google Ads Transparency Center")
            for item in research["google_ads_transparency"]: st.markdown(f"- [{item['search_term']}]({item['url']})")
            st.subheader("Manual review checklist")
            for item in research["research_checklist"]: st.write("• "+item)
            for item in research["limits"]: st.caption("• "+item)
    with brief_tab:
        with st.form("campaign_brief_form"):
            b_brand=st.text_input("Brand name",value="SAFVR",key="brief_brand")
            product=st.text_input("Product / solution",value="AI safety intelligence",key="brief_product")
            b_industry=st.text_input("Industry",value="Construction",key="brief_industry")
            market=st.text_input("Location",value="Singapore",key="brief_market")
            objective=st.selectbox("Campaign objective",["Qualified demo leads","Brand awareness","Website traffic","Lead nurturing"])
            budget=st.text_input("Budget (optional)",value="To be confirmed")
            kws=st.text_input("Keyword themes",value="AI construction safety, site risk detection, EHS technology")
            build=st.form_submit_button("Build campaign brief",type="primary",use_container_width=True)
        if build:
            st.session_state["campaign_brief"]=generate_campaign_brief(b_brand,product,b_industry,market,objective,budget,[x.strip() for x in kws.split(",") if x.strip()])
        brief=st.session_state.get("campaign_brief")
        if brief:
            st.json(brief)
            st.download_button("⬇️ Download campaign brief (JSON)",json.dumps(brief,indent=2),file_name="growthmind_campaign_brief.json",mime="application/json")
    with analysis_tab:
        st.write("Upload a CSV export containing at least **impressions**, **clicks** and **spend** columns. Optional columns: conversions and revenue.")
        uploaded=st.file_uploader("Upload campaign CSV",type=["csv"],key="ads_csv")
        if uploaded is not None:
            try:
                report=analyze_ads_csv(uploaded)
                st.session_state["ads_report"]=report
                st.success(f"Analyzed {report['summary']['rows_analyzed']} rows.")
            except Exception as e: st.error(f"CSV analysis failed: {e}")
        report=st.session_state.get("ads_report")
        if report:
            st.subheader("Calculated performance")
            cols=st.columns(4)
            summary=report["summary"]
            for col,(label,key) in zip(cols,[("Impressions","impressions"),("Clicks","clicks"),("CTR","ctr_percent"),("CPC","cpc")]):
                col.metric(label,summary.get(key) if summary.get(key) is not None else "—")
            st.json(summary)
            st.dataframe(report["data_preview"],use_container_width=True,hide_index=True)
            st.caption(report["note"])

elif menu=="AI Assistant":
    st.markdown('<div class="hero"><h1>🤖 AI Marketing Assistant</h1><p>Ask questions about reports and drafts generated in this GrowthMind session.</p></div>',unsafe_allow_html=True)
    st.warning("This is a local rule-based assistant, not a connected Claude or GPT model. It summarizes data currently loaded in this browser session.")
    question=st.text_area("Ask GrowthMind",placeholder="What are the top SEO issues? What content gaps did we find?",height=100)
    if st.button("Get answer",type="primary"):
        context=build_context(st.session_state.get("seo_result"),st.session_state.get("competitor_result"),st.session_state.get("content_draft"),st.session_state.get("ads_report"))
        st.session_state["assistant_answer"]=answer_question(question,context)
    if st.session_state.get("assistant_answer"):
        st.markdown(st.session_state["assistant_answer"])
