"""
Picturehouse Baby-Friendly Screenings Parser

This module handles scraping baby-friendly screenings from Picturehouse cinemas,
specifically their "Watch with Baby" screenings. Uses Playwright for dynamic content
and parallel processing for efficiency.
"""

import re
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor, as_completed


def save_debug_page(page_text, raw_html, venue_name, url, debug_mode):
    """Save debug information if debug mode is enabled"""
    if debug_mode:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        debug_filename = f"debug_{venue_name}_page_{timestamp}.txt"
        with open(debug_filename, 'w', encoding='utf-8') as f:
            f.write(f"URL: {url}\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write("=" * 50 + "\n")
            f.write("PAGE TEXT:\n")
            f.write(page_text)
            f.write("\n" + "=" * 50 + "\n")
            f.write("RAW HTML:\n")
            f.write(raw_html)
        print(f"Debug: {venue_name} page content saved to {debug_filename}")


def fetch_picturehouse_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from Picturehouse using interactive cinema/date selection"""
    screenings = []
    
    # Target cinemas: Crouch End and Finsbury Park
    target_cinemas = [
        'London - Crouch End',
        'London - Finsbury Park'
    ]
    
    # Try the URL approach with cinema parameters (024=Crouch End, 029=Finsbury Park)
    base_url = "https://www.picturehouses.com/event-details/0000000008/watch-with-baby/100"
    filtered_url = "https://www.picturehouses.com/event-details/0000000008/watch-with-baby/100?cinema=024,029"
    
    try:
        print("Fetching Picturehouse baby-friendly screenings...")
        print(f"Targeting cinemas: {', '.join(target_cinemas)}")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Go directly to the main baby-friendly page
            print(f"Loading main baby-friendly page: {base_url}")
            page.goto(base_url, wait_until='networkidle')
            page.wait_for_timeout(3000)  # Wait for initial load
            
            # Handle cookie consent popup if it appears
            _handle_cookie_consent(page)
            
            # Get initial page content
            page_text = page.text_content('body')
            page_html = page.content()
            
            # Debug mode
            save_debug_page(page_text, page_html, 'picturehouse_main', base_url, debug_mode)
            
            print(f"Page loaded. Text length: {len(page_text)}")
            
            # Skip cinema selection - we'll filter using URL parameters instead
            print("Skipping cinema selection - will filter using URL parameters for all films")
            
            # Look for film URLs that should now be available
            print("Extracting film URLs...")
            
            unique_film_urls = _extract_unique_film_urls(page)
            
            browser.close()
            
            # Now process film pages in parallel
            print(f"Processing {len(unique_film_urls)} film pages in parallel...")
            
            # Use ThreadPoolExecutor to process film pages in parallel
            # Limit to 3 concurrent threads to avoid overwhelming the server
            with ThreadPoolExecutor(max_workers=3) as executor:
                # Submit all film processing tasks
                future_to_url = {executor.submit(process_picturehouse_film_page, url, debug_mode): url for url in unique_film_urls}
                
                # Collect results as they complete
                for future in as_completed(future_to_url):
                    url = future_to_url[future]
                    try:
                        film_screenings = future.result()
                        screenings.extend(film_screenings)
                    except Exception as exc:
                        print(f"Film page {url} generated an exception: {exc}")
            
        print(f"\nFound {len(screenings)} Picturehouse baby-friendly screenings")
        
    except Exception as e:
        print(f"Error fetching Picturehouse: {e}")
    
    return screenings


def _handle_cookie_consent(page):
    """Handle cookie consent popup if it appears"""
    try:
        # Try to find and dismiss cookie consent
        accept_cookies = page.locator('button:has-text("Accept"), button:has-text("Accept All"), button:has-text("OK"), #onetrust-accept-btn-handler').first
        if accept_cookies.is_visible(timeout=2000):
            accept_cookies.click()
            print("  Accepted cookies")
            page.wait_for_timeout(1000)
    except Exception as cookie_error:
        print(f"  Cookie handling: {cookie_error}")
        # Try alternative cookie dismissal
        try:
            page.keyboard.press('Escape')
            page.wait_for_timeout(1000)
        except:
            pass


def _extract_unique_film_urls(page):
    """Extract unique film URLs from the main page"""
    # Look for links to movie-details pages - should get ~6 URLs (3 dupes each of 2 titles)
    film_links = page.locator('a[href*="/movie-details/"]').all()
    
    # Extract all URLs first (including duplicates)
    all_film_urls = []
    for link in film_links:
        try:
            href = link.get_attribute('href')
            if href:
                # Construct full URL
                if href.startswith('/'):
                    full_url = f"https://www.picturehouses.com{href}"
                else:
                    full_url = href
                all_film_urls.append(full_url)
                
        except Exception as url_error:
            continue
    
    print(f"Found {len(all_film_urls)} total film URLs (including duplicates)")
    
    # Deduplicate URLs by film ID to get the expected ~2 unique films
    unique_film_urls = []
    seen_film_ids = set()
    
    for url in all_film_urls:
        try:
            # Extract the film ID pattern from URLs like /movie-details/000/HO00016463/sorry-baby/...
            film_id = url.split('/')[5] if len(url.split('/')) > 5 else url
            if film_id not in seen_film_ids:
                unique_film_urls.append(url)
                seen_film_ids.add(film_id)
                film_name = url.split('/')[-2] if '/' in url else 'unknown'
                print(f"  Added unique film: {film_name}")
        except:
            continue
    
    print(f"Deduplicated to {len(unique_film_urls)} unique films")
    return unique_film_urls


def process_picturehouse_film_page(film_url, debug_mode=False):
    """Process a single Picturehouse film page to extract baby-friendly screenings"""
    try:
        # Add cinema parameters to the URL to filter to our target venues
        # 024 = Crouch End, 029 = Finsbury Park
        if 'cinema=' in film_url:
            # Replace existing cinema parameter with our target cinemas
            filtered_film_url = re.sub(r'cinema=[^&]*', 'cinema=024,029', film_url)
        elif '?' in film_url:
            filtered_film_url = f"{film_url}&cinema=024,029"
        else:
            filtered_film_url = f"{film_url}?cinema=024,029"
        
        print(f"  Processing: {filtered_film_url}")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            film_page = browser.new_page()
            
            # Navigate to the film page with cinema filter
            film_page.goto(filtered_film_url, wait_until='networkidle')
            
            # Wait for the slow cinema filtering to complete
            film_page.wait_for_timeout(8000)  # Reduced wait time since we're parallelizing
            
            # Extract film title from the page
            film_title = _extract_film_title(film_page, film_url)
            
            print(f"    Processing: {film_title}")
            
            # Get the page content
            film_page_text = film_page.text_content('body')
            
            # Strict venue filter: only process films that have baby-friendly showtimes at our venues
            if not _has_target_baby_screenings(film_page_text):
                print(f"    ⏭️ Skipping {film_title} - no baby-friendly screenings at target venues")
                browser.close()
                return []
            
            # Debug mode for individual film pages
            if debug_mode:
                save_debug_page(film_page_text, film_page.content(), 
                              f'picturehouse_film_{film_title.lower().replace(" ", "_")}', 
                              film_url, debug_mode)
            
            # Look for "Watch with Baby" sections only
            if "Watch with Baby" not in film_page_text:
                print(f"    No baby-friendly screenings for {film_title}")
                browser.close()
                return []
            
            film_screenings = _parse_baby_screenings(film_page_text, film_title, filtered_film_url)
            
            browser.close()
            
            print(f"    Added {len(film_screenings)} unique baby-friendly screenings for {film_title}")
            return film_screenings
            
    except Exception as film_error:
        print(f"  Error processing film page {film_url}: {film_error}")
        return []


def _extract_film_title(film_page, film_url):
    """Extract film title from the page"""
    film_title_elem = film_page.locator('h1').first
    if film_title_elem.is_visible():
        return film_title_elem.text_content().strip()
    else:
        # Fallback: extract from URL
        return film_url.split('/')[-2].replace('-', ' ').title()


def _has_target_baby_screenings(film_page_text):
    """Check if film has baby-friendly screenings at target venues"""
    if "Watch with Baby" not in film_page_text:
        return False
    
    # Look for venue names near "Watch with Baby" text
    watch_with_baby_sections = []
    start_pos = 0
    while True:
        pos = film_page_text.find("Watch with Baby", start_pos)
        if pos == -1:
            break
        # Get context around "Watch with Baby" (500 chars before and after)
        section_start = max(0, pos - 500)
        section_end = min(len(film_page_text), pos + 500)
        section = film_page_text[section_start:section_end]
        watch_with_baby_sections.append(section)
        start_pos = pos + 1
    
    # Check if any of these sections contain our target venues
    for section in watch_with_baby_sections:
        if any(venue in section for venue in ['Crouch End', 'Finsbury Park']):
            return True
    
    return False


def _parse_baby_screenings(film_page_text, film_title, filtered_film_url):
    """Parse baby-friendly screenings from the film page text"""
    film_screenings = []  # Collect all screenings for this film to deduplicate
    
    # Parse the concatenated showtimes using a smarter approach
    showtime_patterns = [
        # Pattern: "TOMORROWCrouch End12:30Watch with Baby" 
        r'TOMORROW([^0-9]+?)(\d{1,2}):(\d{2})Watch with Baby',
        # Pattern: "WEDNESDAY 03 MONTH, YEARFinsbury Park14:15Watch with Baby"
        r'(\w+\s+\d{1,2}\s+\w+,?\s*\d{4})([^0-9]+?)(\d{1,2}):(\d{2})Watch with Baby',
    ]
    
    print(f"    Parsing concatenated showtimes...")
    
    for pattern in showtime_patterns:
        matches = re.findall(pattern, film_page_text, re.IGNORECASE)
        
        for match in matches:
            try:
                if len(match) == 3:  # TOMORROW pattern
                    venue_text, hour, minute = match
                    # Tomorrow date
                    tomorrow_date = datetime.now() + timedelta(days=1)
                    screening_datetime = tomorrow_date.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
                    date_str = "tomorrow"
                elif len(match) == 4:  # Date pattern  
                    date_text, venue_text, hour, minute = match
                    # Parse the date
                    date_match = re.search(r'(\w+)\s+(\d{1,2})\s+(\w+),?\s*(\d{4})', date_text)
                    if date_match:
                        day_name, day, month, year = date_match.groups()
                        month_num = datetime.strptime(month, '%B').month
                        screening_date = datetime(int(year), month_num, int(day))
                        screening_datetime = screening_date.replace(hour=int(hour), minute=int(minute))
                        date_str = screening_datetime.strftime("%A %d %B")
                    else:
                        continue
                else:
                    continue
                
                # Determine venue from venue_text
                venue = None  # Default to None - will filter out if no specific venue found
                if "Crouch End" in venue_text:
                    venue = "Picturehouse Crouch End"
                elif "Finsbury Park" in venue_text:
                    venue = "Picturehouse Finsbury Park"
                else:
                    print(f"    ⏭️ Skipping screening at non-target venue: '{venue_text.strip()}' on {date_str} at {hour}:{minute}")
                    continue
                
                # Only process if we found a target venue and it's a future date
                if venue and screening_datetime.date() >= datetime.now().date():
                    # Check for duplicates
                    screening_key = (screening_datetime.date(), screening_datetime.time(), venue, film_title)
                    duplicate_found = False
                    for existing in film_screenings:
                        existing_key = (existing['datetime'].date(), existing['datetime'].time(), existing['venue'], existing['title'])
                        if existing_key == screening_key:
                            duplicate_found = True
                            break
                    
                    if not duplicate_found:
                        film_screenings.append({
                            'title': film_title,
                            'datetime': screening_datetime,
                            'venue': venue,
                            'url': filtered_film_url,
                            'source': 'picturehouse_baby'
                        })
                        
                        print(f"    ✅ Found: {film_title} at {venue} on {date_str} at {hour}:{minute}")
                    else:
                        print(f"    ⏭️ Skipping duplicate: {film_title} at {venue} on {date_str} at {hour}:{minute}")
                        
            except Exception as parse_error:
                print(f"    Error parsing showtime: {parse_error}")
                continue
    
    return film_screenings

