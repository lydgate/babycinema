"""
Phoenix Cinema Baby-Friendly Screenings Parser

This module handles scraping baby-friendly screenings from Phoenix Cinema,
specifically their "Bring Up Baby" screenings. Uses Playwright for dynamic content.
"""

import re
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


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


def fetch_phoenix_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from Phoenix with dates and times using Playwright"""
    screenings = []
    url = "https://www.phoenixcinema.co.uk/bring-up-baby"
    
    try:
        print("Fetching Phoenix baby-friendly screenings (with Playwright)...")
        
        with sync_playwright() as p:
            # Launch browser
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Navigate to the page
            response = page.goto(url, wait_until='networkidle')
            
            # Wait longer for any dynamic content to load
            page.wait_for_timeout(5000)
            
            # Additional debugging for content loading
            page_title = page.title()
            print(f"  Page title: {page_title}")
            page_url = page.url
            print(f"  Final URL: {page_url}")
            
            # Check if page loaded properly
            if response.status != 200:
                print(f"  Warning: Page returned status {response.status}")
            
            # Check if we need to click any buttons or expand sections
            try:
                # Try to find and click any expandable sections
                showtimes_button = page.locator('text=Showtimes').first
                if showtimes_button.is_visible():
                    showtimes_button.click()
                    page.wait_for_timeout(2000)
            except:
                pass  # No showtimes button found
            
            # Get the fully rendered HTML
            html_content = page.content()
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Get the page text for searching
            page_text = page.text_content('body')
            
            # Look for film links and their associated times
            film_links = soup.find_all('a', href=lambda x: x and '/movie/' in x)
            
            for link in film_links:
                film_title = link.get_text().strip()
                if film_title:
                    # Look for associated time links in the same parent element
                    parent = link.parent
                    time_links = parent.find_all('a', href=lambda x: x and '/checkout/showing/' in x)
                    
                    for time_link in time_links:
                        time_text = time_link.get_text().strip()
                        time_match = re.search(r'(\d{1,2}):(\d{2})(AM|PM)?', time_text)
                        
                        if time_match:
                            hour, minute, ampm = time_match.groups()
                            
                            # Convert 12-hour to 24-hour format
                            hour = int(hour)
                            if ampm and ampm.upper() == 'PM' and hour != 12:
                                hour += 12
                            elif ampm and ampm.upper() == 'AM' and hour == 12:
                                hour = 0
                            
                            # For now, assume today's date since Phoenix doesn't show dates clearly
                            # In a real implementation, we'd need to visit individual film pages
                            today = datetime.now()
                            screening_datetime = today.replace(hour=hour, minute=int(minute))
                            
                            # If the time has passed today, assume it's tomorrow
                            if screening_datetime < datetime.now():
                                screening_datetime += timedelta(days=1)
                            
                            screenings.append({
                                'title': film_title,
                                'datetime': screening_datetime,
                                'venue': 'Phoenix Cinema',
                                'url': url,
                                'source': 'phoenix_baby'
                            })
            
            # Also look for any additional content that might be loaded dynamically
            # Check for films mentioned in the page text that might not be in links
            page_text = page.text_content('body')
            
            # Debug mode: save page content to file
            try:
                html_content = page.content()
            except Exception as e:
                html_content = f"Error getting HTML content: {e}"
            save_debug_page(page_text, html_content, 'phoenix', url, debug_mode)
            
            # Extract film URLs from the page - try multiple approaches
            film_urls = _extract_film_urls(page)
            
            # Dynamically find films mentioned on the page
            found_films = _find_films_in_page_text(page_text)
            
            # Method 3: Try to construct URLs based on dynamically found film titles
            # Phoenix uses /movie/parent-baby-screening-[film-name] format
            for film_title in found_films:
                if film_title not in film_urls:
                    # Convert film title to URL-friendly format
                    url_title = film_title.lower().replace(' ', '-').replace(':', '').replace(',', '').replace('&', 'and')
                    film_urls[film_title] = f"https://www.phoenixcinema.co.uk/movie/parent-baby-screening-{url_title}"
            
            print(f"Dynamically found films: {found_films}")
            print(f"Found film URLs: {film_urls}")
            
            # Find date sections and associate films with dates
            date_sections = _extract_date_sections(page_text)
            
            # Now look for films within each date section
            screenings.extend(_associate_films_with_dates(found_films, date_sections, film_urls, url))
            
            browser.close()
            
            print(f"Found {len(screenings)} Phoenix baby-friendly screenings")
    except Exception as e:
        print(f"Error fetching Phoenix: {e}")
    
    return screenings


def _extract_film_urls(page):
    """Extract film URLs from the page using multiple methods"""
    film_urls = {}
    
    # Method 1: Look for movie links
    try:
        film_links = page.locator('a[href*="/movie/"]').all()
        for link in film_links:
            try:
                href = link.get_attribute('href')
                link_text = link.text_content().strip()
                if href and link_text:
                    film_urls[link_text] = f"https://www.phoenixcinema.co.uk{href}"
            except Exception as e:
                pass
    except Exception as e:
        pass
    
    # Method 2: Look for any film-related links with better filtering
    try:
        # Get all links but filter them properly
        all_links = page.locator('a').all()
        for link in all_links:
            try:
                href = link.get_attribute('href')
                link_text = link.text_content().strip()
                
                # Only include links that are likely to be films
                if (href and link_text and len(link_text) > 3 and 
                    # Filter out clearly non-film links
                    '@' not in link_text and 
                    'cookie' not in link_text.lower() and
                    'policy' not in link_text.lower() and
                    'privacy' not in link_text.lower() and
                    'terms' not in link_text.lower() and
                    'contact' not in link_text.lower() and
                    'mailto:' not in href and
                    'javascript:' not in href and
                    'tel:' not in href and
                    # Include links that contain movie/film/screening or have film-like patterns
                    ('/movie/' in href or '/film/' in href or '/screening/' in href or 
                     'screening' in link_text.lower() or 'baby' in link_text.lower() or
                     len(link_text.split()) > 1)):  # Multi-word titles are likely films
                    
                    if href.startswith('/'):
                        film_urls[link_text] = f"https://www.phoenixcinema.co.uk{href}"
                    else:
                        film_urls[link_text] = href
            except Exception as e:
                pass  # Skip errors for individual links
    except Exception as e:
        pass
    
    return film_urls


def _find_films_in_page_text(page_text):
    """Find film titles in the page text"""
    film_patterns = [
        r'Parent & Baby Screening[:\s]+([^•\n]+?)(?:\s+\d+\s+hr|\s+\d+\s+min|•|$)',
    ]
    
    found_films = set()
    for pattern in film_patterns:
        matches = re.findall(pattern, page_text, re.IGNORECASE)
        for match in matches:
            film_title = match.strip()
            # Filter out non-film text
            if (film_title and 
                len(film_title) > 3 and 
                '@' not in film_title and 
                'cookie' not in film_title.lower() and
                'privacy' not in film_title.lower() and
                'policy' not in film_title.lower() and
                'email' not in film_title.lower() and
                'management' not in film_title.lower()):
                found_films.add(film_title)
    
    return found_films


def _extract_date_sections(page_text):
    """Extract date sections from page text"""
    date_sections = []
    all_dates = re.findall(r'(\w{3}),\s*(\w{3})\s+(\d{1,2}),\s*(\d{4})', page_text, re.IGNORECASE)
    print(f"All dates found on page: {all_dates}")
    
    for date_match in all_dates:
        date_text = f"{date_match[0]}, {date_match[1]} {date_match[2]}, {date_match[3]}"
        date_position = page_text.find(date_text)
        
        if date_position != -1:
            # Define a section around this date - look backwards to find the film title
            # and forwards to find the end of this screening info
            section_start = max(0, date_position - 2000)  # Look further back to catch film title
            section_end = min(len(page_text), date_position + 500)   # Smaller forward window
            section_text = page_text[section_start:section_end]
            
            date_sections.append({
                'date': date_match,
                'position': date_position,
                'text': section_text
            })
    
    # Sort sections by date to ensure we process them in order
    date_sections.sort(key=lambda x: x['position'])
    return date_sections


def _associate_films_with_dates(found_films, date_sections, film_urls, base_url):
    """Associate films with their screening dates and times"""
    screenings = []
    
    for film in found_films:
        found_date = None
        found_time = None
        
        # Look for the film in the section where it appears closest to the date
        best_section = None
        best_distance = float('inf')
        
        for section in date_sections:
            if film in section['text']:
                # Find the positions of film and date in this section
                film_pos_in_section = section['text'].find(film)
                date_pos_in_section = section['text'].find(f"{section['date'][0]}, {section['date'][1]} {section['date'][2]}, {section['date'][3]}")
                
                if film_pos_in_section != -1 and date_pos_in_section != -1:
                    # Check if the date comes after the film (which is the correct structure)
                    if date_pos_in_section > film_pos_in_section:
                        distance = date_pos_in_section - film_pos_in_section
                        
                        if distance < best_distance:
                            best_distance = distance
                            best_section = section
        
        if best_section:
            found_date = best_section['date']
            
            # Look for time patterns in this section
            time_patterns = [
                r'(\d{1,2}):(\d{2})\s*(AM|PM)',  # 11:00 AM
                r'(\d{1,2}):(\d{2})',            # 11:00
            ]
            
            for pattern in time_patterns:
                time_match = re.search(pattern, best_section['text'], re.IGNORECASE)
                if time_match:
                    found_time = time_match.groups()
                    break
            
            if found_date and found_time:
                try:
                    screening_datetime = _parse_phoenix_datetime(found_date, found_time)
                    
                    if screening_datetime and screening_datetime > datetime.now():
                        # Get the film URL if available
                        film_url = film_urls.get(film, base_url)
                        screenings.append({
                            'title': film,
                            'datetime': screening_datetime,
                            'venue': 'Phoenix Cinema',
                            'url': film_url,
                            'source': 'phoenix_baby'
                        })
                    else:
                        print(f"Screening for {film} is in the past, skipping")
                        
                except Exception as e:
                    print(f"Error parsing date/time for {film}: {e}")
                    # Fall back to placeholder
                    tomorrow = datetime.now() + timedelta(days=1)
                    screenings.append({
                        'title': film,
                        'datetime': tomorrow.replace(hour=11, minute=0),
                        'venue': 'Phoenix Cinema',
                        'url': base_url,
                        'source': 'phoenix_baby'
                    })
            else:
                print(f"No date/time found for {film}, using placeholder")
                # Fall back to placeholder
                tomorrow = datetime.now() + timedelta(days=1)
                screenings.append({
                    'title': film,
                    'datetime': tomorrow.replace(hour=11, minute=0),
                    'venue': 'Phoenix Cinema',
                    'url': base_url,
                    'source': 'phoenix_baby'
                })
    
    return screenings


def _parse_phoenix_datetime(found_date, found_time):
    """Parse Phoenix cinema date and time format"""
    # Parse the date and time
    if len(found_date) == 4:  # WED, SEP 17, 2025
        day_name, month, day, year = found_date
    elif len(found_date) == 3:  # 17 SEP 2025
        day, month, year = found_date
        day_name = None
    elif len(found_date) == 4:  # WED 17 SEP 2025
        day_name, day, month, year = found_date
    
    # Parse time
    if len(found_time) == 3:  # 11:00 AM
        hour, minute, ampm = found_time
    else:  # 11:00
        hour, minute = found_time
        ampm = None
    
    # Convert to datetime
    month_num = datetime.strptime(month, '%b').month
    hour = int(hour)
    minute = int(minute)
    
    # Convert 12-hour to 24-hour format
    if ampm and ampm.upper() == 'PM' and hour != 12:
        hour += 12
    elif ampm and ampm.upper() == 'AM' and hour == 12:
        hour = 0
    
    return datetime(int(year), month_num, int(day), hour, minute)

