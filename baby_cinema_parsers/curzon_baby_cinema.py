"""
Curzon Baby Club Screenings Parser

This module handles scraping baby-friendly screenings from Curzon cinemas,
specifically their "Baby Club" screenings. Uses Playwright for dynamic content
and interactive cinema/date selection.
"""

import re
import requests
from datetime import datetime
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


def fetch_curzon_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from Curzon baby club with dates and times"""
    screenings = []
    url = "https://www.curzon.com/community-screenings/baby-club/"
    
    try:
        print("Fetching Curzon baby club screenings...")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Navigate to the baby club page
            page.goto(url, wait_until='networkidle')
            page.wait_for_timeout(3000)
            
            # Handle cookie consent if it appears
            _handle_cookie_consent(page)
            
            # First, try to close any open modal that might be blocking clicks
            _close_modal_if_present(page)
            
            # Look for the "Cinemas" button that opens the modal
            _click_cinemas_button(page)
            
            # Set cinemas to Hoxton and Aldgate in the modal
            target_cinemas = ['Hoxton', 'Aldgate']
            selected_cinemas = _select_target_cinemas(page, target_cinemas)
            
            print(f"  Successfully selected {len(selected_cinemas)} cinemas: {selected_cinemas}")
            
            # Click the SAVE button in the modal
            _save_cinema_selection(page)
            
            # Wait for the page to update with the selected cinemas
            page.wait_for_timeout(3000)
            
            # Get the updated page content
            page_text = page.text_content('body')
            page_html = page.content()
            
            # Debug mode
            save_debug_page(page_text, page_html, 'curzon', url, debug_mode)
            
            # Now look for and click on available dates (white-on-black dates)
            screenings.extend(_process_available_dates(page, debug_mode, url))
            
            browser.close()
            
            print(f"Found {len(screenings)} Curzon baby club screenings")
            
    except Exception as e:
        print(f"Error fetching Curzon: {e}")
    
    return screenings


def _handle_cookie_consent(page):
    """Handle cookie consent if it appears"""
    try:
        accept_cookies = page.locator('button:has-text("Accept"), button:has-text("Accept All"), button:has-text("OK")').first
        if accept_cookies.is_visible(timeout=2000):
            accept_cookies.click()
            print("  Accepted cookies")
            page.wait_for_timeout(1000)
    except:
        pass


def _close_modal_if_present(page):
    """Try to close any open modal that might be blocking clicks"""
    try:
        # Look for modal close button or try to close modal
        close_button = page.locator('button[aria-label*="Close"], .v-modal__close-button, .modal-close, button:has-text("×"), button:has-text("✕")').first
        if close_button.is_visible():
            close_button.click()
            print("  Closed modal dialog")
            page.wait_for_timeout(1000)
        else:
            # Try pressing Escape key to close modal
            page.keyboard.press('Escape')
            print("  Pressed Escape to close modal")
            page.wait_for_timeout(1000)
    except Exception as e:
        print(f"  Error closing modal: {e}")


def _click_cinemas_button(page):
    """Look for and click the Cinemas button"""
    try:
        # Look for the pink/black Cinemas button
        cinemas_button = page.locator('button:has-text("CINEMAS"), a:has-text("CINEMAS"), .v-button:has-text("Cinemas")').first
        if cinemas_button.is_visible():
            cinemas_button.click()
            print("  Clicked CINEMAS button to open modal")
            page.wait_for_timeout(2000)
        else:
            print("  CINEMAS button not found, trying alternative selectors")
            # Try alternative selectors for cinema selection
            cinemas_selectors = [
                'button:has-text("Cinemas")',
                'a:has-text("Cinemas")',
                '.v-button:has-text("Cinemas")',
                '[data-testid="cinema-selector"]',
                '.cinema-selector'
            ]
            for selector in cinemas_selectors:
                try:
                    cinema_elem = page.locator(selector).first
                    if cinema_elem.is_visible():
                        cinema_elem.click()
                        print(f"  Found cinema selector: {selector}")
                        page.wait_for_timeout(2000)
                        break
                except:
                    continue
    except Exception as e:
        print(f"  Error clicking CINEMAS button: {e}")


def _select_target_cinemas(page, target_cinemas):
    """Select target cinemas in the modal"""
    selected_cinemas = []
    
    for cinema in target_cinemas:
        try:
            # First try to find the cinema in the list
            cinema_option = page.locator(f'text={cinema}').first
            if cinema_option.is_visible():
                cinema_option.click()
                print(f"  Selected {cinema}")
                selected_cinemas.append(cinema)
                page.wait_for_timeout(1000)
            else:
                print(f"  {cinema} not found in list, trying search")
                # Try typing in search
                try:
                    search_input = page.locator('input[placeholder*="Search"], input[type="search"], input[placeholder*="cinema"]').first
                    if search_input.is_visible():
                        search_input.fill(cinema)
                        page.wait_for_timeout(1000)
                        # Look for dropdown option
                        option = page.locator(f'text={cinema}').first
                        if option.is_visible():
                            option.click()
                            print(f"  Selected {cinema} via search")
                            selected_cinemas.append(cinema)
                            page.wait_for_timeout(1000)
                except Exception as search_error:
                    print(f"  Search failed for {cinema}: {search_error}")
                    
        except Exception as e:
            print(f"  Error selecting {cinema}: {e}")
    
    return selected_cinemas


def _save_cinema_selection(page):
    """Click the SAVE button in the modal"""
    try:
        save_button = page.locator('button:has-text("SAVE"), button:has-text("Save"), .v-button:has-text("Save")').first
        if save_button.is_visible():
            save_button.click()
            print("  Clicked SAVE button")
            page.wait_for_timeout(2000)
        else:
            print("  SAVE button not found")
    except Exception as e:
        print(f"  Error clicking SAVE button: {e}")


def _process_available_dates(page, debug_mode, url):
    """Process available dates and extract screenings"""
    screenings = []
    
    try:
        # First, try to find and click on available dates that are already visible
        # Skip past dates as they won't have screenings
        print("  Looking for available dates that are already visible")
        available_date_clicked = False
        
        # Look for available dates using CSS class selectors
        # Available dates have the button class without --inactive
        try:
            # Look for date buttons that are NOT inactive (i.e., have screenings)
            available_date_buttons = page.locator('button.v-date-picker-date__button:not(.v-date-picker-date__button--inactive)').all()
            
            print(f"  Found {len(available_date_buttons)} available date buttons")
            
            # Collect all screenings from all available dates
            all_screenings_from_dates = []
            
            for button in available_date_buttons:
                if button.is_visible():
                    # Get the date text from the spans inside
                    date_spans = button.locator('.v-display-text-part').all()
                    if len(date_spans) >= 3:
                        day_name = date_spans[0].text_content().strip()
                        day_num = date_spans[1].text_content().strip()
                        month = date_spans[2].text_content().strip()
                        
                        # Skip "Today" and look for actual dates
                        if day_name.upper() != 'TODAY':
                            button.click()
                            print(f"  Clicked on available date: {day_name}{day_num}{month}")
                            page.wait_for_timeout(2000)
                            available_date_clicked = True
                            
                            # Get the updated page content after clicking the date
                            page_text_after_click = page.text_content('body')
                            
                            # Extract screenings from this date
                            date_screenings = extract_screenings_from_page(page, page_text_after_click, day_name, day_num, month)
                            all_screenings_from_dates.extend(date_screenings)
                            
                            print(f"  Found {len(date_screenings)} screenings for {day_name}{day_num}{month}")
            
            # Add all screenings found from dates to the main screenings list
            screenings.extend(all_screenings_from_dates)
            
        except Exception as e:
            print(f"  Error finding available dates via CSS: {e}")
        
        # If CSS approach didn't work, try other methods
        if not available_date_clicked:
            screenings.extend(_fallback_date_selection(page))
        
        # Debug mode - save the final page content
        page_text = page.text_content('body')
        page_html = page.content()
        save_debug_page(page_text, page_html, 'curzon_after_dates', url, debug_mode)
        
    except Exception as e:
        print(f"  Error clicking on dates: {e}")
    
    return screenings


def _fallback_date_selection(page):
    """Fallback methods for date selection"""
    screenings = []
    available_date_clicked = False
    
    # Try direct text approach
    try:
        # Look for any available dates in the page text
        available_date_buttons = page.locator('button.v-date-picker-date__button:not(.v-date-picker-date__button--inactive)').all()
        for button in available_date_buttons:
            if button.is_visible():
                button_text = button.text_content().strip()
                if button_text and button_text.upper() != 'TODAY':
                    button.click()
                    print(f"  Clicked on available date via text: {button_text}")
                    page.wait_for_timeout(2000)
                    available_date_clicked = True
                    break
    except Exception as e:
        print(f"  Error with fallback date approach: {e}")
    
    # If direct text approach didn't work, try button selectors
    if not available_date_clicked:
        available_date_selectors = [
            'button[style*="background-color: black"], button[style*="background: black"]',
            'button[class*="active"], button[class*="selected"]',
            'button[style*="color: white"][style*="background"]',
            '.date-picker button:not([disabled])',
            'button:has-text("TUE"), button:has-text("WED")',
            '[role="button"]:has-text("TUE"), [role="button"]:has-text("WED")'
        ]
        
        for selector in available_date_selectors:
            try:
                date_buttons = page.locator(selector).all()
                for button in date_buttons:
                    if button.is_visible():
                        button_text = button.text_content().strip()
                        # Look for available dates (any future dates with screenings)
                        if (button_text and len(button_text) > 0 and 
                            button_text != "Today" and 
                            # Must have day name and number (format like TueXSep, WedXOct, etc)
                            (re.match(r'(TUE|MON|WED|THU|FRI|SAT|SUN)\s*\d{1,2}\s*[A-Z]{3}', button_text, re.IGNORECASE) or
                             re.match(r'(TUE|MON|WED|THU|FRI|SAT|SUN)\d{1,2}[A-Z]{3}', button_text, re.IGNORECASE))):
                            button.click()
                            print(f"  Clicked on available date: {button_text}")
                            page.wait_for_timeout(2000)
                            available_date_clicked = True
                            break
                if available_date_clicked:
                    break
            except Exception as e:
                continue
    
    # Try arrow navigation if still no dates found
    if not available_date_clicked:
        screenings.extend(_navigate_with_arrows(page))
    
    return screenings


def _navigate_with_arrows(page):
    """Navigate using arrows to find more dates"""
    screenings = []
    
    print("  No available dates found, looking for arrow to navigate to more dates")
    arrow_clicked = False
    max_arrow_clicks = 5  # Limit to prevent infinite loops
    
    available_date_selectors = [
        'button[style*="background-color: black"], button[style*="background: black"]',
        'button[class*="active"], button[class*="selected"]',
        'button[style*="color: white"][style*="background"]',
        '.date-picker button:not([disabled])',
        'button:has-text("TUE"), button:has-text("WED")',
        '[role="button"]:has-text("TUE"), [role="button"]:has-text("WED")'
    ]
    
    for click_attempt in range(max_arrow_clicks):
        try:
            # Look for next arrow button
            next_arrow = page.locator('button[aria-label*="Next"], button:has-text("→"), .date-picker-next, .next-arrow, button[aria-label*="right"]').first
            if next_arrow.is_visible():
                # Check if arrow appears to be enabled (not grayed out)
                arrow_style = next_arrow.get_attribute('style') or ''
                arrow_class = next_arrow.get_attribute('class') or ''
                
                # If arrow doesn't appear disabled, click it
                if 'disabled' not in arrow_class.lower() and 'gray' not in arrow_style.lower():
                    next_arrow.click()
                    print(f"  Clicked next arrow (attempt {click_attempt + 1}) to reveal more dates")
                    page.wait_for_timeout(2000)
                    arrow_clicked = True
                    
                    # After clicking arrow, look for available dates (white-on-black)
                    available_date_clicked = False
                    for selector in available_date_selectors:
                        try:
                            date_buttons = page.locator(selector).all()
                            for button in date_buttons:
                                if button.is_visible():
                                    button_text = button.text_content().strip()
                                    # Look for available dates specifically
                                    if (button_text and len(button_text) > 0 and 
                                        button_text != "Today" and 
                                        # Must have day name and number (format like TueXSep, WedXOct, etc)
                                        (re.match(r'(TUE|MON|WED|THU|FRI|SAT|SUN)\s*\d{1,2}\s*[A-Z]{3}', button_text, re.IGNORECASE) or
                                         re.match(r'(TUE|MON|WED|THU|FRI|SAT|SUN)\d{1,2}[A-Z]{3}', button_text, re.IGNORECASE))):
                                        button.click()
                                        print(f"  Clicked on available date after arrow: {button_text}")
                                        page.wait_for_timeout(2000)
                                        available_date_clicked = True
                                        break
                            if available_date_clicked:
                                break
                        except Exception as e:
                            continue
                    
                    if available_date_clicked:
                        print("  Successfully found and clicked on an available date after arrow navigation")
                        break
                else:
                    print("  Arrow appears to be disabled (grayed out)")
                    break
            else:
                print("  Next arrow not found")
                break
        except Exception as e:
            print(f"  Error checking/clicking arrow: {e}")
            break
    
    return screenings


def extract_screenings_from_page(page, page_text, day_name, day_num, month):
    """Extract screenings from a specific date page"""
    date_screenings = []
    
    try:
        # Look for film titles using CSS class selector
        found_films = set()
        try:
            # Look for film titles using the v-film-title__text class
            film_title_elements = page.locator('.v-film-title__text').all()
            for element in film_title_elements:
                if element.is_visible():
                    film_title = element.text_content().strip()
                    if (film_title and 
                        len(film_title) > 2 and 
                        len(film_title) < 50 and
                        'cookie' not in film_title.lower() and
                        'privacy' not in film_title.lower() and
                        'policy' not in film_title.lower() and
                        'runtime' not in film_title.lower() and
                        'showtime' not in film_title.lower()):
                        
                        found_films.add(film_title)
                        print(f"    Found film via CSS class: {film_title}")
        except Exception as e:
            print(f"    Error finding films via CSS class: {e}")
        
        # Look for showtimes and booking URLs using CSS class selector
        found_showtimes, found_booking_urls = _extract_showtimes_and_urls(page)
        
        # Look for cinema names using CSS class selector
        found_cinemas = _extract_cinema_names(page)
        
        # Parse the date
        current_year = datetime.now().year
        try:
            month_num = datetime.strptime(month, '%b').month
            screening_date = datetime(current_year, month_num, int(day_num))
            if screening_date < datetime.now():
                screening_date = screening_date.replace(year=current_year + 1)
        except Exception as e:
            print(f"    Error parsing date: {e}")
            return date_screenings
        
        # Create screenings for this date
        date_screenings.extend(_create_screenings(found_films, found_showtimes, found_booking_urls, 
                                                found_cinemas, screening_date))
    
    except Exception as e:
        print(f"    Error extracting screenings from page: {e}")
    
    return date_screenings


def _extract_showtimes_and_urls(page):
    """Extract showtimes and booking URLs"""
    found_showtimes = []
    found_booking_urls = []
    
    try:
        # Look for showtime buttons that contain the time and booking URL
        showtime_buttons = page.locator('button[class*="showtime"], a[class*="showtime"], .v-showtime-button').all()
        for button in showtime_buttons:
            if button.is_visible():
                # Get the time from the datetime attribute or text content
                time_element = button.locator('.v-showtime-button__detail-start-time').first
                if time_element.is_visible():
                    time_text = time_element.text_content().strip()
                    datetime_attr = time_element.get_attribute('datetime')
                    
                    if datetime_attr:
                        # Parse ISO datetime format
                        try:
                            dt = datetime.fromisoformat(datetime_attr.replace('Z', '+00:00'))
                            hour = str(dt.hour)
                            minute = str(dt.minute).zfill(2)
                            ampm = 'PM' if dt.hour >= 12 else 'AM'
                            found_showtimes.append((hour, minute, ampm))
                            print(f"    Found showtime via datetime: {hour}:{minute} {ampm}")
                        except:
                            pass
                    elif time_text:
                        # Parse time text like "12:00"
                        time_match = re.match(r'(\d{1,2}):(\d{2})', time_text)
                        if time_match:
                            hour, minute = time_match.groups()
                            # Assume PM for baby club screenings (typically afternoon)
                            ampm = 'PM'
                            found_showtimes.append((hour, minute, ampm))
                            print(f"    Found showtime via text: {hour}:{minute} {ampm}")
                    
                    # Get the booking URL
                    booking_url = _extract_booking_url(button)
                    if booking_url:
                        found_booking_urls.append(booking_url)
                        print(f"    Found booking URL: {booking_url}")
                    else:
                        # Fallback to main baby club page
                        found_booking_urls.append('https://www.curzon.com/community-screenings/baby-club/')
                        print(f"    No booking URL found, using fallback")
    
    except Exception as e:
        print(f"    Error finding showtimes via CSS class: {e}")
        
    # Fallback: if we didn't find any booking URLs, use the main page
    if not found_booking_urls and found_showtimes:
        found_booking_urls = ['https://www.curzon.com/community-screenings/baby-club/'] * len(found_showtimes)
    
    return found_showtimes, found_booking_urls


def _extract_booking_url(button):
    """Extract booking URL from a showtime button"""
    booking_url = None
    try:
        # Try to get href if it's a link
        booking_url = button.get_attribute('href')
        if booking_url and not booking_url.startswith('http'):
            booking_url = f"https://www.curzon.com{booking_url}"
    except:
        pass
    
    # If no href, try data attributes
    if not booking_url:
        try:
            booking_url = button.get_attribute('data-url') or button.get_attribute('data-href')
            if booking_url and not booking_url.startswith('http'):
                booking_url = f"https://www.curzon.com{booking_url}"
        except:
            pass
    
    # If still no URL, try to find a parent link
    if not booking_url:
        try:
            parent_link = button.locator('xpath=ancestor::a[contains(@href, "/ticketing/") or contains(@href, "/seats/")]').first
            if parent_link.is_visible():
                booking_url = parent_link.get_attribute('href')
                if booking_url and not booking_url.startswith('http'):
                    booking_url = f"https://www.curzon.com{booking_url}"
        except:
            pass
    
    return booking_url


def _extract_cinema_names(page):
    """Extract cinema names from the page"""
    found_cinemas = []
    try:
        # Look for cinemas using the v-showtime-picker-site-details__heading class
        cinema_elements = page.locator('.v-showtime-picker-site-details__heading').all()
        for element in cinema_elements:
            if element.is_visible():
                cinema_name = element.text_content().strip()
                if cinema_name and cinema_name.upper() in ['HOXTON', 'ALDGATE']:
                    found_cinemas.append(cinema_name.upper())
                    print(f"    Found cinema via CSS class: {cinema_name}")
    except Exception as e:
        print(f"    Error finding cinemas via CSS class: {e}")
    
    return found_cinemas


def _create_screenings(found_films, found_showtimes, found_booking_urls, found_cinemas, screening_date):
    """Create screening objects from extracted data"""
    date_screenings = []
    
    for film_title in found_films:
        for i, (hour, minute, ampm) in enumerate(found_showtimes):
            try:
                # Convert 12-hour to 24-hour format
                hour = int(hour)
                if ampm and ampm.upper() == 'PM' and hour != 12:
                    hour += 12
                elif ampm and ampm.upper() == 'AM' and hour == 12:
                    hour = 0
                
                # Create datetime object
                screening_datetime = screening_date.replace(hour=hour, minute=int(minute))
                
                # Only include future screenings
                if screening_datetime > datetime.now():
                    # Determine venue based on found cinemas
                    venue = 'Curzon Hoxton/Aldgate'
                    if found_cinemas:
                        if 'HOXTON' in found_cinemas and 'ALDGATE' in found_cinemas:
                            venue = 'Curzon Hoxton/Aldgate'
                        elif 'HOXTON' in found_cinemas:
                            venue = 'Curzon Hoxton'
                        elif 'ALDGATE' in found_cinemas:
                            venue = 'Curzon Aldgate'
                    
                    # Get the booking URL for this showtime
                    booking_url = found_booking_urls[i] if i < len(found_booking_urls) else 'https://www.curzon.com/community-screenings/baby-club/'
                    
                    date_screenings.append({
                        'title': film_title,
                        'datetime': screening_datetime,
                        'venue': venue,
                        'url': booking_url,
                        'source': 'curzon_baby'
                    })
                    print(f"    Added: {film_title} at {venue} on {screening_datetime.strftime('%Y-%m-%d %H:%M')} -> {booking_url}")
                    
            except Exception as e:
                print(f"    Error creating screening for {film_title}: {e}")
    
    return date_screenings

