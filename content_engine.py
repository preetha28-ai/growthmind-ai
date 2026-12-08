"""GrowthMind AI - Content planning and drafting (no paid AI API required)."""
import re, json
from datetime import date, timedelta

def _slug(s):
    return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")

def generate_blog(topic,primary_keyword="",audience="B2B decision-makers",industry="Technology",tone="Professional",word_target=1200,brand="Your Brand"):
    topic=topic.strip(); keyword=(primary_keyword or topic).strip()
    if not topic: raise ValueError("Enter a blog topic.")
    sections=[
      ("Introduction",f"Explain why {topic.lower()} matters to {audience.lower()}, establish the reader's problem, and preview the practical value of this guide."),
      (f"What {topic} means",f"Define the subject clearly for readers in the {industry} industry. Explain important terminology and context."),
      ("Why it matters",f"Describe the operational, commercial and customer implications. Use sourced evidence when adding statistics; do not invent figures."),
      ("Key considerations",f"Break the subject into practical factors, decision criteria, risks and implementation considerations."),
      ("How to evaluate solutions",f"Give readers a step-by-step framework, including requirements, evidence to request, integration and measurement."),
      ("Common mistakes to avoid",f"Explain common implementation mistakes and how teams can prevent them."),
      ("Practical checklist",f"Provide an actionable checklist readers can apply to their own organisation."),
      ("Conclusion",f"Summarise the main lessons and offer a relevant next step with {brand}.")
    ]
    title=f"{topic}: A Practical Guide for {audience}"
    meta=f"Explore {topic.lower()}, key considerations, practical steps and evaluation tips for {audience.lower()}. Read the guide from {brand}."
    out=[f"# {title}","",f"**Target audience:** {audience}  ","**Primary keyword:** {keyword}  ","**Tone:** {tone}","","## Introduction",f"{topic} is an important consideration for organisations operating in {industry}. This guide explains the fundamentals, practical considerations and questions teams should ask before choosing an approach. Replace this planning draft with verified company expertise, examples and sources before publication.",""]
    for heading,brief in sections[1:]:
        out += [f"## {heading}",brief,"","### Questions to address","- What does the reader need to understand?","- What evidence or example supports this point?","- What practical action should the reader take?",""]
    out += ["## Frequently asked questions",f"### What is {keyword}?","Provide a concise, accurate definition relevant to the reader's context.",f"### Why is {keyword} important?","Explain the operational or business value with evidence where possible.",f"### How should a business get started?","Start by defining the use case, reviewing requirements, testing a suitable approach and measuring outcomes.",""]
    out += ["## Suggested next step",f"Contact {brand} to discuss how this topic applies to your organisation."]
    schema={"@context":"https://schema.org","@type":"Article","headline":title,"description":meta,"author":{"@type":"Organization","name":brand},"datePublished":date.today().isoformat(),"mainEntityOfPage":{"@type":"WebPage"}}
    return {"title":title,"slug":_slug(title),"meta_title":title[:60],"meta_description":meta[:160],
      "primary_keyword":keyword,"outline":[x[0] for x in sections],
      "content_markdown":"\n".join(out),"schema_jsonld":json.dumps(schema,indent=2),
      "faq":[{"question":f"What is {keyword}?","answer":"Add a precise, source-checked definition."},{"question":f"Why is {keyword} important?","answer":"Explain the business relevance using verified evidence."}],
      "review_required":True,"notice":"This is a structured, locally generated content draft, not a factual AI-written article. Add verified research, original expertise, citations and editorial review before publishing."}

def make_content_calendar(topic,frequency="3 posts per week",weeks=4):
    ideas=["Educational explainer","Common mistakes","Practical checklist","Industry trend analysis","How-to guide","Case study or customer story","FAQ article","Comparison guide","Expert opinion","Product use case","Myth versus fact","Implementation roadmap"]
    rows=[]
    for i in range(max(1,min(int(weeks),12))*3):
        rows.append({"week":i//3+1,"slot":i%3+1,"format":["Blog","LinkedIn post","Short social post"][i%3],"theme":ideas[i%len(ideas)],"topic":f"{topic}: {ideas[i%len(ideas)]}","status":"Idea"})
    return rows

def create_social_derivatives(blog_title,summary,brand="Your Brand"):
    return {"linkedin_post":f"{blog_title}\n\n{summary}\n\nRead the full guide from {brand}.","x_post":f"{blog_title} — practical insights from {brand}.","meta_caption":f"What should businesses know about {blog_title.lower()}?\n\n{summary}\n\nFollow {brand} for more insights.","cta":"Read the guide"}
