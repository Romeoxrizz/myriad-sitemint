"""Rule registry: single source of truth for every finding the engine can emit."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    severity: str
    title: str
    description: str
    why: str
    recommendation: str
    technical_explanation: str
    impact: str = "Medium"
    fix_difficulty: str = "Easy"
    automated: bool = True


@dataclass
class Finding:
    rule_id: str
    category: str
    severity: str
    title: str
    description: str
    why: str
    evidence: str
    recommendation: str
    technical_explanation: str
    page_url: str
    impact: str
    fix_difficulty: str
    ai_fix: str | None = None
    extra: dict = field(default_factory=dict)


RULES: dict[str, Rule] = {}


def _r(rule: Rule) -> None:
    RULES[rule.id] = rule


# ── SEO ───────────────────────────────────────────────────────────────────────
_r(Rule("seo-title-missing", "seo", "high", "Page title is missing",
        "The page has no <title> element.",
        "Search engines and browser tabs use the title as the page's headline. Without one, search results show a URL or random text.",
        "Add a unique <title> of 30–60 characters inside <head>.",
        "Search engines read the document title as the primary ranking and display signal. Add <title> inside <head>.",
        "High", "Easy"))
_r(Rule("seo-title-short", "seo", "medium", "Page title is too short",
        "The title has fewer than 30 characters.",
        "A short title usually misses the main topic or brand terms that people search for.",
        "Write a descriptive title of 30–60 characters that names the page topic and brand.",
        "<title> text length is below the recommended 30–60 character range.", "Medium", "Easy"))
_r(Rule("seo-title-long", "seo", "low", "Page title is too long",
        "The title has more than 60 characters and will be cut off in search results.",
        "Search engines truncate long titles, so the end of the message is lost.",
        "Shorten the title to 30–60 characters and put the key words first.",
        "<title> text length is above the recommended 30–60 character range.", "Low", "Easy"))
_r(Rule("seo-title-duplicate", "seo", "medium", "Duplicate page title across pages",
        "More than one page uses the same title.",
        "Duplicate titles compete with each other in search results and make it hard to tell pages apart.",
        "Give each page a unique title that describes its own content.",
        "Two or more crawled URLs share identical <title> values.", "Medium", "Easy"))
_r(Rule("seo-description-missing", "seo", "medium", "Meta description is missing",
        "The page has no meta description.",
        "Search engines show the description under the title. Without one, they pick random page text.",
        "Add <meta name=\"description\" content=\"...\"> with 70–160 characters.",
        "No <meta name='description'> element with text was found in <head>.", "Medium", "Easy"))
_r(Rule("seo-description-length", "seo", "low", "Meta description length is not ideal",
        "The meta description is shorter than 70 or longer than 160 characters.",
        "Very short descriptions waste space. Very long ones get cut off in search results.",
        "Rewrite the description to 70–160 characters that summarize the page value.",
        "Meta description length falls outside the recommended 70–160 character range.", "Low", "Easy"))
_r(Rule("seo-description-duplicate", "seo", "low", "Duplicate meta description across pages",
        "More than one page uses the same meta description.",
        "Repeated snippets give users no reason to pick one page over another.",
        "Write a unique description for each page.",
        "Two or more crawled URLs share identical meta description values.", "Low", "Easy"))
_r(Rule("seo-h1-missing", "seo", "high", "Page has no H1 heading",
        "The page has no level-one heading.",
        "The H1 tells users and search engines what the page is about.",
        "Add one clear <h1> that states the main topic of the page.",
        "No non-empty <h1> element was found in the document.", "High", "Easy"))
_r(Rule("seo-h1-multiple", "seo", "medium", "Page has multiple H1 headings",
        "The page uses more than one level-one heading.",
        "Multiple H1s blur the page topic and often signal poor structure.",
        "Keep a single <h1> and move the other headings to <h2> or lower.",
        "More than one <h1> element with text was found.", "Medium", "Easy"))
_r(Rule("seo-heading-order", "seo", "low", "Heading levels skip a step",
        "A heading jumps down by more than one level, for example H1 to H3.",
        "Skipped levels make the page outline harder to follow for readers and assistive tools.",
        "Use headings in order: H1, then H2, then H3, without gaps.",
        "The heading sequence contains a jump of two or more levels.", "Low", "Easy"))
_r(Rule("seo-canonical-missing", "seo", "medium", "Canonical link is missing",
        "The page does not declare a canonical URL.",
        "Canonical tags tell search engines which URL to show when the same content is reachable through several URLs.",
        "Add <link rel=\"canonical\" href=\"https://your-site/page\"> in <head>.",
        "No <link rel='canonical'> with an absolute https URL was found.", "Medium", "Easy"))
_r(Rule("seo-canonical-multiple", "seo", "high", "Multiple canonical links",
        "The page declares more than one canonical URL.",
        "Conflicting canonical signals make search engines ignore them or pick the wrong page.",
        "Keep exactly one canonical <link> per page.",
        "More than one <link rel='canonical'> element was found.", "High", "Easy"))
_r(Rule("seo-canonical-mismatch", "seo", "low", "Canonical points to a different URL",
        "The canonical URL does not match the page URL.",
        "This is valid for duplicates, but if it is accidental the page may be removed from search results.",
        "Confirm that the other URL is the preferred version. If not, point the canonical to this page.",
        "The declared canonical URL differs from the fetched URL after normalization.", "Low", "Easy"))
_r(Rule("seo-canonical-broken", "seo", "high", "Canonical URL does not resolve",
        "The canonical URL returns an error status.",
        "Search engines cannot consolidate ranking signals to a missing page.",
        "Point the canonical to a live, indexable URL, usually the page itself.",
        "The canonical target returned HTTP 4xx or 5xx during link checks.", "High", "Easy"))
_r(Rule("seo-noindex", "seo", "medium", "Page is marked noindex",
        "A robots meta tag tells search engines not to index the page.",
        "The page cannot appear in search results while this tag is present.",
        "Remove noindex if the page should rank. Keep it for private or duplicate pages.",
        "A <meta name='robots'> value contains 'noindex'.", "Medium", "Easy"))
_r(Rule("seo-og-missing", "seo", "low", "Open Graph metadata is incomplete",
        "Key Open Graph tags (og:title, og:description, og:image) are missing.",
        "Social sites use Open Graph tags to build link previews. Missing tags give a blank or plain preview.",
        "Add og:title, og:description, og:image and og:url meta property tags.",
        "One or more required Open Graph property tags were not found.", "Low", "Easy"))
_r(Rule("seo-twitter-missing", "seo", "low", "Twitter card metadata is missing",
        "The page has no twitter:card or twitter:title metadata.",
        "X/Twitter uses these tags to pick the card layout and text for shared links.",
        "Add <meta name=\"twitter:card\" content=\"summary_large_image\"> and a title/description.",
        "One or more required twitter:* meta tags were not found.", "Low", "Easy"))
_r(Rule("seo-structured-data-missing", "seo", "low", "No structured data (JSON-LD) found",
        "The page has no JSON-LD script block.",
        "Structured data helps search engines show rich results such as articles, products or FAQs.",
        "Add schema.org JSON-LD that describes the page, for example Organization or WebSite.",
        "No <script type='application/ld+json'> block was found.", "Low", "Easy"))
_r(Rule("seo-structured-data-invalid", "seo", "medium", "Structured data is invalid JSON",
        "A JSON-LD block could not be parsed.",
        "Search engines ignore broken JSON-LD, so rich results will not appear.",
        "Fix the JSON syntax and validate the block with a schema validator.",
        "JSON.parse of the ld+json content failed.", "Medium", "Easy"))
_r(Rule("seo-url-unreadable", "seo", "low", "URL is hard to read",
        "The URL uses uppercase letters, underscores, long parameters or is very long.",
        "Clean, lowercase, hyphenated URLs are easier to share and are read better by search engines.",
        "Use short lowercase URLs with hyphens and avoid unnecessary query parameters.",
        "URL path or query matches readability heuristics (uppercase, underscore, >100 chars, >3 params).", "Low", "Medium"))
_r(Rule("seo-internal-links-none", "seo", "low", "Page has no internal links",
        "The page does not link to any other page on the same site.",
        "Internal links spread visitors and ranking value through the site. Dead-end pages are crawled less.",
        "Add links to related pages, the home page or key sections.",
        "No same-site <a href> links were found in the page content.", "Low", "Easy"))
_r(Rule("seo-sitemap-missing", "seo", "medium", "Sitemap could not be found",
        "No XML sitemap was found at /sitemap.xml or in robots.txt.",
        "A sitemap helps search engines discover all important pages faster.",
        "Publish /sitemap.xml and list it in robots.txt with a Sitemap: line.",
        "No valid XML sitemap URL was reachable from robots.txt or /sitemap.xml.", "Medium", "Medium"))
_r(Rule("seo-robots-missing", "seo", "low", "robots.txt is missing",
        "The site has no robots.txt file.",
        "robots.txt tells crawlers which paths they may visit and where the sitemap lives.",
        "Add a /robots.txt file with your sitemap URL and sensible rules.",
        "GET /robots.txt returned a non-2xx status.", "Low", "Easy"))
_r(Rule("seo-robots-blocks-site", "seo", "high", "robots.txt blocks the whole site",
        "robots.txt disallows all user agents from crawling the site.",
        "Search engines will not crawl the site, so pages will not rank.",
        "Remove the global 'Disallow: /' rule or scope it to unwanted paths.",
        "robots.txt contains 'User-agent: *' followed by 'Disallow: /'.", "High", "Easy"))
_r(Rule("seo-orphan-page", "seo", "informational", "Page is not linked from other crawled pages",
        "GDocs pages have no internal links pointing to this page.",
        "Orphan pages are hard for users and crawlers to find through navigation.",
        "Link to this page from a hub, menu or related content.",
        "No crawled page linked to this URL; it was found through the sitemap.", "Low", "Medium"))
_r(Rule("seo-thin-content", "seo", "low", "Page has very little text content",
        "The page has fewer than 100 words of visible text.",
        "Search engines need real text to understand and rank a page. Thin pages often rank poorly.",
        "Add useful, original text that explains the page topic.",
        "Visible word count after removing scripts, styles and navigation is below 100.", "Low", "Medium"))

# ── Performance ───────────────────────────────────────────────────────────────
_r(Rule("perf-ttfb-slow", "performance", "medium", "Server response is slow",
        "The HTML document took more than 1 second to respond.",
        "Slow responses delay every other step of page loading and hurt user experience.",
        "Improve server caching, use a CDN and reduce server-side work for HTML.",
        "Measured time from request start to first response byte exceeded the threshold.", "Medium", "Hard"))
_r(Rule("perf-ttfb-very-slow", "performance", "high", "Server response is very slow",
        "The HTML document took more than 2.5 seconds to respond.",
        "Most visitors leave before a page that takes this long starts to load.",
        "Add caching, move the site closer to users with a CDN and profile slow server code.",
        "Measured time to first byte exceeded 2500 ms.", "High", "Hard"))
_r(Rule("perf-html-large", "performance", "medium", "HTML document is large",
        "The HTML response is larger than 500 KB.",
        "Large HTML delays first render and costs more bandwidth, especially on mobile.",
        "Reduce inline data, split large documents and remove unused markup.",
        "Measured HTML body size exceeded 500 KB.", "Medium", "Medium"))
_r(Rule("perf-html-very-large", "performance", "high", "HTML document is very large",
        "The HTML response is larger than 1.5 MB.",
        "Very large HTML is slow to download and parse on mobile devices.",
        "Move data to API calls, paginate content and remove embedded data blobs.",
        "Measured HTML body size exceeded 1.5 MB.", "High", "Medium"))
_r(Rule("perf-image-large", "performance", "medium", "Image file is too large",
        "An image is larger than 200 KB.",
        "Large images are often the heaviest part of a page and slow down loading.",
        "Compress the image, resize it to its display size and use WebP or AVIF.",
        "Content-Length or measured size of the image exceeded 200 KB.", "Medium", "Easy"))
_r(Rule("perf-image-very-large", "performance", "high", "Image file is very large",
        "An image is larger than 1 MB.",
        "One very large image can delay loading more than all other resources combined.",
        "Resize, compress and convert the image to WebP or AVIF. Add width/height and lazy loading.",
        "Image size exceeded 1 MB.", "High", "Easy"))
_r(Rule("perf-image-legacy-format", "performance", "low", "Image uses a legacy format",
        "An image is served as JPEG, PNG or GIF instead of WebP or AVIF.",
        "Modern formats are 25–60% smaller at the same visual quality.",
        "Serve WebP or AVIF with a fallback, for example with <picture>.",
        "Image URL or content type uses jpeg, png or gif.", "Low", "Easy"))
_r(Rule("perf-no-compression", "performance", "medium", "Response is not compressed",
        "The HTML response is sent without gzip, brotli or zstd compression.",
        "Compression cuts HTML transfer size by 60–80% with almost no cost.",
        "Enable gzip or brotli compression at the server or CDN.",
        "No Content-Encoding header (gzip, br, zstd) and no Transfer-Encoding found.", "Medium", "Easy"))
_r(Rule("perf-cache-missing", "performance", "medium", "Static asset has no cache header",
        "An image, script, stylesheet or font has no Cache-Control or Expires header.",
        "Without cache headers, browsers re-download the asset on every visit.",
        "Add Cache-Control: public, max-age=31536000, immutable for fingerprinted assets.",
        "Response has no Cache-Control and no Expires header.", "Medium", "Easy"))
_r(Rule("perf-render-blocking", "performance", "low", "Too many render-blocking resources",
        "The page loads more than 3 blocking stylesheets in <head>.",
        "Each blocking stylesheet delays the first paint.",
        "Inline critical CSS, combine stylesheets and load the rest asynchronously.",
        "More than three <link rel='stylesheet'> elements without media/disabled were found in <head>.", "Low", "Medium"))
_r(Rule("perf-sync-script", "performance", "medium", "Synchronous external script in <head>",
        "A script in <head> blocks HTML parsing until it downloads and runs.",
        "Blocking scripts delay content and can cause layout shifts.",
        "Add defer or async, or move the script to the end of <body>.",
        "<script src> in <head> without async or defer (and not type=module).", "Medium", "Easy"))
_r(Rule("perf-resource-count", "performance", "low", "Page requests many resources",
        "The page references more than 80 images, scripts, stylesheets and other resources.",
        "Each request adds latency and connection overhead, mostly on mobile networks.",
        "Combine files, remove unused scripts and lazy-load offscreen media.",
        "Number of referenced resource URLs exceeded 80.", "Low", "Medium"))
_r(Rule("perf-cwv-poor", "performance", "high", "Core Web Vitals need attention",
        "Field or lab data reports a poor Core Web Vitals metric.",
        "Core Web Vitals measure real loading, interactivity and visual stability.",
        "Open the PageSpeed Insights report for this URL and fix the failing metric first.",
        "PageSpeed Insights returned a 'poor' assessment for one or more metrics.", "High", "Hard"))
_r(Rule("perf-cwv-needs-improvement", "performance", "medium", "Core Web Vitals need improvement",
        "Field or lab data reports a metric that needs improvement.",
        "Metrics in this range are not poor yet, but they lower user experience.",
        "Open the PageSpeed Insights report for this URL and improve the weakest metric.",
        "PageSpeed Insights returned 'average' for one or more metrics.", "Medium", "Medium"))

# ── Accessibility (automated checks are potential issues) ─────────────────────
_r(Rule("a11y-img-alt-missing", "accessibility", "high", "Image has no alt text",
        "An <img> element has no alt attribute or an empty one without aria-hidden.",
        "Screen reader users cannot tell what the image shows, and search engines cannot index it.",
        "Add descriptive alt text, or alt=\"\" with role=\"presentation\" for purely decorative images.",
        "Found <img> without a non-empty alt attribute and not marked decorative.", "High", "Easy", automated=False))
_r(Rule("a11y-form-label-missing", "accessibility", "high", "Form field has no label",
        "An input, select or textarea has no associated label.",
        "Screen reader users cannot tell what to type in the field.",
        "Add a <label for=\"id\"> or aria-label to each form control.",
        "Form control has no matching <label for>, wrapping label, aria-label, aria-labelledby or title.", "High", "Easy", automated=False))
_r(Rule("a11y-button-name-empty", "accessibility", "high", "Button has no accessible name",
        "A button has no text, aria-label or title.",
        "Screen reader users hear only 'button' and cannot use it with confidence.",
        "Add visible text, or aria-label for icon-only buttons.",
        "<button> has no text content, aria-label, aria-labelledby or title.", "High", "Easy", automated=False))
_r(Rule("a11y-link-name-empty", "accessibility", "medium", "Link has no accessible name",
        "A link has no text, aria-label or title.",
        "Screen reader users cannot know where the link goes.",
        "Add link text or an aria-label that describes the destination.",
        "<a href> has no text content, aria-label, aria-labelledby or title.", "Medium", "Easy", automated=False))
_r(Rule("a11y-link-name-generic", "accessibility", "low", "Link text is not descriptive",
        "A link uses generic text such as 'click here' or 'read more'.",
        "Screen reader users often browse by link list. Generic text gives no context.",
        "Describe the destination, for example 'Read the pricing guide'.",
        "Link text is short and matches generic phrases.", "Low", "Easy", automated=False))
_r(Rule("a11y-html-lang-missing", "accessibility", "medium", "Document language is missing",
        "The <html> element has no lang attribute.",
        "Screen readers use the language to choose pronunciation rules.",
        "Add <html lang=\"en\"> (or your language code).",
        "<html> has no non-empty lang attribute.", "Medium", "Easy", automated=False))
_r(Rule("a11y-heading-order", "accessibility", "medium", "Heading order has gaps",
        "A heading jumps down by more than one level.",
        "Screen reader users navigate by heading level. Gaps make the page outline confusing.",
        "Keep heading levels sequential without skipping.",
        "Heading sequence jumps by two or more levels.", "Medium", "Easy", automated=False))
_r(Rule("a11y-landmark-main-missing", "accessibility", "low", "Page has no main landmark",
        "No <main> element or role=\"main\" was found.",
        "Keyboard and screen reader users use landmarks to skip to the main content.",
        "Wrap the primary content in a <main> element.",
        "No <main> or role='main' element was found.", "Low", "Easy", automated=False))
_r(Rule("a11y-tabindex-positive", "accessibility", "medium", "Positive tabindex value",
        "An element uses tabindex greater than 0.",
        "Positive tabindex values break natural keyboard order and confuse users.",
        "Use tabindex=\"0\" or rely on native focusable elements; use -1 only for programmatic focus.",
        "Element has a tabindex attribute greater than 0.", "Medium", "Easy", automated=False))
_r(Rule("a11y-aria-hidden-focusable", "accessibility", "high", "Focusable element is aria-hidden",
        "An element with aria-hidden=\"true\" contains focusable content.",
        "Keyboard users can focus an element that screen readers do not announce.",
        "Remove aria-hidden or remove the element from the tab order with tabindex=\"-1\" / disabled.",
        "aria-hidden='true' element contains a, button, input, select, textarea or [tabindex].", "High", "Easy", automated=False))
_r(Rule("a11y-aria-reference-broken", "accessibility", "low", "ARIA reference points to a missing element",
        "aria-labelledby or aria-describedby refers to an id that is not on the page.",
        "The accessible name or description will be empty.",
        "Fix the id reference or remove the attribute.",
        "ARIA id reference has no matching element in the document.", "Low", "Easy", automated=False))
_r(Rule("a11y-contrast-inline", "accessibility", "medium", "Potential low color contrast",
        "Text color and background color in inline styles have a contrast ratio below 4.5:1.",
        "Low contrast text is hard to read for people with low vision.",
        "Increase contrast to at least 4.5:1 for normal text (3:1 for large text).",
        "WCAG contrast ratio of computed inline style colors is below 4.5.", "Medium", "Easy", automated=False))
_r(Rule("a11y-iframe-title-missing", "accessibility", "low", "Inline frame has no title",
        "An <iframe> has no title attribute.",
        "Screen reader users need a title to know what the frame contains.",
        "Add a short descriptive title attribute to each iframe.",
        "<iframe> has no non-empty title attribute.", "Low", "Easy", automated=False))
_r(Rule("a11y-viewport-zoom-disabled", "accessibility", "medium", "Viewport blocks user zoom",
        "The viewport meta tag sets user-scalable=no or maximum-scale=1.",
        "Users who need to zoom cannot enlarge text.",
        "Remove user-scalable=no and keep maximum-scale at 5 or higher.",
        "Viewport meta content contains user-scalable=no or maximum-scale=1.", "Medium", "Easy", automated=False))
_r(Rule("a11y-video-captions", "accessibility", "low", "Video has no captions track",
        "A <video> element has no <track kind=\"captions\">.",
        "People who cannot hear the audio need captions to understand the video.",
        "Add a captions track or host captions on the video platform.",
        "<video> element has no track element with kind='captions' or 'subtitles'.", "Low", "Medium", automated=False))

# ── Security configuration (passive inspection only) ─────────────────────────
_r(Rule("sec-https-unavailable", "security", "high", "HTTPS is not available",
        "The site could not be reached over HTTPS.",
        "Without HTTPS, traffic can be read or changed in transit and browsers mark the site as not secure.",
        "Install a TLS certificate (Let's Encrypt is free) and serve all traffic over HTTPS.",
        "The https:// version of the site failed to load.", "High", "Medium"))
_r(Rule("sec-no-https-redirect", "security", "high", "HTTP does not redirect to HTTPS",
        "The http:// version serves content directly instead of redirecting to https://.",
        "Visitors who type the bare domain get an insecure page.",
        "Add a permanent 301 redirect from http:// to https:// at the server or CDN.",
        "Fetching http:// returned 200 without redirecting to https://.", "High", "Easy"))
_r(Rule("sec-hsts-missing", "security", "medium", "HSTS header is missing",
        "Strict-Transport-Security is not set on HTTPS responses.",
        "HSTS tells browsers to always use HTTPS, which blocks downgrade attacks.",
        "Add Strict-Transport-Security: max-age=31536000; includeSubDomains after you confirm all subdomains use HTTPS.",
        "Response over HTTPS has no Strict-Transport-Security header.", "Medium", "Easy"))
_r(Rule("sec-csp-missing", "security", "medium", "Content-Security-Policy is missing",
        "No Content-Security-Policy header or meta tag was found.",
        "CSP limits which scripts and resources can run, which reduces the impact of injected scripts.",
        "Add a Content-Security-Policy header. Start in report-only mode, then enforce it.",
        "No Content-Security-Policy header or http-equiv meta tag was found.", "Medium", "Hard"))
_r(Rule("sec-csp-unsafe", "security", "low", "Content-Security-Policy allows unsafe sources",
        "The CSP contains 'unsafe-inline' or 'unsafe-eval' in script-src.",
        "These keywords weaken CSP protection against injected scripts.",
        "Replace unsafe-inline with nonces or hashes, and remove unsafe-eval.",
        "CSP header value contains unsafe-inline or unsafe-eval in script-src or default-src.", "Low", "Hard"))
_r(Rule("sec-xcto-missing", "security", "low", "X-Content-Type-Options header is missing",
        "The response does not set X-Content-Type-Options: nosniff.",
        "Browsers may guess file types, which can turn uploaded files into scripts.",
        "Add X-Content-Type-Options: nosniff to all responses.",
        "No X-Content-Type-Options header was found.", "Low", "Easy"))
_r(Rule("sec-referrer-policy-missing", "security", "low", "Referrer-Policy header is missing",
        "The response does not set Referrer-Policy.",
        "Browsers then send full URLs to other sites, which can leak paths and query data.",
        "Add Referrer-Policy: strict-origin-when-cross-origin.",
        "No Referrer-Policy header was found.", "Low", "Easy"))
_r(Rule("sec-permissions-policy-missing", "security", "informational", "Permissions-Policy header is missing",
        "The response does not set Permissions-Policy.",
        "This header limits access to camera, microphone, geolocation and other browser features.",
        "Add Permissions-Policy to disable features the site does not use.",
        "No Permissions-Policy header was found.", "Low", "Easy"))
_r(Rule("sec-x-frame-options-missing", "security", "low", "Clickjacking protection is missing",
        "Neither X-Frame-Options nor CSP frame-ancestors is set.",
        "Other sites may embed this page in a frame and trick users into clicks.",
        "Add X-Frame-Options: DENY or SAMEORIGIN, or use CSP frame-ancestors.",
        "No X-Frame-Options header and no frame-ancestors directive in CSP.", "Low", "Easy"))
_r(Rule("sec-mixed-content", "security", "high", "Mixed content on an HTTPS page",
        "An HTTPS page loads resources over http://.",
        "Browsers block or warn about insecure resources, which breaks layout or scripts.",
        "Load every resource over https:// or with protocol-relative URLs.",
        "Page is loaded over HTTPS and references a subresource URL with scheme http://.", "High", "Easy"))
_r(Rule("sec-cookie-insecure", "security", "medium", "Cookie is missing security attributes",
        "A cookie is set without Secure, HttpOnly or SameSite on an HTTPS site.",
        "Weak cookie flags make session hijacking and cross-site request forgery easier.",
        "Set Secure, HttpOnly and SameSite=Lax (or Strict) on cookies.",
        "Set-Cookie header lacks Secure, HttpOnly or SameSite.", "Medium", "Easy"))
_r(Rule("sec-server-disclosure", "security", "informational", "Server software version is exposed",
        "The Server or X-Powered-By header reveals software details.",
        "Public version details help attackers choose known exploits.",
        "Remove or generalize Server and X-Powered-By headers.",
        "Response contains Server or X-Powered-By headers.", "Low", "Easy"))
_r(Rule("sec-cors-wildcard", "security", "low", "CORS allows any origin",
        "Access-Control-Allow-Origin is set to * on a response that includes credentials.",
        "Wildcard CORS with credentials can expose authenticated data to other sites.",
        "List the exact origins that need access instead of using *.",
        "Access-Control-Allow-Origin: * combined with Access-Control-Allow-Credentials: true.", "Low", "Easy"))

# ── Technical health ─────────────────────────────────────────────────────────
_r(Rule("tech-server-error", "technical", "critical", "Server error (5xx)",
        "The page returned a 5xx HTTP status.",
        "Visitors and search engines see an error instead of the page.",
        "Check server logs, fix the failing code and add monitoring for 5xx responses.",
        "The HTTP response status code is 500 or higher.", "Critical", "Hard"))
_r(Rule("tech-client-error", "technical", "high", "Page returns an error (4xx)",
        "A linked page returned a 4xx HTTP status.",
        "Visitors land on an error page and lose trust.",
        "Redirect the old URL to a working page (301) or restore the content.",
        "The HTTP response status code is in the 400–499 range.", "High", "Medium"))
_r(Rule("tech-fetch-failed", "technical", "high", "Page could not be fetched",
        "The request failed because of a network error, timeout or unsafe destination.",
        "If a real visitor cannot load the page, it is effectively down.",
        "Check the URL, DNS, TLS certificate and server availability.",
        "The fetch raised a timeout, TLS, DNS or connection error.", "High", "Hard"))
_r(Rule("tech-redirect-chain", "technical", "medium", "Redirect chain is too long",
        "The URL goes through more than one redirect before reaching the final page.",
        "Each redirect adds latency and can cause loops or wrong destinations.",
        "Update links to point directly to the final URL.",
        "Redirect chain length exceeded one hop.", "Medium", "Easy"))
_r(Rule("tech-redirect-loop", "technical", "critical", "Redirect loop detected",
        "The URL redirects in a cycle and never resolves.",
        "The page cannot load at all.",
        "Fix the redirect rules so each URL redirects once to a final destination.",
        "Redirect limit hit or a URL appeared twice in the redirect chain.", "Critical", "Medium"))
_r(Rule("tech-broken-internal-link", "technical", "high", "Broken internal link",
        "A link on this page points to a same-site URL that returns an error.",
        "Visitors who follow the link reach a dead end.",
        "Fix or remove the link, or restore the target page and redirect to it.",
        "Linked internal URL returned HTTP 4xx/5xx or failed to load.", "High", "Easy"))
_r(Rule("tech-broken-external-link", "technical", "medium", "Broken external link",
        "A link on this page points to an outside site that returns an error or blocks automated checks.",
        "Broken outbound links reduce trust and send visitors to dead ends.",
        "Update the link to a working page or remove it.",
        "External URL returned HTTP 4xx/5xx or failed to load during link checks.", "Medium", "Easy"))
_r(Rule("tech-favicon-missing", "technical", "low", "Favicon is missing",
        "No favicon link or /favicon.ico was found.",
        "Browsers show a default blank icon in tabs and bookmarks.",
        "Add a favicon and link it with <link rel=\"icon\" href=\"/favicon.ico\">.",
        "No <link rel='icon'> in the page and /favicon.ico did not return a valid image.", "Low", "Easy"))
_r(Rule("tech-content-type", "technical", "high", "Unexpected content type",
        "An HTML page was served with a non-HTML Content-Type.",
        "Browsers may download the page instead of showing it.",
        "Serve HTML pages with Content-Type: text/html; charset=utf-8.",
        "Content-Type header does not contain text/html for a page that was parsed as HTML.", "High", "Easy"))
_r(Rule("tech-broken-resource", "technical", "medium", "Page resource failed to load",
        "An image, stylesheet or script referenced by the page returned an error.",
        "Missing resources cause broken layouts and missing images.",
        "Fix the resource URL or remove the reference.",
        "Referenced same-site resource returned HTTP 4xx/5xx.", "Medium", "Easy"))
_r(Rule("tech-insecure-resource", "technical", "medium", "Resource URL uses plain HTTP",
        "A same-site resource is referenced with http:// while the page uses https://.",
        "Browsers block or warn about such resources. It is also mixed content.",
        "Use https:// or root-relative URLs for all resources.",
        "Resource URL starts with http:// on an HTTPS page (same-site or external).", "Medium", "Easy"))
_r(Rule("tech-no-charset", "technical", "low", "Character encoding is not declared",
        "The HTML response has no charset in Content-Type or <meta charset>.",
        "Browsers must guess the encoding, which can break special characters.",
        "Add <meta charset=\"utf-8\"> in <head> and send charset in the Content-Type header.",
        "No charset in the Content-Type header and no <meta charset> element.", "Low", "Easy"))


def finding(rule_id: str, page_url: str, evidence: str = "", *, severity: str | None = None,
            extra: dict | None = None, ai_fix: str | None = None) -> Finding:
    rule = RULES[rule_id]
    return Finding(
        rule_id=rule.id,
        category=rule.category,
        severity=severity or rule.severity,
        title=rule.title,
        description=rule.description,
        why=rule.why,
        evidence=evidence,
        recommendation=rule.recommendation,
        technical_explanation=rule.technical_explanation,
        page_url=page_url,
        impact=rule.impact,
        fix_difficulty=rule.fix_difficulty,
        ai_fix=ai_fix,
    )
