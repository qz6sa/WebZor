# 🎯 Webzor - Professional Web Analysis & Metadata Extraction Tool

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-production_ready-brightgreen.svg)]()
[![Version](https://img.shields.io/badge/version-1.4.0-orange.svg)]()

> The ultimate all-in-one web analysis tool for developers, SEO specialists, security researchers, and digital marketers.

Extract comprehensive website metadata, analyze SEO factors, check security headers, detect structured data, parse robots.txt and sitemaps, measure performance, detect languages, check broken links, **crawl entire websites with async/concurrent scanning**, **analyze domain trust with WHOIS**, **assess content quality with AI**, and **compare with competitors** - all with beautiful terminal output and multiple export formats.

**Created by Sanad.CodeX**

---

## 🌟 What Makes Webzor Special?

- **🚀 Async/Concurrent Scanning**: 10-50x faster with parallel requests and connection pooling
- **🕷️ Full Website Crawler**: Analyze entire websites with depth control and smart rate limiting
- **🔍 WHOIS Domain Analysis**: Trust scoring, SSL validation, domain age, expiration tracking (NEW v1.4.0!)
- **🤖 AI Content Analysis**: NLP-powered readability, sentiment, topics, keyword density (NEW v1.4.0!)
- **🏆 Competitor Comparison**: Multi-site benchmarking with gap analysis and opportunities (NEW v1.4.0!)
- **17 Analysis Dimensions**: From basic data extraction to advanced SEO, security, performance, and intelligence
- **Deep Scan Mode**: Extract data from JavaScript, CSS, meta tags, comments, and hidden sources
- **Smart Rate Limiting**: Per-domain throttling with robots.txt respect and adaptive backoff
- **Beautiful CLI**: Stunning terminal output with colors, tables, and real-time progress bars
- **Batch Processing**: Analyze hundreds of websites automatically
- **Export Anywhere**: JSON, CSV, and TXT formats for any workflow
- **Production Ready**: Thoroughly tested on major websites (GitHub, Stack Overflow, Amazon)
- **Enterprise Features**: $158-548/month worth of competitive intelligence tools for free

---
- ⚡ **Async Scraping**: High-performance concurrent HTTP requests with connection pooling
- 🕷️ **Website Crawler**: Full site analysis with depth control (BFS traversal)
- 🎯 **Smart Rate Limiting**: Per-domain limits, robots.txt parsing, adaptive throttling
- 📊 **Real-time Progress**: Live statistics with Rich progress bars
- 🗺️ **Sitemap Integration**: Auto-parse and crawl from sitemap.xml

### 🔍 Competitive Intelligence (NEW v1.4.0!)
- 🌐 **WHOIS Analysis**: Domain registration, age, SSL certificates, trust scoring (0-100)
- 🤖 **AI Content Analysis**: Readability scoring, sentiment analysis, topic extraction, keyword density
- 🏆 **Competitor Comparison**: Multi-site benchmarking with SEO, performance, security, and content metrics
- 📊 **Gap Analysis**: Identify areas where competitors outperform you
- 💡 **Opportunity Detection**: Actionable recommendations based on competitor analysis
- 🎯 **Overall Scoring**: Weighted scoring system (SEO 30%, Performance 25%, Security 20%, Trust 15%, Content 10%)th connection pooling
- 🕷️ **Website Crawler**: Full site analysis with depth control (BFS traversal)
- 🎯 **Smart Rate Limiting**: Per-domain limits, robots.txt parsing, adaptive throttling
- 📊 **Real-time Progress**: Live statistics with Rich progress bars
- 🗺️ **Sitemap Integration**: Auto-parse and crawl from sitemap.xml

### 📊 Website Analysis
- 🎯 **SEO Analyzer**: Comprehensive SEO scoring (Title, Meta, Headings, Content, Open Graph)
- 🔒 **Security Headers**: Check HTTP security headers with scoring (HSTS, CSP, X-Frame-Options, etc.)
- 📋 **Schema.org Detector**: Identify structured data (JSON-LD, Microdata, RDFa)
- 🤖 **Robots.txt Parser**: Parse and analyze robots.txt files
- 🗺️ **Sitemap Parser**: Parse XML sitemaps and sitemap indexes
- ⚡ **Performance Metrics**: Load time, page size, resources, compression, caching analysis
- 🛠️ **Technologies**: CMS, Analytics, Frameworks, CDN, and Server detection

### � Website Analysis
- 🎯 **SEO Analyzer**: Comprehensive SEO scoring (Title, Meta, Headings, Content, Open Graph)
- 🔒 **Security Headers**: Check HTTP security headers with scoring (HSTS, CSP, X-Frame-Options, etc.)
- 📋 **Schema.org Detector**: Identify structured data (JSON-LD, Microdata, RDFa)
- 🤖 **Robots.txt Parser**: Parse and analyze robots.txt files
- 🗺️ **Sitemap Parser**: Parse XML sitemaps and sitemap indexes- ⚡ **Performance Metrics**: Load time, page size, resources, compression, caching analysis
- 🔗 **Broken Links Checker**: Validate all links for HTTP errors, redirects, and timeouts
- 🌍 **Language Detection**: Multi-language support, hreflang tags, and language switcher detection
### �🚀 Advanced Capabilities
- 🔥 **Deep Scan Mode**: Extract from JavaScript, CSS, meta tags, comments, and more
- ⚡ **Batch Processing**: Scan multiple URLs from a file
- 🛡️ **Cloudflare Bypass**: Built-in protection bypass
- 📊 **Export Formats**: JSON, CSV, and TXT output
- 🎨 **Beautiful CLI**: Colorful terminal output with Rich library
- ⏱️ **Rate Limiting**: Configurable delays to respect servers
- 🔄 **Retry Logic**: Automatic retries with exponential backoff
- 📝 **Comprehensive Logging**: Debug and track all operations- 🧠 **NLP Integration**: TextBlob and NLTK for advanced content analysis
- 🔐 **SSL Validation**: Certificate checking and expiration tracking
## 📦 Installation

### Quick Install (Recommended)

```bash
pip install webzor
```

### Installation on Kali Linux

Kali Linux comes with Python pre-installed. Follow these steps:

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python and pip if needed
sudo apt install python3 python3-pip python3-venv -y

# Clone the repository
git clone https://github.com/qz6sa/webzor.git
cd webzor

# Create virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install Webzor
pip install -e .

# Or install with all dependencies
pip install -r requirements.txt

# Verify installation
webzor --help
```

### Installation on Other Linux Distributions

```bash
# Ubuntu/Debian
sudo apt install python3 python3-pip python3-venv -y

# Arch Linux
sudo pacman -S python python-pip

# Fedora/RHEL
sudo dnf install python3 python3-pip

# Clone and install
git clone https://github.com/qz6sa/webzor.git
cd webzor
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Installation on Windows

```bash
# Clone the repository
git clone https://github.com/qz6sa/webzor.git
cd webzor

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install
pip install -e .
```

### From Source (Development)

```bash
# Clone the repository
git clone https://github.com/qz6sa/webzor.git
cd webzor

# Install in development mode
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

## 🚀 Quick Start

### Basic Usage

```bash
# Scan a single URL (standard mode)
webzor scan https://example.com

# 🔥 DEEP SCAN - Extract comprehensive data
webzor scan https://example.com --deep

# Scan with region code for phone numbers
webzor scan https://example.com --deep --region JO

# Check broken links (takes longer)
webzor scan https://example.com --deep --check-links

# Export results to JSON
webzor scan https://example.com --export json --output results.json

# Export to CSV
webzor scan https://example.com --export csv --output results.csv
```

### 🕷️ Website Crawling (NEW v1.3.0!)

```bash
# Crawl entire website (default: depth=2, 50 pages)
webzor crawl https://example.com

# Deep crawl with custom limits
webzor crawl https://example.com --max-depth 3 --max-pages 100

# Fast crawl with high concurrency
webzor crawl https://example.com --concurrent 20 --max-pages 200

# Crawl with custom rate limiting
webzor crawl https://example.com --rate-limit 0.5 --max-depth 4

# Follow external links
webzor crawl https://example.com --follow-external

# Export crawl results
webzor crawl https://example.com --export json --output crawl_results.json

# Full power: Deep crawl with all options
webzor crawl https://example.com \
  --max-depth 5 \
  --max-pages 500 \
  --concurrent 15 \
  --rate-limit 1.0 \
  --export json \
  --output full_crawl.json \
  --verbose
```

### 🔍 Competitive Intelligence (NEW v1.4.0!)

```bash
# Get domain information and trust score
webzor whois https://example.com

# AI-powered content quality analysis
webzor analyze-content https://example.com

# Analyze with export
webzor analyze-content https://example.com --export json --output content_analysis.json

# Compare your site with competitors
webzor compare https://yoursite.com https://competitor1.com https://competitor2.com

# Deep competitor analysis (includes AI content analysis - slower)
webzor compare https://yoursite.com https://comp1.com https://comp2.com --deep

# Compare with export
webzor compare https://yoursite.com https://comp1.com --export json --output comparison.json

# Verbose mode for detailed logging
webzor compare https://yoursite.com https://comp1.com --deep --verbose
```

### Batch Scanning

```bash
# Create a file with URLs (one per line)
echo "https://example.com" > urls.txt
echo "https://another-site.com" >> urls.txt

# Scan all URLs with deep scan and export
webzor scan-multiple urls.txt --deep --region JO --export json --output-dir ./results
```

### Advanced Usage

```bash
# Deep scan with all features + export
webzor scan https://example.com --deep --region US --check-links --export json --output full_results.json --verbose

# Batch scan with rate limiting
webzor scan-multiple urls.txt --deep --delay 2.0 --export json

# Use Cloudflare bypass (for single scan)
webzor scan https://protected-site.com --cloudflare

# Enable logging to file
webzor scan https://example.com --log debug.log --verbose

# Ignore robots.txt (not recommended, use carefully)
webzor crawl https://example.com --no-robots
```

### 🔥 Deep Scan Mode

Deep scan mode provides **significantly more comprehensive** extraction:

**Standard Mode** extracts:
- Links from `<a>` tags
- Basic email/phone detection

**Deep Scan Mode** extracts from:
- All HTML tags (`<img>`, `<script>`, `<link>`, `<iframe>`, `<video>`, `<source>`, etc.)
- JavaScript code and inline scripts
- CSS files and inline styles
- Meta tags and data attributes (`data-*`)
- HTML comments
- Plain text URLs
- Obfuscated emails (e.g., "user [at] domain [dot] com")
- Multiple phone number formats with type detection
- Image srcset attributes for responsive images
- Social media profile URLs across 12+ platforms
- Technology stack from HTML, headers, and scripts

**Example Results:**
```
Standard Scan: 60 links, 1 email, 1 phone
Deep Scan:     217 links, 1 email, 1 phone (with type detection)
```
WHOIS Domain Analysis (NEW v1.4.0!)

```bash
webzor whois https://example.com
```

Output:
```
🔍 WHOIS Lookup
URL: https://example.com

📊 Domain Information
╭─────────────┬──────────────────────────────────────────────╮
│ Domain      │ example.com                                  │
│ Registrar   │ RESERVED-Internet Assigned Numbers Authority │
│ Country     │ US                                           │
╰─────────────┴──────────────────────────────────────────────╯

📅 Domain Age
╭───────────────────┬───────────────────╮
│ Created           │ 1995-08-14        │
│ Age               │ 30 years, 4 months│
│ Total Days        │ 11086             │
│ Days Until Expiry │ 235               │
╰───────────────────┴───────────────────╯

🔒 SSL Certificate
╭────────────────┬─────────────╮
│ Status         │ ✅ Valid    │
│ Days Remaining │ 85          │
╰────────────────┴─────────────╯

⭐ Trust Score: 80/100
```

### Example 2: AI Content Analysis (NEW v1.4.0!)

```bash
webzor analyze-content https://quotes.toscrape.com
```

Output:
```
🤖 AI Content Analysis
URL: https:/5quotes.toscrape.com

📊 Text Statistics
╭─────────────────────┬──────╮
│ Words               │  272 │
│ Sentences           │    6 │
│ Avg Word Length     │  5.0 │
╰─────────────────────┴──────╯

📖 Readability
╭─────────────────────┬───────────────────────╮
│ Flesch Reading Ease │ 28.3                  │
│ Reading Level       │ Very Difficult        │
│ Grade Level         │ 20.6                  │
╰─────────────────────┴───────────────────────╯

😊 Sentiment Analysis
╭──────────────┬────────────────────╮
│ Tone         │ Neutral, Subjective│
│ Polarity     │ 58.3%              │
╰──────────────┴────────────────────╯

⭐ Content Quality: 40/100 (Grade F)

🔑 Top Keywords
  tags (3.22%), life (1.17%), inspirational (1.17%)

💡 Recommendations
  📝 Content is short (272 words). Aim for 1000+ words.
  📖 Content is difficult to read. Simplify language.
```

### Example 3: Competitor Comparison (NEW v1.4.0!)

```bash
webzor compa6e https://yoursite.com https://competitor1.com https://competitor2.com
```

Output:
```
🏆 COMPETITOR ANALYSIS

📊 Overall Scores
╭─────────────────────────┬────────╮
│ 🥇 Your Site            │ 75/100 │
│ 🥈 competitor1.com      │ 68/100 │
│ 🥉 competitor2.com      │ 62/100 │
╰─────────────────────────┴────────╯

🎯 SEO Comparison
Your Score: 82/100
Best Competitor: 75/100
Your Ranking: #1 of 3

⚡ Performance Comparison
Your Score: 70/100
Best Competitor: 85/100
Your Ranking: #3 of 3

⚠️ Areas for Improvement
  🔴 Performance: Your load time (3.2s) vs best (1.8s)
  🟡 Security: Missing HSTS header

💡 Opportunities
  💡 Improve page load time by optimizing images
  💡 Add security headers to match competitors
```

### Example 4: 
### Batch Scanning

```bash
# Create a file with URLs (one per line)
# urls.txt:
# https://example.com
# https://example.org
# https://example.net

# Scan multiple URLs
webzor scan-multiple urls.txt

# Async scanning with custom concurrency
webzor scan-multiple urls.txt --async --max-concurrent 10

# Export all results
webzor scan-multiple urls.txt --export json --output-dir ./results

# With rate limiting
webzor scan-multiple urls.txt --delay 2.0
```

## 📖 Usage Examples

### Example 1: Basic Scan

```bash
webzor scan https://example.com
```

Output:
```
╭─────────────────────── webzor Results ───────────────────────╮
│ URL: https://example.com                                       │
│ Status: ✓ Success (200)                                       │
│ Time: 1.23s                                                   │
│                                                               │
│ 📎 Links Found: 45                                            │
│ 📧 Emails Found: 3                                            │
│ 📞 Phones Found: 2                                            │
╰───────────────────────────────────────────────────────────────╯
```

### Example 2: Export to JSON

```bash
webzor scan https://example.com --export json --output data.json
```

Output JSON structure:
```json
{
  "metadata": {
    "exported_at": "2025-12-20T10:30:00",
    "tool": "webzor",
    "version": "1.0.0"
  },
  "results": {
    "url": "https://example.com",
    "status": "success",
    "links": {
      "internal": ["https://example.com/page1", "..."],
      "external": ["https://external.com", "..."],
      "all": ["..."]
    },
    "emails": ["info@example.com", "support@example.com"],
    "phones": [
      {
        "raw": "+1-555-123-4567",
        "formatted": "+1 555-123-4567",
        "country_code": "+1",
        "national": "(555) 123-4567"
      }
    ]
  }
}
```

### Example 3: Batch Processing

```bash
# Create urls.txt
echo "https://example.com" > urls.txt
echo "https://example.org" >> urls.txt

# Scan all URLs asynchronously
webzor scan-multiple urls.txt --async --export json --output-dir results/
```

## 🛠️ Development

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/qz6sa/webzor.git
cd webzor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev]"
```

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=webzor --cov-report=html

# Run specific test file
pytest tests/test_scraper.py

# Run with verbose output
pytest -v
```

### Code Quality

```bash
# Format code with Black
black webzor/

# Sort imports
isort webzor/

# Lint with Flake8
flake8 webzor/

# Type checking with MyPy
mypy webzor/
```

## 📋 Requirements

- Python 3.8+
- See [requirements.txt](requirements.txt) for all dependencies

## 🏗️ Project Structure

```
webzor/
├── webzor/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── scraper.py      # HTTP scraping engine
│   │   ├── extractor.py    # Data extraction logic
│   │   └── parser.py       # HTML parsing
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── validators.py   # Input validation
│   │   ├── logger.py       # Logging setup
│   │   └── rate_limiter.py # Rate limiting
│   ├── exporters/
│   │   ├── __init__.py
│   │   ├── json_exporter.py
│   │   ├── csv_exporter.py
│   │   └── txt_exporter.py
│   └── cli.py              # CLI interface
├── tests/
│   ├── __init__.py
│   ├── test_scraper.py
│   ├── test_extractor.py
│   └── test_validators.py
├── setup.py
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── LICENSE
└── .gitignore
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/) for HTML parsing
- [Rich](https://github.com/Textualize/rich) for beautiful terminal output
- [Click](https://click.palletsprojects.com/) for CLI framework
- [phonenumbers](https://github.com/daviddrysdale/python-phonenumbers) for phone number parsing

## 📞 Support

For issues, questions, or contributions, please visit the [GitHub repository](https://github.com/qz6sa/webzor).

## 🗺️ Roadmap

### Completed ✅
- [x] Async/concurrent scanning (v1.3.0)
- [x] Website crawler with depth control (v1.3.0)
- [x] Robots.txt respect (v1.3.0)
- [x] WHOIS domain analysis (v1.4.0)
- [x] AI-powered content analysis (v1.4.0)
- [x] Competitor comparison (v1.4.0)

### Planned 🚧
- [ ] Accessibility checker (WCAG compliance)
- [ ] Mobile-friendly checker (responsive design)
- [ ] Screenshot and visual analysis
- [ ] Deep technology stack detection
- [ ] Content gap analysis
- [ ] Backlink checker (with external API)
- [ ] Add support for JavaScript-rendered pages (Selenium/Playwright)
- [ ] Add proxy support
- [ ] Create web interface
- [ ] Add more export formats (XML, Excel, PDF)
- [ ] Database storage support
- [ ] API endpoint extraction

---

Made with ❤️ by **Sanad.CodeX**
