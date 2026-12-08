"""
GrowthMind AI - Phase 1 Website Crawler
Free/local Python crawler. No AI API key required.

Features:
- Discovers URLs from robots.txt sitemap declarations and sitemap.xml
- Crawls internal links on the same host
- Respects robots.txt when enabled
- Captures page status, redirects, title, meta description, headings,
  canonical, robots directives, word count, images, links, Open Graph,
  Twitter cards, hreflang and JSON-LD schema blocks
"""

from __future__ import annotations

import re
import time
import json
import gzip
import logging
from collections import deque
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, urldefrag, urlunparse
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import requests
import pandas as pd
from bs4 import BeautifulSoup


DEFAULT_USER_AGENT = "GrowthMindAI-Bot/1.0 (+local SEO audit; respectful crawler)"
SKIP_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico",
    ".pdf", ".zip", ".rar", ".7z", ".mp3", ".mp4", ".mov",
    ".avi", ".css", ".js", ".woff", ".woff2", ".ttf", ".eot",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"
}


def normalize_url(url: str) -> str:
    """Normalize a URL for deduplication while preserving meaningful query strings."""
    url = urldefrag(url.strip())[0]
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    # Collapse repeated slashes in the path, but do not alter query parameters.
    path = re.sub(r"/{2,}", "/", path)
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def is_html_candidate(url: str) -> bool:
    path = urlparse(url).path.lower()
    return not any(path.endswith(ext) for ext in SKIP_EXTENSIONS)


def same_site(url: str, root_host: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    root = root_host.lower()
    return host == root or host.endswith("." + root)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def extract_sitemap_locations(xml_text: str) -> tuple[list[str], list[str]]:
    """Return (page URLs, child sitemap URLs) from sitemap XML."""
    pages, child_maps = [], []
    try:
        root = ElementTree.fromstring(xml_text)
        root_name = _local_name(root.tag)
        for element in root.iter():
            name = _local_name(element.tag)
            if name == "loc" and element.text:
                loc = element.text.strip()
                if root_name == "sitemapindex":
                    child_maps.append(loc)
                elif root_name == "urlset":
                    pages.append(loc)
    except ElementTree.ParseError:
        pass
    return pages, child_maps


class WebsiteCrawler:
    def __init__(
        self,
        start_url: str,
        max_pages: int = 500,
        max_depth: int = 10,
        delay_seconds: float = 0.25,
        timeout_seconds: int = 20,
        respect_robots: bool = True,
        user_agent: str = DEFAULT_USER_AGENT,
    ):
        normalized = normalize_url(start_url)
        if not normalized:
            raise ValueError("Enter a valid website URL beginning with http:// or https://")

        self.start_url = normalized
        self.root_host = urlparse(normalized).hostname or ""
        self.max_pages = max(1, int(max_pages))
        self.max_depth = max(0, int(max_depth))
        self.delay_seconds = max(0.0, float(delay_seconds))
        self.timeout_seconds = max(5, int(timeout_seconds))
        self.respect_robots = respect_robots
        self.user_agent = user_agent

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        self.robot_parser = None
        self.robots_url = urljoin(self.start_url, "/robots.txt")
        self.robots_status = "Not checked"
        self.sitemap_urls = []
        self.errors = []

    def _load_robots(self):
        parser = RobotFileParser()
        parser.set_url(self.robots_url)
        try:
            response = self.session.get(self.robots_url, timeout=self.timeout_seconds)
            self.robots_status = f"HTTP {response.status_code}"
            if response.status_code == 200:
                parser.parse(response.text.splitlines())
                self.robot_parser = parser
            else:
                self.robot_parser = None
        except requests.RequestException as exc:
            self.robots_status = f"Unavailable: {exc.__class__.__name__}"
            self.robot_parser = None

    def _allowed_by_robots(self, url: str) -> bool:
        if not self.respect_robots or self.robot_parser is None:
            return True
        try:
            return self.robot_parser.can_fetch(self.user_agent, url)
        except Exception:
            return True

    def _fetch_sitemaps(self) -> list[str]:
        candidates = [urljoin(self.start_url, "/sitemap.xml")]
        # Also read Sitemap: declarations in robots.txt.
        try:
            robots_response = self.session.get(self.robots_url, timeout=self.timeout_seconds)
            if robots_response.status_code == 200:
                for line in robots_response.text.splitlines():
                    if line.lower().startswith("sitemap:"):
                        candidates.append(line.split(":", 1)[1].strip())
        except requests.RequestException:
            pass

        discovered_pages = []
        seen_maps = set()
        queue = deque(candidates)

        while queue and len(seen_maps) < 20:
            sitemap_url = normalize_url(queue.popleft())
            if not sitemap_url or sitemap_url in seen_maps:
                continue
            seen_maps.add(sitemap_url)
            try:
                response = self.session.get(sitemap_url, timeout=self.timeout_seconds)
                if response.status_code != 200:
                    continue
                content = response.content
                if sitemap_url.endswith(".gz"):
                    try:
                        content = gzip.decompress(content)
                    except OSError:
                        continue
                xml_text = content.decode(response.encoding or "utf-8", errors="replace")
                pages, child_maps = extract_sitemap_locations(xml_text)
                discovered_pages.extend(pages)
                for child in child_maps:
                    if child not in seen_maps:
                        queue.append(child)
            except requests.RequestException as exc:
                self.errors.append({"url": sitemap_url, "error": str(exc)})

        cleaned = []
        for item in discovered_pages:
            url = normalize_url(urljoin(self.start_url, item))
            if url and same_site(url, self.root_host) and is_html_candidate(url):
                cleaned.append(url)

        self.sitemap_urls = list(dict.fromkeys(cleaned))
        return self.sitemap_urls

    @staticmethod
    def _meta_content(soup: BeautifulSoup, *, name=None, prop=None):
        tag = None
        if name:
            tag = soup.find("meta", attrs={"name": re.compile(rf"^{re.escape(name)}$", re.I)})
        if prop:
            tag = soup.find("meta", attrs={"property": re.compile(rf"^{re.escape(prop)}$", re.I)})
        return (tag.get("content", "").strip() if tag else "")

    @staticmethod
    def _visible_text(soup: BeautifulSoup) -> str:
        for node in soup(["script", "style", "noscript", "svg", "template"]):
            node.decompose()
        return re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()

    def _analyse_page(self, requested_url: str, response: requests.Response, depth: int):
        content_type = response.headers.get("Content-Type", "")
        record = {
            "url": requested_url,
            "final_url": response.url,
            "http_status": response.status_code,
            "content_type": content_type,
            "response_time_seconds": round(response.elapsed.total_seconds(), 3),
            "redirect_count": max(0, len(response.history)),
            "depth": depth,
            "title": "",
            "title_length": 0,
            "meta_description": "",
            "meta_description_length": 0,
            "meta_robots": "",
            "x_robots_tag": response.headers.get("X-Robots-Tag", ""),
            "canonical": "",
            "canonical_count": 0,
            "h1_count": 0,
            "h1_text": "",
            "h2_count": 0,
            "h2_text": "",
            "h3_count": 0,
            "h3_text": "",
            "h4_count": 0,
            "h4_text": "",
            "h5_count": 0,
            "h5_text": "",
            "h6_count": 0,
            "h6_text": "",
            "word_count": 0,
            "image_count": 0,
            "images_missing_alt": 0,
            "internal_links": 0,
            "external_links": 0,
            "og_title": "",
            "og_description": "",
            "og_image": "",
            "twitter_card": "",
            "viewport": "",
            "hreflang_count": 0,
            "schema_types": "",
            "schema_blocks_count": 0,
            "schema_jsonld": "",
            "crawl_error": "",
        }

        links_to_visit = []
        if "html" not in content_type.lower():
            return record, links_to_visit

        soup = BeautifulSoup(response.text, "lxml")

        title_tag = soup.find("title")
        record["title"] = title_tag.get_text(" ", strip=True) if title_tag else ""
        record["title_length"] = len(record["title"])

        description = self._meta_content(soup, name="description")
        record["meta_description"] = description
        record["meta_description_length"] = len(description)
        record["meta_robots"] = self._meta_content(soup, name="robots")
        record["canonical_count"] = len(soup.find_all("link", rel=lambda value: value and "canonical" in value))
        canonical = soup.find("link", rel=lambda value: value and "canonical" in value)
        record["canonical"] = canonical.get("href", "").strip() if canonical else ""

        for level in range(1, 7):
            headings = [h.get_text(" ", strip=True) for h in soup.find_all(f"h{level}")]
            record[f"h{level}_count"] = len(headings)
            record[f"h{level}_text"] = " | ".join(headings)

        # Work on a copy so removing non-visible nodes does not affect link extraction.
        text_soup = BeautifulSoup(response.text, "lxml")
        visible_text = self._visible_text(text_soup)
        record["word_count"] = len(re.findall(r"\b[\w'-]+\b", visible_text, flags=re.UNICODE))

        images = soup.find_all("img")
        record["image_count"] = len(images)
        record["images_missing_alt"] = sum(
            1 for img in images if not img.has_attr("alt") or not str(img.get("alt", "")).strip()
        )

        root = urlparse(self.start_url)
        for anchor in soup.find_all("a", href=True):
            absolute = normalize_url(urljoin(response.url, anchor["href"]))
            if not absolute:
                continue
            if same_site(absolute, self.root_host):
                record["internal_links"] += 1
                if is_html_candidate(absolute):
                    links_to_visit.append(absolute)
            else:
                record["external_links"] += 1

        record["og_title"] = self._meta_content(soup, prop="og:title")
        record["og_description"] = self._meta_content(soup, prop="og:description")
        record["og_image"] = self._meta_content(soup, prop="og:image")
        record["twitter_card"] = self._meta_content(soup, name="twitter:card")
        record["viewport"] = self._meta_content(soup, name="viewport")
        hreflangs = soup.find_all("link", rel=lambda value: value and "alternate" in value, hreflang=True)
        record["hreflang_count"] = len(hreflangs)

        schema_types = []
        schema_blocks = []
        for script in soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)}):
            raw = script.string or script.get_text()
            if not raw.strip():
                continue
            schema_blocks.append(raw.strip())
            try:
                parsed = json.loads(raw)
                objects = parsed if isinstance(parsed, list) else [parsed]
                for obj in objects:
                    if isinstance(obj, dict):
                        typ = obj.get("@type")
                        if isinstance(typ, list):
                            schema_types.extend(str(x) for x in typ)
                        elif typ:
                            schema_types.append(str(typ))
                        graph = obj.get("@graph", [])
                        if isinstance(graph, list):
                            for graph_obj in graph:
                                if isinstance(graph_obj, dict) and graph_obj.get("@type"):
                                    gt = graph_obj["@type"]
                                    schema_types.extend(gt if isinstance(gt, list) else [str(gt)])
            except (json.JSONDecodeError, TypeError):
                schema_types.append("INVALID_JSON_LD")

        record["schema_types"] = ", ".join(sorted(set(schema_types)))
        record["schema_blocks_count"] = len(schema_blocks)
        record["schema_jsonld"] = "\n\n".join(schema_blocks)

        return record, links_to_visit

    def crawl(self, progress_callback=None) -> dict:
        started = time.time()
        self._load_robots()
        sitemap_urls = self._fetch_sitemaps()

        queue = deque()
        queue.append((self.start_url, 0))
        for url in sitemap_urls:
            queue.append((url, 0))

        visited = set()
        records = []
        while queue and len(records) < self.max_pages:
            current_url, depth = queue.popleft()
            current_url = normalize_url(current_url)
            if not current_url or current_url in visited:
                continue
            if not same_site(current_url, self.root_host) or not is_html_candidate(current_url):
                continue
            visited.add(current_url)

            if depth > self.max_depth:
                continue
            if not self._allowed_by_robots(current_url):
                self.errors.append({"url": current_url, "error": "Blocked by robots.txt"})
                continue

            try:
                response = self.session.get(
                    current_url,
                    timeout=self.timeout_seconds,
                    allow_redirects=True,
                )
                record, found_links = self._analyse_page(current_url, response, depth)
                records.append(record)

                if response.status_code >= 400:
                    self.errors.append({"url": current_url, "error": f"HTTP {response.status_code}"})

                if depth < self.max_depth:
                    for link in found_links:
                        if link not in visited:
                            queue.append((link, depth + 1))

            except requests.RequestException as exc:
                self.errors.append({"url": current_url, "error": str(exc)})
                records.append({
                    "url": current_url,
                    "final_url": "",
                    "http_status": 0,
                    "crawl_error": str(exc),
                    "depth": depth,
                })

            if progress_callback:
                progress_callback(len(records), self.max_pages, current_url)
            if self.delay_seconds:
                time.sleep(self.delay_seconds)

        df = pd.DataFrame(records)
        if not df.empty:
            df = df.drop_duplicates(subset=["url"], keep="first")

        summary = {
            "start_url": self.start_url,
            "root_host": self.root_host,
            "pages_crawled": int(len(df)),
            "sitemap_urls_found": int(len(sitemap_urls)),
            "robots_status": self.robots_status,
            "crawl_errors": int(len(self.errors)),
            "duration_seconds": round(time.time() - started, 2),
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "max_pages_setting": self.max_pages,
            "max_depth_setting": self.max_depth,
            "respect_robots": self.respect_robots,
        }
        return {
            "summary": summary,
            "pages": df,
            "errors": pd.DataFrame(self.errors),
            "sitemap_urls": sitemap_urls,
        }


def build_issue_table(pages: pd.DataFrame) -> pd.DataFrame:
    """Create deterministic page-level SEO findings (not a Google ranking score)."""
    issues = []
    if pages is None or pages.empty:
        return pd.DataFrame(columns=["url", "priority", "issue", "details", "recommendation"])

    for _, row in pages.iterrows():
        url = row.get("url", "")
        status = row.get("http_status", 0)
        if pd.notna(status) and status >= 400:
            issues.append([url, "Critical", "HTTP error", f"Page returned HTTP {status}.", "Fix the URL, server response or redirect destination."])
        if not str(row.get("title", "")).strip():
            issues.append([url, "High", "Missing title tag", "No HTML title was detected.", "Write a unique, descriptive title that reflects this page's primary topic."])
        elif int(row.get("title_length", 0) or 0) > 60:
            issues.append([url, "Medium", "Long title tag", f"Title contains {row.get('title_length')} characters.", "Review the title for clarity and avoid unnecessary wording."])
        if not str(row.get("meta_description", "")).strip():
            issues.append([url, "High", "Missing meta description", "No meta description was detected.", "Write a unique, useful summary that accurately describes this page."])
        if int(row.get("h1_count", 0) or 0) == 0:
            issues.append([url, "High", "Missing H1", "No H1 heading was detected.", "Add one clear primary heading describing the page's main subject."])
        elif int(row.get("h1_count", 0) or 0) > 1:
            issues.append([url, "Medium", "Multiple H1 headings", f"{row.get('h1_count')} H1 headings were detected.", "Review the heading hierarchy and ensure the page has one clear primary heading where appropriate."])
        if int(row.get("word_count", 0) or 0) < 150:
            issues.append([url, "Medium", "Low visible text volume", f"Approximately {row.get('word_count')} visible words were detected.", "Check whether the page provides enough useful information for its purpose; do not add filler text."])
        if int(row.get("images_missing_alt", 0) or 0) > 0:
            issues.append([url, "Medium", "Images missing alt text", f"{row.get('images_missing_alt')} of {row.get('image_count')} images have missing or empty alt attributes.", "Add concise descriptive alt text to meaningful images; use empty alt for decorative images."])
        if not str(row.get("canonical", "")).strip():
            issues.append([url, "Medium", "Missing canonical", "No canonical link element was detected.", "Review whether this page needs a self-referencing canonical URL, especially if duplicate URL variants exist."])
        if not str(row.get("viewport", "")).strip():
            issues.append([url, "Medium", "Missing viewport metadata", "No viewport meta tag was detected.", "Add a responsive viewport declaration and test the page on mobile."])
        if not str(row.get("schema_types", "")).strip():
            issues.append([url, "Low", "No JSON-LD schema detected", "No JSON-LD @type was extracted.", "Assess whether relevant structured data such as Organization, WebSite, BreadcrumbList or Article applies."])

    return pd.DataFrame(issues, columns=["url", "priority", "issue", "details", "recommendation"])
