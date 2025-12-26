"""
CLI interface for Webzor using Click and Rich.

This module provides the command-line interface for the Webzor tool.
"""

import click
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.live import Live
from rich.layout import Layout
from rich import box
import sys

from webzor.core.scraper import Scraper
from webzor.core.parser import HTMLParser
from webzor.core.extractor import DataExtractor
from webzor.exporters.json_exporter import JSONExporter
from webzor.exporters.csv_exporter import CSVExporter
from webzor.exporters.txt_exporter import TXTExporter
from webzor.utils.logger import setup_logger
from webzor.utils.validators import (
    sanitize_url, validate_export_format, load_urls_from_file
)
from webzor.utils.rate_limiter import RateLimiter

console = Console()
__version__ = "1.4.0"


@click.group()
@click.version_option(version=__version__, prog_name="Webzor")
def cli():
    """
    🎯 Webzor - Professional Web Metadata Extractor
    
    Extract links, emails, phone numbers, social media profiles, images, and technology stack from websites.
    
    Created by Sanad.CodeX
    """
    pass


@cli.command()
@click.argument('url')
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format (json, csv, txt)')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
@click.option('--region', '-r', default=None, help='Region code for phone numbers (e.g., US, GB, JO)')
@click.option('--cloudflare', is_flag=True, help='Use Cloudflare bypass')
@click.option('--timeout', '-t', default=10, help='Request timeout in seconds')
@click.option('--deep', '-d', is_flag=True, help='Enable deep scan for more thorough extraction')
@click.option('--check-links', is_flag=True, help='Check all links for broken status (slower)')
def scan(url: str, export: Optional[str], output: Optional[str], verbose: bool,
         log: Optional[str], region: Optional[str], cloudflare: bool, timeout: int, deep: bool,
         check_links: bool):
    """
    Scan a single URL and extract metadata.
    
    Example: Webzor scan https://example.com --deep
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Sanitize URL
    url = sanitize_url(url)
    if not url:
        console.print("[bold red]❌ Invalid URL provided[/bold red]")
        sys.exit(1)

    scan_mode = "[bold yellow]🔍 DEEP SCAN MODE[/bold yellow]" if deep else "[bold cyan]🔍 Standard Scan[/bold cyan]"
    console.print(f"\n{scan_mode}")
    console.print(f"[bold cyan]URL:[/bold cyan] {url}\n")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            # Fetch the page
            task = progress.add_task("Fetching page...", total=None)
            scraper = Scraper(timeout=timeout, use_cloudscraper=cloudflare)
            response = scraper.fetch(url)
            progress.update(task, completed=True)

            if not response or not response['success']:
                error_msg = response.get('error', 'Unknown error') if response else 'Failed to fetch'
                console.print(f"[bold red]❌ Error: {error_msg}[/bold red]")
                sys.exit(1)

            # Parse HTML
            task = progress.add_task("Parsing HTML...", total=None)
            parser = HTMLParser()
            soup = parser.parse(response['content'])
            progress.update(task, completed=True)

            if not soup:
                console.print("[bold red]❌ Failed to parse HTML[/bold red]")
                sys.exit(1)

            # Extract data with deep scan option
            scan_description = "Deep scanning..." if deep else "Extracting data..."
            if check_links:
                scan_description += " (checking links...)"
            task = progress.add_task(scan_description, total=None)
            extractor = DataExtractor(url, deep_scan=deep)
            data = extractor.extract_all(soup, region=region, headers=response.get('headers', {}),
                                       response=response['response'], html_content=response['content'],
                                       response_data=response, check_links=check_links)
            progress.update(task, completed=True)

        # Display results
        display_results(url, data, response, deep_scan=deep, check_links=check_links)

        # Export if requested
        if export:
            export_data = {
                'url': url,
                'status': 'success',
                'status_code': response['status_code'],
                'elapsed': response['elapsed'],
                'deep_scan': deep,
                **data
            }
            
            success = export_results(export_data, export, output)
            if success:
                console.print(f"\n[bold green]✅ Exported to {output or 'output.' + export}[/bold green]")

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Interrupted by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command(name='scan-multiple')
@click.argument('file', type=click.Path(exists=True))
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format')
@click.option('--output-dir', '-o', type=click.Path(), default='output',
              help='Output directory')
@click.option('--deep', is_flag=True, help='Enable deep scan mode')
@click.option('--region', '-r', default=None, help='Region code for phone numbers (e.g., JO, US, GB)')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
@click.option('--delay', '-d', default=1.0, help='Delay between requests (seconds)')
def scan_multiple(file: str, export: Optional[str], output_dir: str, deep: bool, region: Optional[str],
                  verbose: bool, log: Optional[str], delay: float):
    """
    Scan multiple URLs from a file (batch mode).
    
    The file should contain one URL per line.
    
    Example: Webzor scan-multiple urls.txt --deep --export json --region JO
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Load URLs
    console.print(f"\n[bold cyan]📂 Loading URLs from:[/bold cyan] {file}\n")
    urls = load_urls_from_file(file)

    if not urls:
        console.print("[bold red]❌ No valid URLs found in file[/bold red]")
        sys.exit(1)

    scan_mode = "[yellow]DEEP SCAN[/yellow]" if deep else "[blue]Standard[/blue]"
    console.print(f"[bold green]✅ Found {len(urls)} URLs to scan[/bold green] (Mode: {scan_mode})\n")

    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Setup scraper and rate limiter
    scraper = Scraper()
    rate_limiter = RateLimiter(delay=delay)

    results_summary = {
        'success': 0,
        'failed': 0,
        'total_links': 0,
        'total_emails': 0,
        'total_phones': 0
    }

    with Progress(console=console) as progress:
        task = progress.add_task("[cyan]Scanning URLs...", total=len(urls))

        for i, url in enumerate(urls, 1):
            try:
                # Rate limiting
                rate_limiter.wait()

                # Fetch
                response = scraper.fetch(url)
                process_single_result(url, response, export, output_dir, results_summary, deep, region)

                progress.update(task, advance=1)

            except Exception as e:
                console.print(f"[red]❌ Error scanning {url}: {e}[/red]")
                results_summary['failed'] += 1
                progress.update(task, advance=1)

    # Display comprehensive summary
    console.print("\n" + "="*60)
    console.print(f"[bold cyan]📊 Batch Scan Complete![/bold cyan]")
    console.print("="*60 + "\n")
    
    summary_table = Table(show_header=False, box=box.ROUNDED)
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Value", style="green bold")
    
    summary_table.add_row("✅ Successful Scans", str(results_summary['success']))
    summary_table.add_row("❌ Failed Scans", str(results_summary['failed']))
    summary_table.add_row("📎 Total Links Extracted", str(results_summary['total_links']))
    summary_table.add_row("📧 Total Emails Found", str(results_summary['total_emails']))
    summary_table.add_row("📞 Total Phones Found", str(results_summary['total_phones']))
    
    console.print(summary_table)
    
    if export:
        console.print(f"\n[bold green]💾 Results exported to:[/bold green] {output_dir}/")
        console.print(f"[dim]Format: {export.upper()}[/dim]\n")


@cli.command()
@click.argument('url')
@click.option('--max-depth', '-d', default=2, help='Maximum crawl depth (default: 2)')
@click.option('--max-pages', '-p', default=50, help='Maximum pages to crawl (default: 50)')
@click.option('--concurrent', '-c', default=10, help='Concurrent requests limit (default: 10)')
@click.option('--rate-limit', '-r', default=1.0, help='Delay between requests in seconds (default: 1.0)')
@click.option('--follow-external', is_flag=True, help='Follow external links (default: internal only)')
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format (json, csv, txt)')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
@click.option('--no-robots', is_flag=True, help='Ignore robots.txt (not recommended)')
def crawl(url: str, max_depth: int, max_pages: int, concurrent: int, rate_limit: float,
          follow_external: bool, export: Optional[str], output: Optional[str],
          verbose: bool, log: Optional[str], no_robots: bool):
    """
    🕷️ Crawl entire website and extract data from all pages.
    
    This command crawls a website starting from the given URL, following links
    up to the specified depth, and respecting rate limits and robots.txt.
    
    Example: webzor crawl https://example.com --max-depth 3 --max-pages 100
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Sanitize URL
    url = sanitize_url(url)
    if not url:
        console.print("[bold red]❌ Invalid URL provided[/bold red]")
        sys.exit(1)

    # Display crawl configuration
    console.print("\n[bold cyan]🕷️ WEBSITE CRAWLER[/bold cyan]")
    console.print("="*60 + "\n")
    
    config_table = Table(show_header=False, box=box.SIMPLE)
    config_table.add_column("Setting", style="cyan")
    config_table.add_column("Value", style="yellow")
    
    config_table.add_row("🌐 Start URL", url)
    config_table.add_row("📊 Max Depth", str(max_depth))
    config_table.add_row("📄 Max Pages", str(max_pages))
    config_table.add_row("⚡ Concurrent", str(concurrent))
    config_table.add_row("⏱️ Rate Limit", f"{rate_limit}s")
    config_table.add_row("🔗 External Links", "Yes" if follow_external else "No")
    config_table.add_row("🤖 Respect robots.txt", "No" if no_robots else "Yes")
    
    console.print(config_table)
    console.print("\n")

    try:
        # Import async crawler
        from webzor.core.crawler import WebCrawler
        
        # Create crawler
        crawler = WebCrawler(
            start_url=url,
            max_depth=max_depth,
            max_pages=max_pages,
            concurrent_limit=concurrent,
            follow_external=follow_external,
            respect_robots=not no_robots,
            rate_limit_delay=rate_limit
        )

        # Progress tracking
        crawl_progress = {
            'current': 0,
            'total': 0,
            'message': 'Initializing...'
        }

        def update_progress(current: int, total: int, message: str):
            crawl_progress['current'] = current
            crawl_progress['total'] = total
            crawl_progress['message'] = message

        crawler.set_progress_callback(update_progress)

        # Run crawler with progress display
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console
        ) as progress:
            task = progress.add_task(
                f"[cyan]Crawling {url}...",
                total=max_pages
            )

            # Run async crawler
            async def run_crawl():
                results = await crawler.crawl()
                return results

            # Execute crawler
            results = asyncio.run(run_crawl())
            
            # Update final progress
            progress.update(task, completed=max_pages)

        # Get statistics
        stats = crawler.get_statistics()
        
        # Display results summary
        console.print("\n[bold green]✅ Crawl Complete![/bold green]\n")
        
        results_table = Table(title="📊 Crawl Statistics", box=box.ROUNDED)
        results_table.add_column("Metric", style="cyan")
        results_table.add_column("Value", style="green bold", justify="right")
        
        results_table.add_row("Pages Crawled", str(stats['pages_crawled']))
        results_table.add_row("Pages Queued", str(stats['pages_queued']))
        results_table.add_row("Pages Failed", str(stats['pages_failed']))
        results_table.add_row("Links Found", str(stats['links_found']))
        results_table.add_row("Duration", f"{stats.get('duration', 0):.1f}s")
        results_table.add_row("Pages/Second", f"{stats.get('pages_per_second', 0):.2f}")
        results_table.add_row("Success Rate", f"{stats.get('success_rate', 0):.1f}%")
        
        console.print(results_table)
        console.print()

        # Display sample of crawled pages
        if results:
            pages_table = Table(title="🔍 Sample Pages", box=box.SIMPLE, show_lines=True)
            pages_table.add_column("URL", style="cyan", no_wrap=False, max_width=50)
            pages_table.add_column("Status", justify="center")
            pages_table.add_column("Title", max_width=30)
            pages_table.add_column("Links", justify="right")
            pages_table.add_column("Time", justify="right")
            
            # Show first 10 pages
            for result in results[:10]:
                status_color = "green" if result['status'] == 200 else "red"
                status_text = f"[{status_color}]{result['status']}[/{status_color}]" if result['status'] else "[dim]N/A[/dim]"
                title = result['title'][:27] + "..." if result['title'] and len(result['title']) > 30 else result['title'] or "[dim]No title[/dim]"
                
                pages_table.add_row(
                    result['url'][:47] + "..." if len(result['url']) > 50 else result['url'],
                    status_text,
                    title,
                    str(len(result['links'])),
                    f"{result['load_time']:.2f}s"
                )
            
            if len(results) > 10:
                pages_table.add_row(
                    f"[dim]... and {len(results) - 10} more pages[/dim]",
                    "", "", "", ""
                )
            
            console.print(pages_table)
            console.print()

        # Display failed URLs if any
        failed = crawler.get_failed_urls()
        if failed:
            console.print(f"[bold yellow]⚠️ Failed URLs ({len(failed)}):[/bold yellow]")
            for result in failed[:5]:
                console.print(f"  • {result['url'][:60]}... - {result['error']}")
            if len(failed) > 5:
                console.print(f"  [dim]... and {len(failed) - 5} more failed URLs[/dim]")
            console.print()

        # Export results if requested
        if export and output:
            console.print(f"[cyan]💾 Exporting results to {output}...[/cyan]")
            
            # Prepare export data
            export_data = {
                'start_url': url,
                'configuration': {
                    'max_depth': max_depth,
                    'max_pages': max_pages,
                    'concurrent_limit': concurrent,
                    'rate_limit': rate_limit,
                    'follow_external': follow_external
                },
                'statistics': stats,
                'pages': results,
                'failed_urls': failed,
                'internal_links': crawler.get_internal_links(),
                'external_links': crawler.get_external_links() if follow_external else []
            }
            
            success = export_results(export_data, export, output)
            if success:
                console.print(f"[bold green]✅ Results exported to: {output}[/bold green]\n")
            else:
                console.print(f"[bold red]❌ Failed to export results[/bold red]\n")

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️ Crawl interrupted by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


def process_single_result(url: str, response: dict, export: Optional[str],
                          output_dir: str, results_summary: dict, deep: bool = False, region: Optional[str] = None):
    """Process a single scan result."""
    if response['success']:
        parser = HTMLParser()
        soup = parser.parse(response['content'])
        
        if soup:
            extractor = DataExtractor(url, deep_scan=deep, region=region)
            # Pass headers for technology detection
            headers = response.get('headers', {})
            data = extractor.extract_all(soup, headers=headers)
            
            if export:
                # Generate filename from URL
                from urllib.parse import urlparse
                domain = urlparse(url).netloc.replace('.', '_')
                output_file = Path(output_dir) / f"{domain}.{export}"
                
                export_data = {
                    'url': url,
                    'status': 'success',
                    **data
                }
                export_results(export_data, export, str(output_file))
            
            # Update summary counts
            results_summary['success'] += 1
            links_count = len(data['links'].get('all', [])) if isinstance(data['links'], dict) else 0
            results_summary['total_links'] += links_count
            results_summary['total_emails'] += len(data.get('emails', []))
            results_summary['total_phones'] += len(data.get('phones', []))
        else:
            results_summary['failed'] += 1
    else:
        results_summary['failed'] += 1


def display_results(url: str, data: dict, response: dict, deep_scan: bool = False, check_links: bool = False):
    """Display extraction results in a beautiful format."""
    # Create results panel
    links_count = len(data['links'].get('all', [])) if isinstance(data['links'], dict) else 0
    internal_count = len(data['links'].get('internal', [])) if isinstance(data['links'], dict) else 0
    external_count = len(data['links'].get('external', [])) if isinstance(data['links'], dict) else 0
    emails_count = len(data['emails'])
    phones_count = len(data['phones'])

    # Main info panel
    scan_mode_badge = "🔥 DEEP SCAN" if deep_scan else "🔍 Standard"
    
    # Get new data counts
    social_count = sum(len(v) for v in data.get('social_media', {}).values())
    images_count = len(data.get('images', []))
    tech_count = sum(len(v) for v in data.get('technologies', {}).values())
    
    # Get analyzer counts
    seo_score = data.get('seo', {}).get('score', 0)
    security_score = data.get('security', {}).get('score', 0)
    schema_count = data.get('schema', {}).get('total_schemas', 0)
    performance_score = data.get('performance', {}).get('score', 0)
    language_count = data.get('language', {}).get('total_languages', 0)
    
    info_text = f"""[bold]URL:[/bold] {url}
[bold]Status:[/bold] ✓ Success ([green]{response['status_code']}[/green])
[bold]Time:[/bold] {response['elapsed']:.2f}s
[bold]Mode:[/bold] {scan_mode_badge}

[bold yellow]📊 Extraction Results:[/bold yellow]
📎 [bold cyan]Links:[/bold cyan] {links_count} ([yellow]{internal_count}[/yellow] internal, [yellow]{external_count}[/yellow] external)
📧 [bold cyan]Emails:[/bold cyan] {emails_count}
📞 [bold cyan]Phones:[/bold cyan] {phones_count}
📱 [bold cyan]Social Media:[/bold cyan] {social_count}
🖼️  [bold cyan]Images:[/bold cyan] {images_count}
🛠️  [bold cyan]Technologies:[/bold cyan] {tech_count}

[bold yellow]🎯 Analysis Scores:[/bold yellow]
SEO: {seo_score}/100 | Security: {security_score}/100 | Performance: {performance_score}/100
Schema: {schema_count} | Languages: {language_count}"""

    panel = Panel(info_text, title="[bold]Webzor Results[/bold]", border_style="cyan", box=box.ROUNDED)
    console.print(panel)

    # Links table
    if links_count > 0:
        console.print("\n[bold cyan]📎 Links:[/bold cyan]")
        links_data = data['links']
        
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("Type", style="cyan", width=12)
        table.add_column("URL", style="white", overflow="fold")
        
        # Show more links if deep scan
        display_limit = 20 if deep_scan else 10
        
        for link in links_data.get('internal', [])[:display_limit]:
            table.add_row("Internal", link)
        for link in links_data.get('external', [])[:display_limit]:
            table.add_row("External", link)
        
        console.print(table)
        
        remaining = links_count - (display_limit * 2)
        if remaining > 0:
            console.print(f"[dim]... and {remaining} more links (use --export to save all)[/dim]")

    # Emails table
    if emails_count > 0:
        console.print("\n[bold cyan]📧 Email Addresses:[/bold cyan]")
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("#", style="dim", width=4)
        table.add_column("Email", style="green")
        
        for idx, email in enumerate(data['emails'], 1):
            table.add_row(str(idx), email)
        
        console.print(table)
    else:
        if deep_scan:
            console.print("\n[yellow]📧 No email addresses found[/yellow]")

    # Phones table
    if phones_count > 0:
        console.print("\n[bold cyan]📞 Phone Numbers:[/bold cyan]")
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("#", style="dim", width=4)
        table.add_column("Formatted", style="green")
        table.add_column("National", style="cyan")
        table.add_column("Country", style="yellow", width=10)
        table.add_column("Type", style="magenta", width=12)
        
        for idx, phone in enumerate(data['phones'], 1):
            table.add_row(
                str(idx),
                phone.get('formatted', phone.get('raw', '')),
                phone.get('national', 'N/A'),
                phone.get('country_code', 'N/A'),
                phone.get('type', 'Unknown')
            )
        
        console.print(table)
    else:
        if deep_scan:
            console.print("\n[yellow]📞 No phone numbers found[/yellow]")

    # Social Media table
    social_media = data.get('social_media', {})
    if social_media:
        console.print("\n[bold cyan]📱 Social Media Profiles:[/bold cyan]")
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("Platform", style="cyan", width=15)
        table.add_column("URL", style="green")
        
        for platform, urls in social_media.items():
            for url in urls[:3]:  # Show max 3 per platform
                table.add_row(platform.capitalize(), url)
        
        console.print(table)
        
        total_social = sum(len(v) for v in social_media.values())
        if total_social > 15:
            console.print(f"[dim]... showing first profiles (total: {total_social})[/dim]")

    # Images summary
    images = data.get('images', [])
    if images:
        console.print(f"\n[bold cyan]🖼️  Images:[/bold cyan] Found {len(images)} images")
        if deep_scan and len(images) <= 10:
            table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
            table.add_column("#", style="dim", width=4)
            table.add_column("URL", style="white", overflow="fold")
            table.add_column("Alt", style="yellow", width=30)
            
            for idx, img in enumerate(images[:10], 1):
                table.add_row(
                    str(idx),
                    img['url'][:80] + '...' if len(img['url']) > 80 else img['url'],
                    img.get('alt', '')[:30]
                )
            
            console.print(table)

    # Technologies
    technologies = data.get('technologies', {})
    if technologies:
        console.print("\n[bold cyan]🛠️  Detected Technologies:[/bold cyan]")
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("Category", style="cyan", width=15)
        table.add_column("Technology", style="green")
        
        for category, techs in technologies.items():
            for tech in techs:
                table.add_row(category.upper(), tech)
        
        console.print(table)

    # SEO Analysis
    seo = data.get('seo', {})
    if seo and seo.get('score') is not None:
        console.print(f"\n[bold cyan]🎯 SEO Analysis:[/bold cyan]")
        score = seo['score']
        score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
        console.print(f"[bold]Score:[/bold] [{score_color}]{score}/100[/{score_color}]")
        
        # Show key SEO info
        table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
        table.add_column("Element", style="cyan", width=20)
        table.add_column("Status", style="white")
        
        if seo.get('title'):
            status = "✓" if seo['title']['status'] == 'good' else "✗"
            table.add_row("Title", f"{status} {seo['title']['length']} chars")
        
        if seo.get('meta_description'):
            status = "✓" if seo['meta_description']['status'] == 'good' else "✗"
            table.add_row("Description", f"{status} {seo['meta_description']['length']} chars")
        
        if seo.get('headings'):
            h1_status = "✓" if seo['headings']['h1_status'] == 'good' else "✗"
            table.add_row("H1 Heading", f"{h1_status} {seo['headings']['counts']['h1']} found")
        
        if seo.get('content'):
            table.add_row("Content", f"{seo['content']['word_count']} words")
        
        console.print(table)
        
        if seo.get('issues'):
            console.print(f"\n[yellow]Issues:[/yellow] {len(seo['issues'])} found")
            for issue in seo['issues'][:3]:
                console.print(f"  • {issue}")

    # Schema.org
    schema = data.get('schema', {})
    if schema.get('has_schema'):
        console.print(f"\n[bold cyan]📋 Schema.org Markup:[/bold cyan]")
        console.print(f"Total Schemas: {schema['total_schemas']}")
        console.print(f"Types: {', '.join(schema['types'][:5])}")
        if len(schema['types']) > 5:
            console.print(f"  ... and {len(schema['types']) - 5} more")
        
        if schema.get('json_ld'):
            console.print(f"  • JSON-LD: {len(schema['json_ld'])} schemas")
        if schema.get('microdata'):
            console.print(f"  • Microdata: {len(schema['microdata'])} schemas")
        if schema.get('rdfa'):
            console.print(f"  • RDFa: {len(schema['rdfa'])} schemas")

    # Security Headers
    security = data.get('security', {})
    if security and 'score' in security:
        console.print(f"\n[bold cyan]🔒 Security Headers:[/bold cyan]")
        score = security['score']
        
        # Calculate grade
        from webzor.analyzers.security import SecurityHeadersChecker
        checker = SecurityHeadersChecker('')
        grade = checker.get_grade(score)
        
        score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
        console.print(f"[bold]Score:[/bold] [{score_color}]{score}/100[/{score_color}] (Grade: {grade})")
        console.print(f"HTTPS: {'✓' if security.get('https', {}).get('enabled') else '✗'}")
        console.print(f"Present: {len(security.get('present', {}))}/10 headers")
        
        if security.get('issues'):
            console.print(f"\n[red]Critical Issues:[/red] {len(security['issues'])}")
            for issue in security['issues'][:3]:
                console.print(f"  • {issue}")

    # Robots.txt
    robots = data.get('robots', {})
    if robots and robots.get('exists'):
        console.print(f"\n[bold cyan]🤖 Robots.txt:[/bold cyan]")
        console.print(f"Rules: {robots.get('rules_count', 0)}")
        console.print(f"User Agents: {len(robots.get('user_agents', []))}")
        console.print(f"Sitemaps: {len(robots.get('sitemaps', []))}")

    # Sitemap
    sitemap = data.get('sitemap', {})
    if sitemap and sitemap.get('exists'):
        console.print(f"\n[bold cyan]🗺️  Sitemap:[/bold cyan]")
        if sitemap.get('type') == 'urlset':
            console.print(f"URLs: {sitemap.get('url_count', 0)}")
        elif sitemap.get('type') == 'index':
            console.print(f"Sitemaps: {sitemap.get('sitemap_count', 0)}")

    # Performance Metrics
    performance = data.get('performance', {})
    if performance and 'score' in performance:
        console.print(f"\n[bold cyan]⚡ Performance Metrics:[/bold cyan]")
        score = performance['score']
        grade = performance.get('grade', 'F')
        score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
        console.print(f"[bold]Score:[/bold] [{score_color}]{score}/100[/{score_color}] (Grade: {grade})")
        
        # Load time
        load_time = performance.get('load_time', {})
        if load_time:
            status_icon = "✓" if load_time['status'] in ['excellent', 'good'] else "⚠"
            console.print(f"{status_icon} Load Time: {load_time['milliseconds']}ms ({load_time['status']})")
        
        # Page size
        page_size = performance.get('page_size', {})
        if page_size:
            console.print(f"  Page Size: {page_size['html_kb']:.1f} KB")
        
        # Resources
        resources = performance.get('resource_count', {})
        if resources:
            console.print(f"  Resources: {resources['total_external']} external files")
        
        # Compression
        compression = performance.get('compression', {})
        if compression:
            comp_status = "✓" if compression['enabled'] else "✗"
            comp_type = f" ({compression['type']})" if compression.get('type') else ""
            console.print(f"{comp_status} Compression: {compression['status']}{comp_type}")
        
        # Show issues
        if performance.get('issues'):
            console.print(f"\n[yellow]Issues:[/yellow] {len(performance['issues'])}")
            for issue in performance['issues'][:3]:
                console.print(f"  • {issue}")

    # Language Detection
    language = data.get('language', {})
    if language and language.get('primary_language'):
        console.print(f"\n[bold cyan]🌍 Language Detection:[/bold cyan]")
        console.print(f"Primary: {language['primary_language']}")
        console.print(f"Total Languages: {language['total_languages']}")
        
        if language.get('multi_lingual'):
            console.print("Multi-lingual: Yes")
            
            if language.get('alternate_pages'):
                alt_count = len(language['alternate_pages'])
                console.print(f"Alternate Pages: {alt_count}")
                
                # Show first 3 alternates
                for alt in language['alternate_pages'][:3]:
                    console.print(f"  • {alt['lang_name']} - {alt['url'][:50]}...")
        
        if language.get('language_switcher', {}).get('detected'):
            console.print("Language Switcher: ✓ Detected")
        
        # Show scripts
        scripts = language.get('scripts', {})
        if scripts:
            console.print(f"Scripts: {', '.join(scripts.keys())}")

    # Broken Links Checker
    broken_links = data.get('broken_links', {})
    if broken_links and 'total_checked' in broken_links:
        console.print(f"\n[bold cyan]🔗 Link Health Check:[/bold cyan]")
        summary = broken_links.get('summary', {})
        
        working = summary.get('working_count', 0)
        broken = summary.get('broken_count', 0)
        redirects = summary.get('redirect_count', 0)
        timeouts = summary.get('timeout_count', 0)
        
        total = broken_links['total_checked']
        console.print(f"Checked: {total} links")
        console.print(f"✓ Working: {working}")
        
        if broken > 0:
            console.print(f"[red]✗ Broken: {broken}[/red]")
        if redirects > 0:
            console.print(f"[yellow]↻ Redirects: {redirects}[/yellow]")
        if timeouts > 0:
            console.print(f"[red]⏱  Timeouts: {timeouts}[/red]")
        
        error_rate = summary.get('error_rate', 0)
        if error_rate > 0:
            rate_color = "red" if error_rate > 10 else "yellow"
            console.print(f"[{rate_color}]Error Rate: {error_rate:.1f}%[/{rate_color}]")
        
        # Show broken links
        if broken > 0:
            console.print(f"\n[red]Broken Links:[/red]")
            for link in broken_links['broken'][:5]:
                console.print(f"  • {link['url'][:60]}... ({link.get('error', 'Unknown error')})")
            
            if broken > 5:
                console.print(f"[dim]... and {broken - 5} more broken links[/dim]")


def export_results(data: dict, format: str, output: Optional[str]) -> bool:
    """Export results to file."""
    if not output:
        output = f"output.{format}"

    try:
        # Wrap data in standard format if not already wrapped
        if 'metadata' not in data and 'results' not in data:
            export_data = {
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'tool': 'Webzor',
                    'version': '1.4.0'
                },
                'results': data
            }
        else:
            export_data = data
        
        if format == 'json':
            exporter = JSONExporter()
            # JSON exporter creates its own metadata, so pass raw data
            return exporter.export(data, output)
        elif format == 'csv':
            exporter = CSVExporter()
            return exporter.export(export_data, output)
        elif format == 'txt':
            exporter = TXTExporter()
            return exporter.export(export_data, output)
        else:
            console.print(f"[red]Unsupported format: {format}[/red]")
            return False
    except Exception as e:
        console.print(f"[red]Export error: {e}[/red]")
        return False


@cli.command()
@click.argument('url')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
def whois(url: str, verbose: bool, log: Optional[str], export: Optional[str], output: Optional[str]):
    """
    🔍 Get WHOIS and domain information.
    
    Provides domain registration details, age, SSL certificate info,
    trust score, and security checks.
    
    Example: webzor whois https://example.com
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Sanitize URL
    url = sanitize_url(url)
    if not url:
        console.print("[bold red]❌ Invalid URL provided[/bold red]")
        sys.exit(1)

    console.print(f"\n[bold cyan]🔍 WHOIS Lookup[/bold cyan]")
    console.print(f"[bold]URL:[/bold] {url}\n")

    try:
        from webzor.analyzers.whois import WHOISAnalyzer
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Analyzing domain...", total=None)
            
            analyzer = WHOISAnalyzer()
            result = analyzer.analyze(url)
            
            progress.update(task, completed=True)

        if result.get('error'):
            console.print(f"[red]❌ Error: {result['error']}[/red]")
            sys.exit(1)

        # Display results
        console.print("[bold]📊 Domain Information[/bold]\n")
        
        # Basic info
        whois_info = result.get('whois', {})
        info_table = Table(show_header=False, box=box.ROUNDED)
        info_table.add_column("Property", style="cyan")
        info_table.add_column("Value", style="white")
        
        info_table.add_row("Domain", result.get('domain', 'N/A'))
        if whois_info.get('registrar'):
            info_table.add_row("Registrar", whois_info['registrar'])
        if whois_info.get('organization'):
            info_table.add_row("Organization", whois_info['organization'])
        if whois_info.get('country'):
            info_table.add_row("Country", whois_info['country'])
        
        console.print(info_table)
        console.print()

        # Age info
        age_info = result.get('age', {})
        if age_info.get('total_days', 0) > 0:
            console.print("[bold]📅 Domain Age[/bold]\n")
            age_table = Table(show_header=False, box=box.ROUNDED)
            age_table.add_column("Metric", style="cyan")
            age_table.add_column("Value", style="green")
            
            age_table.add_row("Created", age_info.get('created', 'Unknown'))
            age_table.add_row("Age", f"{age_info.get('years', 0)} years, {age_info.get('months', 0)} months")
            age_table.add_row("Total Days", str(age_info.get('total_days', 0)))
            
            if age_info.get('days_until_expiry'):
                expiry_color = "red" if age_info.get('is_expiring_soon') else "green"
                age_table.add_row("Days Until Expiry", f"[{expiry_color}]{age_info['days_until_expiry']}[/{expiry_color}]")
            
            console.print(age_table)
            console.print()

        # SSL info
        ssl_info = result.get('ssl', {})
        console.print("[bold]🔒 SSL Certificate[/bold]\n")
        ssl_table = Table(show_header=False, box=box.ROUNDED)
        ssl_table.add_column("Property", style="cyan")
        ssl_table.add_column("Value")
        
        valid_status = "✅ Valid" if ssl_info.get('valid') else "❌ Invalid"
        ssl_table.add_row("Status", valid_status)
        
        if ssl_info.get('issuer'):
            ssl_table.add_row("Issuer", ssl_info['issuer'])
        if ssl_info.get('subject'):
            ssl_table.add_row("Subject", ssl_info['subject'])
        if ssl_info.get('days_remaining') is not None:
            days = ssl_info['days_remaining']
            days_color = "red" if days < 30 else "green"
            ssl_table.add_row("Days Remaining", f"[{days_color}]{days}[/{days_color}]")
        
        if ssl_info.get('error'):
            ssl_table.add_row("Error", f"[red]{ssl_info['error']}[/red]")
        
        console.print(ssl_table)
        console.print()

        # Trust score
        trust_score = result.get('trust_score', 0)
        score_color = "green" if trust_score >= 70 else "yellow" if trust_score >= 50 else "red"
        console.print(f"[bold]⭐ Trust Score: [{score_color}]{trust_score}/100[/{score_color}][/bold]\n")

        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            console.print("[bold]💡 Recommendations[/bold]\n")
            for rec in recommendations:
                console.print(f"  {rec}")
            console.print()

        # Export if requested
        if export and output:
            success = export_results(result, export, output)
            if success:
                console.print(f"[bold green]✅ Results exported to: {output}[/bold green]\n")

    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command(name='analyze-content')
@click.argument('url')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
def analyze_content(url: str, verbose: bool, log: Optional[str], export: Optional[str], output: Optional[str]):
    """
    🤖 AI-powered content analysis.
    
    Analyzes content quality, readability, sentiment, topics, keywords,
    and provides improvement suggestions using NLP.
    
    Example: webzor analyze-content https://example.com
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Sanitize URL
    url = sanitize_url(url)
    if not url:
        console.print("[bold red]❌ Invalid URL provided[/bold red]")
        sys.exit(1)

    console.print(f"\n[bold cyan]🤖 AI Content Analysis[/bold cyan]")
    console.print(f"[bold]URL:[/bold] {url}\n")

    try:
        from webzor.analyzers.ai_content import AIContentAnalyzer
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            # Fetch page
            task = progress.add_task("Fetching page...", total=None)
            scraper = Scraper()
            response = scraper.fetch(url)
            progress.update(task, completed=True)

            if not response['success']:
                console.print(f"[red]❌ Error: {response.get('error', 'Failed to fetch')}[/red]")
                sys.exit(1)

            # Analyze content
            task = progress.add_task("Analyzing content with AI...", total=None)
            analyzer = AIContentAnalyzer()
            result = analyzer.analyze(response['content'], url)
            progress.update(task, completed=True)

        if result.get('error'):
            console.print(f"[red]❌ Error: {result['error']}[/red]")
            sys.exit(1)

        # Display results
        console.print("[bold green]✅ Analysis Complete![/bold green]\n")

        # Text stats
        stats = result.get('text_stats', {})
        console.print("[bold]📊 Text Statistics[/bold]\n")
        stats_table = Table(show_header=False, box=box.ROUNDED)
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="white", justify="right")
        
        stats_table.add_row("Words", str(stats.get('words', 0)))
        stats_table.add_row("Sentences", str(stats.get('sentences', 0)))
        stats_table.add_row("Paragraphs", str(stats.get('paragraphs', 0)))
        stats_table.add_row("Avg Word Length", f"{stats.get('avg_word_length', 0):.1f}")
        stats_table.add_row("Avg Sentence Length", f"{stats.get('avg_sentence_length', 0):.1f}")
        
        console.print(stats_table)
        console.print()

        # Readability
        readability = result.get('readability', {})
        console.print("[bold]📖 Readability[/bold]\n")
        read_table = Table(show_header=False, box=box.ROUNDED)
        read_table.add_column("Metric", style="cyan")
        read_table.add_column("Value")
        
        fre = readability.get('flesch_reading_ease', 0)
        fre_color = "green" if fre >= 60 else "yellow" if fre >= 50 else "red"
        read_table.add_row("Flesch Reading Ease", f"[{fre_color}]{fre}[/{fre_color}]")
        read_table.add_row("Reading Level", readability.get('reading_level', 'Unknown'))
        read_table.add_row("Grade Level", str(readability.get('flesch_kincaid_grade', 0)))
        read_table.add_row("Est. Reading Time", f"{readability.get('estimated_reading_time_minutes', 0)} min")
        
        console.print(read_table)
        console.print()

        # Sentiment
        sentiment = result.get('sentiment', {})
        if sentiment and not sentiment.get('error'):
            console.print("[bold]😊 Sentiment Analysis[/bold]\n")
            sent_table = Table(show_header=False, box=box.ROUNDED)
            sent_table.add_column("Metric", style="cyan")
            sent_table.add_column("Value")
            
            polarity_label = sentiment.get('polarity_label', 'Unknown')
            polarity_color = "green" if 'Positive' in polarity_label else "red" if 'Negative' in polarity_label else "yellow"
            sent_table.add_row("Tone", f"[{polarity_color}]{sentiment.get('tone', 'Unknown')}[/{polarity_color}]")
            sent_table.add_row("Polarity", f"{sentiment.get('polarity_percentage', 0):.1f}%")
            sent_table.add_row("Subjectivity", f"{sentiment.get('subjectivity', 0) * 100:.1f}%")
            
            console.print(sent_table)
            console.print()

        # Content quality
        quality = result.get('content_quality', {})
        score = quality.get('score', 0)
        grade = quality.get('grade', 'F')
        score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
        console.print(f"[bold]⭐ Content Quality: [{score_color}]{score}/100 (Grade {grade})[/{score_color}][/bold]\n")

        # Keywords
        keywords = result.get('keywords', [])
        if keywords:
            console.print("[bold]🔑 Top Keywords[/bold]\n")
            keyword_table = Table(box=box.SIMPLE)
            keyword_table.add_column("Keyword", style="cyan")
            keyword_table.add_column("Frequency", justify="right")
            keyword_table.add_column("Density %", justify="right")
            
            for kw in keywords[:10]:
                keyword_table.add_row(
                    kw.get('keyword', ''),
                    str(kw.get('frequency', 0)),
                    f"{kw.get('density', 0):.2f}%"
                )
            
            console.print(keyword_table)
            console.print()

        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            console.print("[bold]💡 Recommendations[/bold]\n")
            for rec in recommendations:
                console.print(f"  {rec}")
            console.print()

        # Export if requested
        if export and output:
            success = export_results(result, export, output)
            if success:
                console.print(f"[bold green]✅ Results exported to: {output}[/bold green]\n")

    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command()
@click.argument('your_site')
@click.argument('competitors', nargs=-1, required=True)
@click.option('--deep', is_flag=True, help='Include AI content analysis (slower)')
@click.option('--export', '-e', type=click.Choice(['json', 'csv', 'txt'], case_sensitive=False),
              help='Export format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--log', type=click.Path(), help='Log file path')
def compare(your_site: str, competitors: tuple, deep: bool, export: Optional[str],
            output: Optional[str], verbose: bool, log: Optional[str]):
    """
    🏆 Compare your site with competitors.
    
    Provides comprehensive side-by-side comparison of SEO, performance,
    security, content, and technology stack.
    
    Example: webzor compare https://yoursite.com https://competitor1.com https://competitor2.com
    """
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    logger = setup_logger(level=log_level, log_file=log, use_rich=True)

    # Sanitize URLs
    your_site = sanitize_url(your_site)
    competitors = [sanitize_url(url) for url in competitors]
    
    if not your_site or not all(competitors):
        console.print("[bold red]❌ Invalid URL(s) provided[/bold red]")
        sys.exit(1)

    console.print(f"\n[bold cyan]🏆 COMPETITOR ANALYSIS[/bold cyan]")
    console.print("="*60 + "\n")
    console.print(f"[bold]Your Site:[/bold] {your_site}")
    console.print(f"[bold]Competitors:[/bold] {', '.join(competitors)}\n")

    try:
        from webzor.analyzers.competitor import CompetitorAnalyzer
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task(
                f"[cyan]Analyzing {1 + len(competitors)} websites...",
                total=100
            )
            
            analyzer = CompetitorAnalyzer()
            
            # Run async analysis
            async def run_analysis():
                return await analyzer.analyze_competitors(
                    your_site,
                    list(competitors),
                    deep_analysis=deep
                )
            
            result = asyncio.run(run_analysis())
            progress.update(task, completed=100)

        if result.get('error'):
            console.print(f"[red]❌ Error: {result['error']}[/red]")
            sys.exit(1)

        # Display comparison
        console.print("\n[bold green]✅ Analysis Complete![/bold green]\n")

        comparison = result.get('comparison', {})
        
        # Overall scores
        console.print("[bold]📊 Overall Scores[/bold]\n")
        scores_table = Table(box=box.ROUNDED)
        scores_table.add_column("Website", style="cyan")
        scores_table.add_column("Score", justify="right")
        
        overall_scores = comparison.get('overall_scores', {})
        sorted_sites = sorted(overall_scores.items(), key=lambda x: x[1], reverse=True)
        
        for i, (site, score) in enumerate(sorted_sites):
            rank_icon = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else "  "
            site_label = "[bold]Your Site[/bold]" if site == your_site else site[:30] + "..."
            score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
            scores_table.add_row(f"{rank_icon} {site_label}", f"[{score_color}]{score}/100[/{score_color}]")
        
        console.print(scores_table)
        console.print()

        # SEO Comparison
        seo_comp = comparison.get('seo', {})
        console.print("[bold]🎯 SEO Comparison[/bold]\n")
        console.print(f"Your Score: {seo_comp.get('your_score', 0)}/100")
        console.print(f"Best Competitor: {seo_comp.get('best_score', 0)}/100")
        console.print(f"Your Ranking: #{seo_comp.get('ranking', 0)} of {len(overall_scores)}\n")

        # Performance Comparison
        perf_comp = comparison.get('performance', {})
        console.print("[bold]⚡ Performance Comparison[/bold]\n")
        console.print(f"Your Score: {perf_comp.get('your_score', 0)}/100")
        console.print(f"Best Competitor: {perf_comp.get('best_score', 0)}/100")
        console.print(f"Your Ranking: #{perf_comp.get('ranking', 0)} of {len(overall_scores)}\n")

        # Gaps
        gaps = result.get('gaps', [])
        if gaps:
            console.print("[bold]⚠️ Areas for Improvement[/bold]\n")
            for gap in gaps:
                severity_icon = "🔴" if gap.get('severity') == 'high' else "🟡"
                console.print(f"  {severity_icon} {gap.get('category')}: {gap.get('gap')}")
            console.print()

        # Opportunities
        opportunities = result.get('opportunities', [])
        if opportunities:
            console.print("[bold]💡 Opportunities[/bold]\n")
            for opp in opportunities[:5]:
                console.print(f"  💡 {opp.get('opportunity')}")
            console.print()

        # Recommendations
        recommendations = result.get('recommendations', [])
        if recommendations:
            console.print("[bold]📋 Recommendations[/bold]\n")
            for rec in recommendations[:10]:
                console.print(f"  {rec}")
            console.print()

        # Export if requested
        if export and output:
            success = export_results(result, export, output)
            if success:
                console.print(f"[bold green]✅ Results exported to: {output}[/bold green]\n")

    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


def main():
    """Main entry point."""
    cli()


if __name__ == '__main__':
    main()
