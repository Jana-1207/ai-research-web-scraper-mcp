"""
Static web scraper using Requests and BeautifulSoup.
"""
import re
import time
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup, Tag, NavigableString
import sys
sys.path.insert(0, 'd:\\mcpserver')
from antigravity.user_agents import get_random_user_agent
from antigravity.throttle import random_delay, get_rate_limiter
from antigravity.robots_validator import is_allowed


HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
HEADING_LEVEL = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


@dataclass
class ImageData:
    """Extracted image."""
    src: str = ""
    alt: str = ""
    caption: str = ""


@dataclass
class TableData:
    """Extracted table."""
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


@dataclass
class StructuredSection:
    """A section of a page grouped by heading."""
    heading: str = ""
    level: int = 0
    content: str = ""
    images: list[ImageData] = field(default_factory=list)
    tables: list[TableData] = field(default_factory=list)
    lists: list[list[str]] = field(default_factory=list)


@dataclass
class PageMeta:
    """Meta-info from <head>."""
    description: str = ""
    keywords: list[str] = field(default_factory=list)
    author: str = ""
    og_image: str = ""
    canonical_url: str = ""
    language: str = ""


@dataclass
class ScrapedContent:
    """Data class for scraped content."""
    title: str = ""
    text: str = ""
    links: list[str] = field(default_factory=list)
    sections: list[StructuredSection] = field(default_factory=list)
    table_of_contents: list[dict] = field(default_factory=list)
    meta: Optional[PageMeta] = None
    word_count: int = 0
    reading_time_minutes: float = 0.0


@dataclass
class ScrapedMetadata:
    """Data class for scrape metadata."""
    status_code: int = 0
    response_time: float = 0.0
    user_agent: str = ""


@dataclass
class ScrapeResult:
    """Complete scrape result."""
    url: str
    scraped_at: str
    scraper_type: str
    content: ScrapedContent
    metadata: ScrapedMetadata
    success: bool = True
    error: Optional[str] = None


class StaticScraper:
    """
    Static web scraper using Requests and BeautifulSoup.
    Implements anti-bot measures and ethical scraping.
    """
    
    def __init__(
        self,
        respect_robots: bool = True,
        use_delays: bool = True,
        use_rate_limiting: bool = True,
    ):
        """
        Initialize the static scraper.
        
        Args:
            respect_robots: Whether to respect robots.txt
            use_delays: Whether to use random delays
            use_rate_limiting: Whether to use rate limiting
        """
        self.respect_robots = respect_robots
        self.use_delays = use_delays
        self.use_rate_limiting = use_rate_limiting
        self.session = requests.Session()
        self.rate_limiter = get_rate_limiter()
        self._last_user_agent: Optional[str] = None
    
    def _get_headers(self) -> dict[str, str]:
        """Get request headers with rotated User-Agent."""
        user_agent = get_random_user_agent(exclude=self._last_user_agent)
        self._last_user_agent = user_agent
        
        return {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    # ------------------------------------------------------------------
    # Meta extraction
    # ------------------------------------------------------------------
    def _extract_meta(self, soup: BeautifulSoup) -> PageMeta:
        """Extract <head> meta tags."""
        meta = PageMeta()

        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            meta.description = desc_tag.get("content", "")

        kw_tag = soup.find("meta", attrs={"name": "keywords"})
        if kw_tag:
            raw = kw_tag.get("content", "")
            meta.keywords = [k.strip() for k in raw.split(",") if k.strip()]

        author_tag = soup.find("meta", attrs={"name": "author"})
        if author_tag:
            meta.author = author_tag.get("content", "")

        og_img = soup.find("meta", attrs={"property": "og:image"})
        if og_img:
            meta.og_image = og_img.get("content", "")

        canonical = soup.find("link", attrs={"rel": "canonical"})
        if canonical:
            meta.canonical_url = canonical.get("href", "")

        html_tag = soup.find("html")
        if html_tag:
            meta.language = html_tag.get("lang", "")

        return meta

    # ------------------------------------------------------------------
    # Table extraction
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_table(table_tag: Tag) -> TableData:
        """Extract structured data from an HTML <table>."""
        headers = []
        rows = []

        thead = table_tag.find("thead")
        if thead:
            for th in thead.find_all("th"):
                headers.append(th.get_text(strip=True))

        for tr in table_tag.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if not cells:
                continue
            row = [c.get_text(strip=True) for c in cells]
            # Skip if this is the header row we already captured
            if row == headers:
                continue
            # Auto-detect header row if thead was missing
            if not headers and all(c.name == "th" for c in cells):
                headers = row
                continue
            rows.append(row)

        return TableData(headers=headers, rows=rows)

    # ------------------------------------------------------------------
    # Image extraction
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_image(img_tag: Tag, base_url: str) -> ImageData:
        """Extract image src and alt text."""
        from urllib.parse import urljoin
        src = img_tag.get("src", "") or img_tag.get("data-src", "")
        if src and not src.startswith("http"):
            src = urljoin(base_url, src)

        alt = img_tag.get("alt", "")
        # Try to find a caption in a surrounding <figcaption>
        caption = ""
        fig = img_tag.find_parent("figure")
        if fig:
            figcap = fig.find("figcaption")
            if figcap:
                caption = figcap.get_text(strip=True)

        return ImageData(src=src, alt=alt, caption=caption)

    # ------------------------------------------------------------------
    # List extraction
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_list(list_tag: Tag) -> list[str]:
        """Extract items from <ul> or <ol>."""
        items = []
        for li in list_tag.find_all("li", recursive=False):
            items.append(li.get_text(strip=True))
        return items

    # ------------------------------------------------------------------
    # Main structured extraction
    # ------------------------------------------------------------------
    def _extract_content(self, soup: BeautifulSoup, url: str) -> ScrapedContent:
        """
        Extract hierarchically structured content from parsed HTML.

        Uses a depth-agnostic approach: finds ALL headings, paragraphs,
        tables, lists, and images across the entire content root in
        document order (regardless of div nesting depth).
        """
        from urllib.parse import urljoin

        # Extract title
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Extract meta
        page_meta = self._extract_meta(soup)

        # Remove non-content elements
        for tag_name in ["script", "style", "nav", "footer", "header", "aside", "noscript"]:
            for el in soup.find_all(tag_name):
                el.decompose()

        # Identify the best content root
        content_root = soup.find("main") or soup.find("article") or soup.find("body")
        if content_root is None:
            content_root = soup

        # Flat text (backwards compat)
        flat_text = " ".join(content_root.get_text(separator=" ", strip=True).split())

        # ----------------------------------------------------------
        # Find all relevant elements in document order, regardless
        # of nesting depth.  This is the key fix for sites like
        # Wikipedia that wrap everything in deep <div> hierarchies.
        # ----------------------------------------------------------
        RELEVANT_TAGS = list(HEADING_TAGS) + ["p", "table", "ul", "ol", "img", "figure"]
        all_elements = content_root.find_all(RELEVANT_TAGS)

        sections: list[StructuredSection] = []
        toc: list[dict] = []
        current = StructuredSection(heading="Introduction", level=0)

        # Track already-processed elements to avoid double-counting
        # (e.g. an <img> inside a <figure> should not be counted twice)
        seen_ids: set = set()

        for element in all_elements:
            eid = id(element)
            if eid in seen_ids:
                continue
            seen_ids.add(eid)

            tag = element.name

            # ---- Headings ----
            if tag in HEADING_TAGS:
                # Save current section
                if current.content or current.images or current.tables or current.lists:
                    sections.append(current)
                heading_text = element.get_text(strip=True)
                level = HEADING_LEVEL[tag]
                current = StructuredSection(heading=heading_text, level=level)
                toc.append({"heading": heading_text, "level": level})
                continue

            # ---- Paragraphs ----
            if tag == "p":
                para_text = element.get_text(strip=True)
                if para_text:
                    current.content += ("\n\n" if current.content else "") + para_text
                for img in element.find_all("img"):
                    seen_ids.add(id(img))
                    img_data = self._extract_image(img, url)
                    if img_data.src:
                        current.images.append(img_data)
                continue

            # ---- Tables ----
            if tag == "table":
                table_data = self._extract_table(element)
                if table_data.rows:
                    current.tables.append(table_data)
                continue

            # ---- Lists ----
            if tag in ("ul", "ol"):
                # Skip if this list is nested inside another list we
                # already processed (sub-lists are captured by the parent)
                if element.find_parent(["ul", "ol"]):
                    continue
                items = self._extract_list(element)
                if items:
                    current.lists.append(items)
                continue

            # ---- Images / Figures ----
            if tag in ("img", "figure"):
                img_tag = element if tag == "img" else element.find("img")
                if img_tag:
                    seen_ids.add(id(img_tag))
                    img_data = self._extract_image(img_tag, url)
                    if img_data.src:
                        current.images.append(img_data)
                continue

        # Flush final section
        if current.content or current.images or current.tables or current.lists:
            sections.append(current)

        # ---- Links ----
        links = []
        for a_tag in content_root.find_all("a", href=True):
            href = a_tag["href"]
            if href.startswith("/"):
                href = urljoin(url, href)
            if href.startswith("http"):
                links.append(href)
        links = list(dict.fromkeys(links))

        # ---- Word count & reading time ----
        word_count = len(flat_text.split())
        reading_time = round(word_count / 238, 1)  # avg adult reads ~238 wpm

        return ScrapedContent(
            title=title,
            text=flat_text,
            links=links,
            sections=sections,
            table_of_contents=toc,
            meta=page_meta,
            word_count=word_count,
            reading_time_minutes=reading_time,
        )
    
    def scrape(self, url: str) -> ScrapeResult:
        """
        Scrape a URL using static methods.
        
        Args:
            url: The URL to scrape
        
        Returns:
            ScrapeResult with content and metadata
        """
        scraped_at = datetime.now(timezone.utc).isoformat()
        
        # Check robots.txt
        if self.respect_robots and not is_allowed(url):
            return ScrapeResult(
                url=url,
                scraped_at=scraped_at,
                scraper_type="static",
                content=ScrapedContent(),
                metadata=ScrapedMetadata(),
                success=False,
                error="URL disallowed by robots.txt"
            )
        
        # Check rate limiting
        if self.use_rate_limiting and not self.rate_limiter.can_make_request(url):
            wait_time = self.rate_limiter.time_until_available(url)
            time.sleep(wait_time)
        
        # Apply random delay
        if self.use_delays:
            random_delay()
        
        headers = self._get_headers()
        
        try:
            start_time = time.time()
            response = self.session.get(url, headers=headers, timeout=30)
            response_time = time.time() - start_time
            
            # Record the request for rate limiting
            if self.use_rate_limiting:
                self.rate_limiter.record_request(url)
            
            # Parse HTML
            soup = BeautifulSoup(response.text, "lxml")
            content = self._extract_content(soup, url)
            
            metadata = ScrapedMetadata(
                status_code=response.status_code,
                response_time=round(response_time, 3),
                user_agent=headers["User-Agent"]
            )
            
            return ScrapeResult(
                url=url,
                scraped_at=scraped_at,
                scraper_type="static",
                content=content,
                metadata=metadata,
                success=True
            )
            
        except requests.RequestException as e:
            return ScrapeResult(
                url=url,
                scraped_at=scraped_at,
                scraper_type="static",
                content=ScrapedContent(),
                metadata=ScrapedMetadata(user_agent=headers["User-Agent"]),
                success=False,
                error=str(e)
            )
    
    def close(self) -> None:
        """Close the session."""
        self.session.close()


# Convenience function
def scrape_static(url: str) -> ScrapeResult:
    """
    Scrape a URL using the static scraper.
    
    Args:
        url: The URL to scrape
    
    Returns:
        ScrapeResult with content and metadata
    """
    scraper = StaticScraper()
    try:
        return scraper.scrape(url)
    finally:
        scraper.close()
