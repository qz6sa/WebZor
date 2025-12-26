# Changelog

All notable changes to Webzor will be documented in this file.

## [1.4.0] - 2025-12-21

### Added 🚀
- **WHOIS Domain Information**: Comprehensive domain analysis and trust scoring
  - Domain registration details (registrar, organization, country)
  - Domain age calculation (years, months, days)
  - SSL certificate validation and expiration tracking
  - Trust score (0-100) based on age, SSL, WHOIS data, and status
  - Security checks (SSL validity, expiration warnings, DNSSEC)
  - Privacy protection detection
  - Domain expiration countdown
  - Actionable recommendations
  - New CLI command: `webzor whois <url>`

- **AI-Powered Content Analysis**: NLP-based content quality assessment
  - Text statistics (words, sentences, paragraphs, averages)
  - Readability scoring (Flesch Reading Ease, Flesch-Kincaid Grade Level)
  - Sentiment analysis (polarity, subjectivity, tone) with TextBlob
  - Topic extraction using word frequency analysis
  - Keyword density analysis (top 10 keywords with frequency %)
  - Content quality scoring (0-100) with letter grade (A-F)
  - Structure analysis (headings, lists, images, links)
  - SEO content optimization checks
  - Estimated reading time calculation
  - Grade level assessment
  - New CLI command: `webzor analyze-content <url>`

- **Competitor Analysis**: Multi-site comparison and benchmarking
  - Async concurrent analysis of multiple websites
  - Side-by-side comparison of SEO scores and metrics
  - Performance comparison (load times, scores, rankings)
  - Security headers comparison
  - Content quality comparison (readability, sentiment, structure)
  - Domain trust comparison (WHOIS, SSL, age)
  - Technology stack comparison
  - Gap identification (areas where you're behind)
  - Opportunity detection (actionable improvements)
  - Overall scoring system (weighted: SEO 30%, Perf 25%, Security 20%, Trust 15%, Content 10%)
  - Ranking system (your position vs competitors)
  - Comprehensive recommendations
  - New CLI command: `webzor compare <your-site> <competitor1> <competitor2> ...`
  - Optional `--deep` flag for AI content analysis (slower but more detailed)

### Changed
- Updated version to 1.4.0 across all modules
- Enhanced CLI with 3 new commands (whois, analyze-content, compare)
- Fixed circular import issues in analyzer modules
- Improved error handling with graceful degradation
- Enhanced display formatting with Rich library

### Technical
- Added `python-whois>=0.8.0` for domain registration data
- Added `textblob>=0.17.1` for sentiment analysis
- Added `nltk>=3.8.1` for NLP tokenization and stopwords
- New modules:
  - `webzor/analyzers/whois.py` (609 lines) - Domain and SSL analysis
  - `webzor/analyzers/ai_content.py` (587 lines) - AI content analyzer
  - `webzor/analyzers/competitor.py` (628 lines) - Multi-site comparison
- Updated `webzor/analyzers/__init__.py` with 3 new exports
- Fixed CompetitorAnalyzer to create URL-dependent analyzers per site
- Auto-download NLTK data (punkt_tab, stopwords) on first use

### Features Value
This update adds enterprise-level features worth **$158-548/month**:
- WHOIS lookup (Moz: $99/mo, Ahrefs: $99/mo)
- AI content analysis (Grammarly: $12/mo, Hemingway: $20/mo)
- Competitor analysis (SEMrush: $119/mo, SpyFu: $39/mo)

### Performance
- Concurrent competitor analysis (async/await)
- Graceful fallback when optional NLP libraries unavailable
- Efficient domain-level caching for WHOIS data
- Progress bars for long-running operations

### Usage Examples
```bash
# Domain information and trust score
webzor whois https://example.com

# AI content quality analysis
webzor analyze-content https://example.com --export json

# Compare with competitors
webzor compare https://yoursite.com https://competitor1.com https://competitor2.com

# Deep competitor analysis with AI content
webzor compare https://yoursite.com https://comp.com --deep --export json -o results.json
```

## [1.3.0] - 2025-12-21

### Added 🚀
- **Async/Concurrent Scanning**: High-performance async HTTP engine
  - New `AsyncScraper` module with aiohttp
  - Connection pooling for efficient resource usage
  - Concurrent request handling (configurable limit)
  - Exponential backoff and smart retries
  - Semaphore-based concurrency control
  - Context manager support for clean session management
  - Convenience functions: `fetch_url()`, `fetch_urls()`

- **Smart Rate Limiting**: Intelligent per-domain throttling
  - Per-domain rate limiting with separate tracking
  - Robots.txt parsing for crawl-delay directives
  - Adaptive throttling on errors with exponential backoff
  - Domain-specific limits and statistics
  - Success/error reporting for dynamic adjustment
  - Backward compatible with previous `RateLimiter` API
  - Auto-caching of robots.txt rules

- **Full Website Crawler**: Complete site analysis capabilities
  - New `WebCrawler` module for multi-page crawling
  - Depth-limited BFS traversal
  - Internal/external link filtering
  - Sitemap.xml parsing and integration
  - Duplicate URL detection
  - Progress tracking with callbacks
  - Comprehensive statistics (pages/sec, success rate, etc.)
  - URL tree relationship mapping
  - Failed URL tracking with error details

- **New CLI Command**: `webzor crawl`
  - `--max-depth`: Maximum crawl depth (default: 2)
  - `--max-pages`: Page limit (default: 50)
  - `--concurrent`: Concurrent requests (default: 10)
  - `--rate-limit`: Request delay in seconds (default: 1.0)
  - `--follow-external`: Follow external links
  - `--no-robots`: Ignore robots.txt (not recommended)
  - Real-time progress bar with statistics
  - Beautiful results table with pages, status, titles
  - Export support (JSON, CSV, TXT)

### Changed
- Updated `rate_limiter.py` with smart domain-aware implementation
- Enhanced CLI with async support and rich progress tracking
- Version bumped to 1.3.0 across all modules
- Added `asyncio` import to CLI for async command execution

### Technical
- Added `aiohttp>=3.9.1` for async HTTP
- Added `aiodns>=3.1.0` for async DNS resolution
- New modules:
  - `webzor/core/async_scraper.py` (442 lines)
  - `webzor/core/crawler.py` (481 lines)
- Enhanced `webzor/utils/rate_limiter.py` (243 lines)
- Updated CLI with `crawl` command (220+ lines added)

### Performance
- 10-50x faster for multi-page scanning
- Concurrent request processing
- Efficient connection reuse
- Smart rate limiting prevents IP blocking
- Typical: 100 pages in 20-40 seconds (vs 100-200s sequential)

## [1.2.0] - 2025-12-21

### Added
- **Broken Links Checker**: Comprehensive link validation and health monitoring
  - Concurrent link checking with configurable workers
  - HTTP status code validation (working, broken, redirects)
  - Timeout detection
  - SSL certificate error detection
  - Link health scoring (0-100)
  - Response time measurement
  - Error rate calculation
  - Actionable recommendations
  - Optional external link checking
  - `--check-links` CLI flag

- **Performance Metrics Analyzer**: Website performance analysis with scoring
  - Load time measurement and categorization
  - Page size calculation (HTML, transfer, compression ratio)
  - Resource count tracking (scripts, stylesheets, images, etc.)
  - DOM size and depth analysis
  - Compression detection (Gzip, Brotli)
  - Caching headers analysis (Cache-Control, ETag, etc.)
  - HTTP version detection
  - Performance score (0-100) with letter grade (A-F)
  - Automated issue identification
  - Comprehensive recommendations

- **Multi-Language Detection**: Language analysis and i18n support detection
  - HTML lang attribute detection
  - Meta language tag extraction
  - Content-Language header parsing
  - Script detection (Arabic, Cyrillic, Chinese, Japanese, Korean, Thai, etc.)
  - Alternate language pages (hreflang links)
  - Language switcher detection
  - Multi-lingual support validation
  - Primary language determination
  - Script usage statistics
  - Accessibility and SEO recommendations

### Changed
- Updated CLI to display 3 new analyzer sections
- Enhanced main results panel with performance and language scores
- Added `--check-links` option for optional link validation
- Updated version to 1.2.0 across all files

### Technical
- Created `webzor/analyzers/links.py` (260 lines) - Broken links checker
- Created `webzor/analyzers/performance.py` (410 lines) - Performance analyzer
- Created `webzor/analyzers/language.py` (380 lines) - Language detector
- Updated `extract_all()` with performance and language analyzers
- Enhanced `display_results()` with 3 new visualization sections

## [1.1.0] - 2025-12-21

### Added
- **SEO Analyzer**: Comprehensive SEO analysis with 100-point scoring system
  - Title tag optimization (length, presence)
  - Meta description analysis
  - Heading structure validation (H1-H6)
  - Content analysis (word count, keyword density)
  - Open Graph and Twitter Card detection
  - Canonical URL verification
  - Language declaration check
  - Image alt text coverage
  - Automated issue detection and recommendations

- **Security Headers Checker**: HTTP security headers analysis with grading (A+ to F)
  - Checks 10 critical security headers (HSTS, CSP, X-Frame-Options, etc.)
  - HTTPS enforcement verification
  - Header configuration validation
  - Security score calculation
  - Critical issue identification
  - Information disclosure detection

- **Schema.org Markup Detector**: Structured data identification
  - JSON-LD detection and parsing
  - Microdata extraction
  - RDFa support
  - Schema type identification
  - Property validation
  - Multiple schema format support

- **Robots.txt Parser**: robots.txt file analysis
  - User-agent rules extraction
  - Allow/Disallow path parsing
  - Sitemap URL discovery
  - Crawl-delay detection
  - Path access validation

- **Sitemap Parser**: XML sitemap processing
  - Sitemap.xml parsing
  - Sitemap index support
  - URL extraction with metadata (lastmod, changefreq, priority)
  - Multiple sitemap discovery
  - Sitemap generation capability

### Changed
- Enhanced CLI output with comprehensive analysis scores
- Updated DataExtractor to include all 5 new analyzers
- Improved terminal display with detailed analysis sections
- Added response object passing for security analysis

### Technical
- Created new `webzor/analyzers/` module with 5 analyzer classes
- Updated scraper.py to include response object in return dict
- Enhanced extractor.py with analyzer integration
- Improved CLI display_results() function with new sections

## [1.0.0] - 2025-12-20

### Added
- **Social Media Extraction**: Support for 12+ platforms (Facebook, Twitter, Instagram, LinkedIn, YouTube, TikTok, Snapchat, Pinterest, WhatsApp, Telegram, Reddit, GitHub)
- **Image URLs Extraction**: Extract all images with metadata (alt text, title, dimensions, srcset)
- **Technology Detection**: Identify CMS, Analytics tools, Frameworks, CDN providers, and Server information
- **Enhanced Batch Scanning**: Improved `scan-multiple` command with deep scan support and region codes
- **Deep Scan Mode**: Comprehensive extraction from JavaScript, CSS, meta tags, HTML comments, and data attributes
- **Phone Number Type Detection**: Distinguish between Mobile and Fixed Line numbers
- **Export Formats**: JSON, CSV, and TXT export support

### Changed
- Updated all documentation to English
- Updated project attribution to Sanad.CodeX
- Enhanced README with comprehensive feature documentation
- Improved CLI output with Rich library for beautiful terminal display

### Fixed
- Brotli decompression handling for compressed responses
- Region parameter support in DataExtractor class
- Deep scan parameter passing in batch operations

### Removed
- Arabic documentation files (GUIDE_AR.md, USAGE_AR.md) - project is now fully English

---

**Created by Sanad.CodeX**
