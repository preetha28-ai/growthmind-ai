# GrowthMind AI - Phase 1 crawler module

This package adds a reusable website crawler module. It does not replace your existing `app.py`.

## Files
- `seo_crawler.py`: crawler and basic deterministic issue detection.
- `phase1_requirements.txt`: Python dependencies.

## Install
Activate your existing virtual environment, then run:
`pip install -r phase1_requirements.txt`

## Integration
Copy `seo_crawler.py` into the same `GROWTHMIND_AI` folder as `app.py`.
The next step is to connect it to the existing Streamlit SEO Intelligence page, preserving the other modules and workflow data.

## Important
- The crawler is configured with a default cap of 500 pages and depth 10.
- It respects robots.txt by default.
- It uses public pages and does not bypass logins, paywalls, CAPTCHAs or access controls.
- Its checks are deterministic crawl findings, not Google ranking signals.
- JavaScript-rendered content, Core Web Vitals field data, search volumes and ranking positions are not fully measured by this first crawler.
