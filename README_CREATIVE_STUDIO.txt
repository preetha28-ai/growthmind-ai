GrowthMind AI - Free-first Image & Video Studio

FILES
- app.py: updated Streamlit app with a new Image & Video Studio sidebar section
- creative_studio.py: website extraction, campaign-plan builder, local poster and MP4 generation, optional Pollinations image adapter
- creative_studio_ui.py: Streamlit interface for the new studio
- requirements_creative_studio.txt: additional packages

INSTALL
1. Back up your existing GROWTHMIND_AI folder.
2. Copy app.py into the project folder and replace the existing app.py.
3. Copy creative_studio.py and creative_studio_ui.py into the same folder as app.py.
4. In the VS Code terminal, run:
   python -m pip install -r requirements_creative_studio.txt
5. Run:
   python -m streamlit run app.py
6. Open Image & Video Studio from the sidebar.

IMPORTANT
- Local poster generation is a designed graphic, not a generative AI image.
- Local MP4 generation creates animated storyboard cards, not photorealistic text-to-video.
- Optional Pollinations hosted image generation requires a secret key. Current documentation says generation requests require authentication; don't assume the service is unlimited/free. Check model pricing and key budget before use.
- The module only inspects the submitted website's publicly accessible homepage. It does not claim to verify all company facts. Verify claims, statistics, certifications and customer logos before publishing.
- The app does not call Claude or use a Claude API key.
