"""
Dynamic web scraper using Playwright for JavaScript-rendered pages.
"""
import asyncio
import time
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone
import sys
sys.path.insert(0, 'd:\\mcpserver')

from antigravity.throttle import async_random_delay, get_rate_limiter
from antigravity.robots_validator import is_allowed
from antigravity.stealth import (
    get_stealth_browser_config,
    get_stealth_context_config,
    apply_stealth_scripts,
)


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


# JavaScript DOM walker that produces structured sections
_JS_STRUCTURED_EXTRACT = """
() => {
    // Remove noise elements
    document.querySelectorAll('script, style, nav, footer, header, aside, noscript')
        .forEach(el => el.remove());

    const HEADING_TAGS = new Set(['H1','H2','H3','H4','H5','H6']);
    const headingLevel = tag => parseInt(tag.charAt(1));

    // Identify best content root
    const root = document.querySelector('main')
                 || document.querySelector('article')
                 || document.body;
    if (!root) return null;

    // ---- Meta ----
    const getMeta = (attr, val) => {
        const el = document.querySelector(`meta[${attr}="${val}"]`);
        return el ? (el.getAttribute('content') || '') : '';
    };
    const canonical = document.querySelector('link[rel="canonical"]');
    const htmlTag = document.querySelector('html');
    const meta = {
        description: getMeta('name','description'),
        keywords: getMeta('name','keywords').split(',').map(s=>s.trim()).filter(Boolean),
        author: getMeta('name','author'),
        og_image: getMeta('property','og:image'),
        canonical_url: canonical ? (canonical.getAttribute('href') || '') : '',
        language: htmlTag ? (htmlTag.getAttribute('lang') || '') : '',
    };

    // ---- Walk children ----
    const sections = [];
    const toc = [];
    let current = { heading: 'Introduction', level: 0, content: '', images: [], tables: [], lists: [] };

    function extractTable(el) {
        const headers = [];
        const rows = [];
        const thead = el.querySelector('thead');
        if (thead) thead.querySelectorAll('th').forEach(th => headers.push(th.innerText.trim()));
        el.querySelectorAll('tr').forEach(tr => {
            const cells = tr.querySelectorAll('td, th');
            if (!cells.length) return;
            const row = Array.from(cells).map(c => c.innerText.trim());
            if (JSON.stringify(row) === JSON.stringify(headers)) return;
            if (!headers.length && Array.from(cells).every(c => c.tagName === 'TH')) {
                headers.push(...row); return;
            }
            rows.push(row);
        });
        return { headers, rows };
    }

    function extractImage(img) {
        let src = img.getAttribute('src') || img.getAttribute('data-src') || '';
        const alt = img.getAttribute('alt') || '';
        let caption = '';
        const fig = img.closest('figure');
        if (fig) {
            const fc = fig.querySelector('figcaption');
            if (fc) caption = fc.innerText.trim();
        }
        return { src, alt, caption };
    }

    function extractList(el) {
        return Array.from(el.querySelectorAll(':scope > li')).map(li => li.innerText.trim());
    }

    function processElement(el) {
        if (el.nodeType === Node.TEXT_NODE) {
            const t = el.textContent.trim();
            if (t) current.content += (current.content ? '\\n\\n' : '') + t;
            return;
        }
        if (el.nodeType !== Node.ELEMENT_NODE) return;
        const tag = el.tagName;

        if (HEADING_TAGS.has(tag)) {
            if (current.content || current.images.length || current.tables.length || current.lists.length) {
                sections.push({...current, images: [...current.images], tables: [...current.tables], lists: [...current.lists]});
            }
            const heading = el.innerText.trim();
            const level = headingLevel(tag);
            current = { heading, level, content: '', images: [], tables: [], lists: [] };
            toc.push({ heading, level });
            return;
        }
        if (tag === 'P') {
            const t = el.innerText.trim();
            if (t) current.content += (current.content ? '\\n\\n' : '') + t;
            el.querySelectorAll('img').forEach(img => {
                const d = extractImage(img); if (d.src) current.images.push(d);
            });
            return;
        }
        if (tag === 'TABLE') {
            const td = extractTable(el); if (td.rows.length) current.tables.push(td); return;
        }
        if (tag === 'UL' || tag === 'OL') {
            const items = extractList(el); if (items.length) current.lists.push(items); return;
        }
        if (tag === 'IMG' || tag === 'FIGURE') {
            const imgEl = tag === 'IMG' ? el : el.querySelector('img');
            if (imgEl) { const d = extractImage(imgEl); if (d.src) current.images.push(d); }
            return;
        }
        // Containers — recurse
        if (['DIV','SECTION','BLOCKQUOTE','DETAILS'].includes(tag)) {
            for (const child of el.childNodes) processElement(child);
            return;
        }
        // Fallback
        const t = el.innerText ? el.innerText.trim() : '';
        if (t) current.content += (current.content ? '\\n\\n' : '') + t;
    }

    for (const child of root.childNodes) processElement(child);

    // Flush last section
    if (current.content || current.images.length || current.tables.length || current.lists.length) {
        sections.push({...current, images: [...current.images], tables: [...current.tables], lists: [...current.lists]});
    }

    // Flat text
    const flatText = root.innerText || '';

    // Links
    const linksSet = new Set();
    root.querySelectorAll('a[href]').forEach(a => {
        if (a.href && a.href.startsWith('http')) linksSet.add(a.href);
    });

    return { sections, toc, meta, flatText, links: [...linksSet] };
}
"""


class DynamicScraper:
    """
    Dynamic web scraper using Playwright.
    Handles JavaScript-rendered pages with stealth mode.
    """
    
    def __init__(
        self,
        respect_robots: bool = True,
        use_delays: bool = True,
        use_rate_limiting: bool = True,
    ):
        """
        Initialize the dynamic scraper.
        
        Args:
            respect_robots: Whether to respect robots.txt
            use_delays: Whether to use random delays
            use_rate_limiting: Whether to use rate limiting
        """
        self.respect_robots = respect_robots
        self.use_delays = use_delays
        self.use_rate_limiting = use_rate_limiting
        self.rate_limiter = get_rate_limiter()
        self._browser = None
        self._playwright = None
    
    async def _ensure_browser(self):
        """Ensure browser is initialized."""
        if self._browser is None:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            browser_config = get_stealth_browser_config()
            self._browser = await self._playwright.chromium.launch(**browser_config)
    
    async def _extract_content(self, page, url: str) -> ScrapedContent:
        """
        Extract hierarchically structured content from a Playwright page.
        """
        title = await page.title()

        # Run the JavaScript DOM walker
        raw = await page.evaluate(_JS_STRUCTURED_EXTRACT)

        if not raw:
            return ScrapedContent(title=title)

        # Parse meta
        meta_raw = raw.get("meta", {})
        page_meta = PageMeta(
            description=meta_raw.get("description", ""),
            keywords=meta_raw.get("keywords", []),
            author=meta_raw.get("author", ""),
            og_image=meta_raw.get("og_image", ""),
            canonical_url=meta_raw.get("canonical_url", ""),
            language=meta_raw.get("language", ""),
        )

        # Parse sections
        sections = []
        for s in raw.get("sections", []):
            images = [ImageData(src=i.get("src",""), alt=i.get("alt",""), caption=i.get("caption","")) for i in s.get("images", [])]
            tables = [TableData(headers=t.get("headers",[]), rows=t.get("rows",[])) for t in s.get("tables", [])]
            sections.append(StructuredSection(
                heading=s.get("heading", ""),
                level=s.get("level", 0),
                content=s.get("content", ""),
                images=images,
                tables=tables,
                lists=s.get("lists", []),
            ))

        toc = raw.get("toc", [])
        links = raw.get("links", [])
        flat_text = " ".join(raw.get("flatText", "").split())

        word_count = len(flat_text.split())
        reading_time = round(word_count / 238, 1)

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
    
    async def scrape_async(self, url: str) -> ScrapeResult:
        """
        Scrape a URL using Playwright (async).
        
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
                scraper_type="dynamic",
                content=ScrapedContent(),
                metadata=ScrapedMetadata(),
                success=False,
                error="URL disallowed by robots.txt"
            )
        
        # Check rate limiting
        if self.use_rate_limiting:
            await self.rate_limiter.wait_if_needed(url)
        
        # Apply random delay
        if self.use_delays:
            await async_random_delay()
        
        context_config = get_stealth_context_config()
        user_agent = context_config.get("user_agent", "")
        
        try:
            await self._ensure_browser()
            
            # Create new context with stealth settings
            context = await self._browser.new_context(**context_config)
            page = await context.new_page()
            
            # Apply stealth scripts
            await apply_stealth_scripts(page)
            
            start_time = time.time()
            
            # Navigate to URL
            response = await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # Wait for dynamic content
            await page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(1)  # Extra wait for JS rendering
            
            response_time = time.time() - start_time
            
            # Record request for rate limiting
            if self.use_rate_limiting:
                self.rate_limiter.record_request(url)
            
            # Extract content
            content = await self._extract_content(page, url)
            
            status_code = response.status if response else 0
            
            metadata = ScrapedMetadata(
                status_code=status_code,
                response_time=round(response_time, 3),
                user_agent=user_agent
            )
            
            await context.close()
            
            return ScrapeResult(
                url=url,
                scraped_at=scraped_at,
                scraper_type="dynamic",
                content=content,
                metadata=metadata,
                success=True
            )
            
        except Exception as e:
            return ScrapeResult(
                url=url,
                scraped_at=scraped_at,
                scraper_type="dynamic",
                content=ScrapedContent(),
                metadata=ScrapedMetadata(user_agent=user_agent),
                success=False,
                error=str(e)
            )
    
    def scrape(self, url: str) -> ScrapeResult:
        """
        Scrape a URL using Playwright (sync wrapper).
        
        Args:
            url: The URL to scrape
        
        Returns:
            ScrapeResult with content and metadata
        """
        return asyncio.get_event_loop().run_until_complete(self.scrape_async(url))
    
    async def close_async(self) -> None:
        """Close browser and playwright (async)."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
    
    def close(self) -> None:
        """Close browser and playwright."""
        if self._browser or self._playwright:
            asyncio.get_event_loop().run_until_complete(self.close_async())


# Convenience function
def scrape_dynamic(url: str) -> ScrapeResult:
    """
    Scrape a URL using the dynamic scraper.
    
    Args:
        url: The URL to scrape
    
    Returns:
        ScrapeResult with content and metadata
    """
    async def _scrape():
        scraper = DynamicScraper()
        try:
            return await scraper.scrape_async(url)
        finally:
            await scraper.close_async()
    
    # Check if there's already a running event loop (e.g., from FastAPI)
    try:
        loop = asyncio.get_running_loop()
        # If we're in an existing loop, use nest_asyncio to allow nested runs
        import nest_asyncio
        nest_asyncio.apply()
        return loop.run_until_complete(_scrape())
    except RuntimeError:
        # No running loop, safe to use asyncio.run()
        return asyncio.run(_scrape())
