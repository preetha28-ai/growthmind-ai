import streamlit as st
import json
from pathlib import Path
from creative_studio import inspect_website, build_campaign_plan, create_poster, create_slideshow_video, pollinations_image, ASSET_DIR


def render_creative_studio():
    st.markdown('<div class="hero"><h1>🎨 Image & Video Studio</h1><p>Turn a website into a brand-aware content plan, campaign visual and short motion-graphic video.</p></div>', unsafe_allow_html=True)
    st.info("Free-first demo mode: local poster and MP4 storyboard generation do not require an AI API. Hosted photorealistic AI image generation is optional and requires your own provider key. The local MP4 is a motion-graphic storyboard, not a generated cinematic video.")
    with st.form("creative_brand_form"):
        url=st.text_input("Brand website",value="https://www.safvr.com/")
        brand=st.text_input("Brand name",value="SAFVR")
        industry=st.text_input("Industry",value="AI safety intelligence and construction technology")
        audience=st.text_input("Target audience",value="Construction CEOs, project directors, EHS and HSE managers in Singapore")
        objective=st.text_input("Campaign objective",value="Increase awareness and qualified demo enquiries")
        submitted=st.form_submit_button("Analyze website & create content plan",type="primary")
    if submitted:
        try:
            with st.spinner("Reading public website content..."):
                facts=inspect_website(url)
                plan=build_campaign_plan(brand,industry,audience,objective,facts)
                st.session_state["creative_facts"]=facts
                st.session_state["creative_plan"]=plan
                st.success("Website page analyzed and initial content plan created.")
        except Exception as e: st.error(f"Website analysis failed: {e}")
    facts=st.session_state.get("creative_facts")
    plan=st.session_state.get("creative_plan")
    if plan:
        st.subheader("1. Brand information extracted")
        st.write("**Page title:**",facts.get("title") or "Not found")
        st.write("**Meta description:**",facts.get("description") or "Not found")
        with st.expander("Extracted headings and source excerpt"):
            st.write(facts.get("headings",[])); st.text(facts.get("text_excerpt","")[:5000])
        st.subheader("2. Draft content calendar")
        st.dataframe(plan["content_calendar"],use_container_width=True,hide_index=True)
        st.caption(plan["verification_note"])
        st.download_button("Download content plan (JSON)",json.dumps(plan,indent=2),file_name="SAFVR_content_plan.json",mime="application/json")
        st.divider(); st.subheader("3. Create campaign image")
        headline=st.text_input("Poster headline",value="See risks earlier. Act with confidence.")
        subline=st.text_input("Supporting message",value="AI-enabled safety intelligence for more informed site operations.")
        if st.button("Create free branded poster"):
            try:
                p=create_poster(brand,headline,subline)
                st.session_state["last_poster"]=str(p)
            except Exception as e: st.error(str(e))
        if st.session_state.get("last_poster"):
            p=Path(st.session_state["last_poster"])
            if p.exists():
                st.image(str(p),caption="Locally designed campaign graphic — not a photorealistic AI-generated image",use_container_width=True)
                st.download_button("Download poster PNG",p.read_bytes(),file_name=p.name,mime="image/png")
        with st.expander("Optional: connect hosted AI image generation"):
            st.warning("Pollinations currently requires a secret key for generation. Check the current model catalogue and account budget before generating; do not assume it is unlimited or free.")
            key=st.text_input("Pollinations secret key (stored only for this session)",type="password",key="pollinations_key")
            prompt=st.text_area("Image prompt",value=f"Premium B2B campaign image for {brand}: realistic modern construction site, workers wearing correct PPE, cinematic natural lighting, AI safety intelligence concept, no text, no invented product UI, no fake logos.")
            if st.button("Generate AI image with Pollinations"):
                try:
                    with st.spinner("Generating image..."):
                        data=pollinations_image(prompt,key)
                        out=ASSET_DIR/"pollinations_generated_image.png"; out.write_bytes(data)
                        st.session_state["pollinations_image"]=str(out)
                except Exception as e: st.error(f"Image generation failed: {e}")
            if st.session_state.get("pollinations_image"):
                p=Path(st.session_state["pollinations_image"])
                if p.exists(): st.image(str(p),use_container_width=True); st.download_button("Download AI image",p.read_bytes(),file_name=p.name,mime="image/png")
        st.divider(); st.subheader("4. Create a short video")
        st.caption("This creates a downloadable MP4 from animated storyboard cards. It is suitable for demonstrating the workflow; it is not text-to-video model output.")
        scenes=[
            {"on_screen":"SAFETY STARTS WITH VISIBILITY","voiceover":"Every site has risks that deserve attention."},
            {"on_screen":"NOTICE WHAT MATTERS","voiceover":"Give teams clearer information to support safety decisions."},
            {"on_screen":"TURN INSIGHT INTO ACTION","voiceover":"Build a more proactive approach to workplace safety."},
            {"on_screen":"SAFVR | SAFETY INTELLIGENCE","voiceover":"Explore how safety intelligence can support your operations."},
        ]
        with st.expander("Edit video storyboard"):
            for i,scene in enumerate(scenes):
                scene["on_screen"]=st.text_input(f"Scene {i+1} on-screen text",scene["on_screen"],key=f"sc_txt_{i}")
                scene["voiceover"]=st.text_input(f"Scene {i+1} voiceover",scene["voiceover"],key=f"sc_vo_{i}")
        if st.button("Render 12-second MP4 storyboard",type="primary"):
            try:
                with st.spinner("Rendering MP4..."):
                    out=create_slideshow_video(brand,scenes,seconds_per_scene=3)
                    st.session_state["last_video"]=str(out)
            except Exception as e: st.error(f"Video export failed: {e}")
        if st.session_state.get("last_video"):
            p=Path(st.session_state["last_video"])
            if p.exists():
                st.video(p.read_bytes())
                st.download_button("Download MP4",p.read_bytes(),file_name=p.name,mime="video/mp4")
