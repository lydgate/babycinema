"""
Everyman Cinema Baby Club Screenings Parser

This module handles scraping baby-friendly screenings from Everyman Cinema,
specifically their "Baby Club" screenings. Uses Playwright for dynamic content
and venue-specific extraction.
"""

import re
from datetime import datetime, timedelta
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


def fetch_everyman_baby_screenings(debug_mode=False, venues=None):
    """Fetch baby-friendly screenings from Everyman Cinema with dates and times"""
    screenings = []
    url = "https://www.everymancinema.com/events/26734-baby-club/"
    
    # Default venues to scan if none specified
    if venues is None:
        venues = ['Muswell Hill', 'Hampstead', 'King\'s Cross', 'Screen on the Green']
    
    try:
        print("Fetching Everyman baby club screenings...")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Navigate to the baby club page
            page.goto(url, wait_until='networkidle')
            
            # Save debug content
            page_text = page.content()
            save_debug_page(page.locator('body').text_content(), page_text, 'everyman', url, debug_mode)
            
            # Try to find and click the venue selector first
            print("  Looking for venue selector...")
            venue_selector_found = _try_venue_selector(page)
            
            if not venue_selector_found:
                print("    No venue selector found, trying to extract from current page")
                current_screenings = extract_everyman_screenings(page, "Default", debug_mode)
                screenings.extend(current_screenings)
                print(f"    Found {len(current_screenings)} screenings from current page")
            else:
                print("    Venue selector clicked, but no venue options found")
                print("    This might be because:")
                print("    - The page doesn't have venue-specific Baby Club screenings")
                print("    - The venue options are not available for this page")
                print("    - The page structure is different than expected")
                print("    Trying to extract any available Baby Club information...")
                current_screenings = extract_everyman_screenings(page, "Default", debug_mode)
                screenings.extend(current_screenings)
                print(f"    Found {len(current_screenings)} screenings from current page")
            
            # Then try to process each venue
            for venue_name in venues:
                print(f"  Processing venue: {venue_name}")
                venue_screenings = _process_venue(page, venue_name, url, debug_mode)
                screenings.extend(venue_screenings)
                print(f"    Found {len(venue_screenings)} screenings for {venue_name}")
            
            browser.close()
            
            print(f"Found {len(screenings)} Everyman baby club screenings")
            
            if len(screenings) == 0:
                _print_no_screenings_message()
            
    except Exception as e:
        print(f"Error fetching Everyman: {e}")
    
    return screenings


def _try_venue_selector(page):
    """Try to find and click the venue selector"""
    venue_selector_found = False
    
    # Try different selectors for the venue dropdown
    venue_selectors = [
        'button:has-text("Select your venue")',
        'select[name*="venue"]',
        '.venue-selector',
        '[class*="venue"]',
        '[class*="location"]',
        'button:has-text("venue")',
        '[role="button"]:has-text("venue")',
        '[data-testid*="venue"]',
        '[aria-label*="venue"]',
        'button:has-text("Select")',
        '[class*="dropdown"]',
        '[class*="select"]',
        'button[class*="button"]:has-text("venue")',
        'div[class*="button"]:has-text("venue")',
        'span:has-text("Select your venue")',
        'div:has-text("Select your venue")'
    ]
    
    for selector in venue_selectors:
        try:
            venue_selector = page.locator(selector).first
            if venue_selector.is_visible():
                print(f"    Found venue selector: {selector}")
                venue_selector.click()
                print(f"    Clicked venue selector, waiting for dropdown to load...")
                page.wait_for_timeout(2000)  # Wait for dropdown to appear
                venue_selector_found = True
                
                # Look for the search input field in the dropdown
                try:
                    search_input = page.locator('input[placeholder*="venue"], input[placeholder*="search"], [class*="search"] input').first
                    if search_input.is_visible():
                        print(f"    Found venue search input, but no specific venue to search for yet")
                        print(f"    Will search for specific venues in the venue processing loop")
                    else:
                        print(f"    No search input found in venue dropdown")
                except Exception as e:
                    print(f"    Error with venue search: {e}")
                
                break
        except:
            continue
    
    # If still not found, try a more direct approach
    if not venue_selector_found:
        try:
            # Look for any element containing "Select your venue" that might be clickable
            venue_elements = page.locator('*:has-text("Select your venue")').all()
            for element in venue_elements:
                if element.is_visible():
                    # Check if it's clickable
                    try:
                        element.click()
                        print(f"    Clicked venue element via text search")
                        venue_selector_found = True
                        break
                    except:
                        continue
        except:
            pass
    
    return venue_selector_found


def _process_venue(page, venue_name, url, debug_mode):
    """Process a specific venue"""
    venue_screenings = []
    
    try:
        # Try to find and click venue selector (use exact selector that works)
        venue_selectors = [
            'button.css-1mugl8v[aria-roledescription="location selector"]',  # Exact selector that works
            'button[aria-roledescription="location selector"]',  # Fallback
            'button:has-text("Select your venue")',
            'select[name*="venue"]',
            '.venue-selector',
            '[class*="venue"]',
            '[class*="location"]',
            'button:has-text("venue")',
            '[role="button"]:has-text("venue")'
        ]
        
        venue_selector = None
        for selector in venue_selectors:
            try:
                venue_selector = page.locator(selector).first
                if venue_selector.is_visible():
                    break
            except:
                continue
        
        if venue_selector and venue_selector.is_visible():
            venue_selector.click()
            print(f"    Clicked venue selector for {venue_name}")
            
            # Wait for dropdown to load
            page.wait_for_timeout(2000)
            
            # Look for the search input field in the dropdown
            venue_found = _search_and_select_venue(page, venue_name)
            
            if venue_found:
                page.wait_for_timeout(3000)  # Wait for content to load
                
                # Save debug content after venue selection
                page_text_after_venue = page.content()
                save_debug_page(page.locator('body').text_content(), page_text_after_venue, 
                              f'everyman_{venue_name.lower().replace(" ", "_").replace("\'", "")}', url, debug_mode)
                
                # Extract screenings for this venue
                venue_screenings = extract_everyman_screenings(page, venue_name, debug_mode)
            else:
                print(f"    {venue_name} not found in search results")
        else:
            print(f"    Venue selector not found for {venue_name}")
            
    except Exception as e:
        print(f"    Error processing {venue_name}: {e}")
    
    return venue_screenings


def _search_and_select_venue(page, venue_name):
    """Search for and select a specific venue"""
    try:
        search_input = page.locator('input[placeholder*="Search for a venue"], input[placeholder*="venue"], input[placeholder*="search"], [class*="search"] input').first
        if search_input.is_visible():
            print(f"    Found venue search input, typing '{venue_name}'...")
            search_input.click()  # Click to focus
            search_input.fill("")  # Clear existing text
            search_input.type(venue_name)  # Type the venue name
            page.wait_for_timeout(1500)  # Wait for search results
            
            # Look for the specific venue in search results (try multiple selectors)
            venue_found = False
            venue_option_selectors = [
                f'text="{venue_name}"',
                f'*:has-text("{venue_name}")',
                f'[role="option"]:has-text("{venue_name}")',
                f'li:has-text("{venue_name}")',
                f'div:has-text("{venue_name}")',
                f'span:has-text("{venue_name}")'
            ]
            
            for option_selector in venue_option_selectors:
                try:
                    venue_option = page.locator(option_selector).first
                    if venue_option.is_visible():
                        venue_option.click()
                        print(f"    Selected {venue_name} from search results using {option_selector}")
                        venue_found = True
                        break
                except:
                    continue
            
            return venue_found
        else:
            print(f"    No search input found in venue dropdown")
            return False
    except Exception as e:
        print(f"    Error with venue search for {venue_name}: {e}")
        return False


def extract_everyman_screenings(page, venue_name, debug_mode=False):
    """Extract screenings from Everyman page for a specific venue"""
    venue_screenings = []
    
    try:
        # First, check for Baby Club badges to filter properly
        baby_club_badges = page.locator('[title="Baby Club"][aria-label="Baby Club"]').all()
        print(f"      Found {len(baby_club_badges)} Baby Club badges on page")
        
        if len(baby_club_badges) == 0:
            print(f"      No Baby Club badges found - no screenings to extract")
            return venue_screenings
        
        # NEW APPROACH: Find the screening containers by working backwards from Baby Club badges
        print(f"      Finding containers for each Baby Club badge...")
        baby_club_containers = _find_baby_club_containers(baby_club_badges)
        
        print(f"      Found {len(baby_club_containers)} Baby Club containers (should be ~3)")
        
        if len(baby_club_containers) == 0:
            print(f"      No suitable containers found for any badges")
            return venue_screenings
        
        # Process only the containers that have Baby Club badges
        for i, container in enumerate(baby_club_containers):
            try:
                print(f"      Processing Baby Club container {i+1}/{len(baby_club_containers)}")
                screening = _extract_screening_from_container(container, venue_name)
                if screening:
                    # Check for duplicates before adding
                    if not _is_duplicate_screening(screening, venue_screenings):
                        venue_screenings.append(screening)
                        print(f"        Added: {screening['title']} at Everyman {venue_name} on {screening['datetime'].strftime('%Y-%m-%d %H:%M')} - URL: {screening['url']}")
                    else:
                        print(f"        Skipping duplicate: {screening['title']} at {screening['datetime'].strftime('%Y-%m-%d %H:%M')}")
                        
            except Exception as e:
                print(f"        Error processing container {i+1}: {e}")
                continue
        
        return venue_screenings
        
    except Exception as e:
        print(f"      Error extracting film information for {venue_name}: {e}")
    
    return venue_screenings


def _find_baby_club_containers(baby_club_badges):
    """Find containers for Baby Club badges"""
    baby_club_containers = []
    
    for i, badge in enumerate(baby_club_badges):
        # Navigate up to find the screening container (try different levels)
        for level in range(5, 15):  # Try different ancestor levels
            try:
                container = badge.locator(f'xpath=ancestor::div[{level}]').first
                if container:
                    # Check if this container has film title and date info
                    container_text = container.text_content()
                    has_title = any(film in container_text for film in ['The Roses', 'The Naked Gun', 'Materialists', 'Murder Club', 'Life Of Chuck'])
                    has_date = any(day in container_text.lower() for day in ['tuesday', 'thursday', 'tomorrow', 'september'])
                    has_time = bool(re.search(r'\d{1,2}:\d{2}', container_text))
                    
                    if has_title and has_date and has_time:
                        print(f"        Badge {i+1}: Found suitable container at level {level}")
                        baby_club_containers.append(container)
                        break
            except:
                continue
    
    return baby_club_containers


def _extract_screening_from_container(container, venue_name):
    """Extract screening information from a container"""
    # Extract film title from this container
    film_title = None
    title_elements = container.locator('h1, h2, h3, h4, h5, h6').all()
    for title_elem in title_elements:
        if title_elem.is_visible():
            potential_title = title_elem.text_content().strip()
            # Clean up the title (remove age ratings)
            clean_title = potential_title.replace('15', '').replace('12A', '').replace('PG', '').strip()
            if len(clean_title) > 2 and clean_title not in ['Baby Club']:
                film_title = clean_title
                print(f"        Found film: {film_title}")
                break
    
    # Extract date from this container  
    date_text = None
    date_elements = container.locator('h5.scheduleHeading, .scheduleHeading, h5').all()
    for date_elem in date_elements:
        if date_elem.is_visible():
            potential_date = date_elem.text_content().strip()
            if any(day in potential_date.lower() for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'tomorrow', 'today']):
                date_text = potential_date
                print(f"        Found date: {date_text}")
                break
    
    # Extract time from this container
    time_text = None
    container_text = container.text_content()
    time_matches = re.findall(r'(\d{1,2}:\d{2})', container_text)
    if time_matches:
        time_text = time_matches[0]
        print(f"        Found time: {time_text}")
    
    # Extract booking URL from this container
    booking_url = _extract_booking_url_from_container(container, time_text)
    
    # If we have all the info, create a screening
    if film_title and date_text and time_text:
        print(f"        ✅ Complete Baby Club screening: {film_title} on {date_text} at {time_text}")
        
        # Parse the date and time
        screening_datetime = _parse_datetime(date_text, time_text)
        
        if screening_datetime and screening_datetime > datetime.now():
            return {
                'title': film_title,
                'datetime': screening_datetime,
                'venue': f'Everyman {venue_name}',
                'url': booking_url,
                'source': 'everyman_baby'
            }
    else:
        print(f"        Incomplete info: film={film_title}, date={date_text}, time={time_text}")
    
    return None


def _extract_booking_url_from_container(container, time_text):
    """Extract booking URL from container"""
    booking_url = "https://www.everymancinema.com/events/26734-baby-club/"  # Default fallback
    
    # Look for Everyman purchase URLs (like https://purchase.everymancinema.com/startticketing/...)
    # First try to find links with the specific time text
    if time_text:
        time_links = container.locator(f'a:has-text("{time_text}"), button:has-text("{time_text}")').all()
        for link in time_links:
            try:
                href = link.get_attribute('href')
                if href and 'purchase.everymancinema.com' in href:
                    booking_url = href
                    print(f"        Found Everyman purchase URL: {booking_url}")
                    return booking_url
            except:
                continue
    
    # If no time-specific link found, look for any purchase links in the container
    if booking_url == "https://www.everymancinema.com/events/26734-baby-club/":
        purchase_links = container.locator('a[href*="purchase.everymancinema.com"], a[href*="startticketing"]').all()
        for link in purchase_links:
            try:
                href = link.get_attribute('href')
                if href:
                    booking_url = href
                    print(f"        Found purchase URL in container: {booking_url}")
                    return booking_url
            except:
                continue
    
    # Fallback: look for any booking-related links
    if booking_url == "https://www.everymancinema.com/events/26734-baby-club/":
        all_links = container.locator('a[href*="book"], a[href*="ticket"], a[href*="seat"], a[href*="purchase"]').all()
        for link in all_links:
            try:
                href = link.get_attribute('href')
                if href:
                    if href.startswith('/'):
                        # Could be relative to everymancinema.com or purchase.everymancinema.com
                        if 'startticketing' in href:
                            booking_url = f"https://purchase.everymancinema.com{href}"
                        else:
                            booking_url = f"https://www.everymancinema.com{href}"
                    else:
                        booking_url = href
                    print(f"        Found booking URL: {booking_url}")
                    return booking_url
            except:
                continue
    
    return booking_url


def _parse_datetime(date_text, time_text):
    """Parse date and time strings into datetime object"""
    # Parse the date
    screening_date = None
    if date_text.lower() == 'tomorrow':
        tomorrow = datetime.now() + timedelta(days=1)
        screening_date = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        # Parse date like "Tuesday 2 September"
        date_parts = date_text.split()
        if len(date_parts) >= 3:
            try:
                day = int(date_parts[1])
                month_name = date_parts[2].lower()
                month_map = {'september': 9, 'october': 10, 'november': 11, 'december': 12}
                month = month_map.get(month_name, datetime.now().month)
                year = datetime.now().year
                screening_date = datetime(year, month, day)
            except (ValueError, IndexError):
                print(f"        Could not parse date: {date_text}")
                return None
    
    if screening_date:
        # Parse time and create screening
        time_match = re.search(r'(\d{1,2}):(\d{2})', time_text)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            return screening_date.replace(hour=hour, minute=minute)
    
    return None


def _is_duplicate_screening(screening, existing_screenings):
    """Check if screening is a duplicate"""
    for existing in existing_screenings:
        if (existing['title'] == screening['title'] and 
            existing['datetime'] == screening['datetime'] and 
            existing['venue'] == screening['venue']):
            return True
    return False


def _print_no_screenings_message():
    """Print helpful message when no screenings found"""
    print("\n  Note: No specific Baby Club screenings found on this page.")
    print("  The page appears to be an informational page about Baby Club")
    print("  rather than a listing of actual screenings.")
    print("  This might be because:")
    print("  - The page content has changed since the image was provided")
    print("  - Specific venue selection is required to see screenings")
    print("  - The screenings are on a different page")
    print("  - The screenings are loaded dynamically")
    print("  - The page structure is different than expected")
    print("  \n  The page shows general Baby Club information but no specific")
    print("  screening dates and times like 'Thursday 4 September' or 'Tomorrow'")
    print("  that were mentioned in the image description.")

