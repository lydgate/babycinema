"""
Arthouse Crouch End Baby-Friendly Screenings Parser

This module handles scraping baby-friendly screenings from Arthouse Crouch End,
specifically their "Babes in Arms" screenings.
"""

import re
import requests
from datetime import datetime
from bs4 import BeautifulSoup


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


def fetch_arthouse_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from Arthouse with dates and times"""
    screenings = []
    url = "https://www.arthousecrouchend.co.uk/babes-in-arms/"
    
    try:
        print("Fetching Arthouse baby-friendly screenings...")
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for the specific date and time information
            # The page shows "Tuesday 26th August at 12.30pm"
            content = soup.get_text()
            
            # Debug mode
            save_debug_page(content, response.text, 'arthouse', url, debug_mode)
            
            # Look for date patterns like "Tuesday 26th August"
            date_match = re.search(r'(\w+)\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\w+)\s+at\s+(\d{1,2})\.(\d{2})(am|pm)', content, re.IGNORECASE)
            
            if date_match:
                day_name, day, month, hour, minute, ampm = date_match.groups()
                
                # Convert month name to number
                month_num = datetime.strptime(month, '%B').month
                
                # Convert 12-hour to 24-hour format
                hour = int(hour)
                if ampm.upper() == 'PM' and hour != 12:
                    hour += 12
                elif ampm.upper() == 'AM' and hour == 12:
                    hour = 0
                
                # Assume current year unless specified
                year = datetime.now().year
                
                # Create datetime object
                screening_datetime = datetime(year, month_num, int(day), hour, int(minute))
                
                # If the date has passed this year, check if it's within a reasonable window
                # Only bump to next year if it's more than 30 days in the past
                if screening_datetime < datetime.now():
                    days_ago = (datetime.now() - screening_datetime).days
                    if days_ago > 30:  # More than 30 days ago - assume next year
                        screening_datetime = screening_datetime.replace(year=year + 1)
                    # Otherwise, keep current year (maybe it's a recent past event that should be filtered out)
                
                # Look for film title - it's in a heading after the date
                # Look for h3 elements that contain the film title
                film_title = None
                h3_elements = soup.find_all('h3')
                for h3 in h3_elements:
                    title_text = h3.get_text().strip()
                    # Skip empty or very short titles
                    if title_text and len(title_text) > 3:
                        # This should be the film title
                        film_title = title_text
                        break
                
                # If no h3 found, try h2 or other headings
                if not film_title:
                    for heading in soup.find_all(['h1', 'h2', 'h4', 'h5']):
                        title_text = heading.get_text().strip()
                        if title_text and len(title_text) > 3 and 'The Life' in title_text:
                            film_title = title_text
                            break
                
                # Only include future screenings
                if screening_datetime > datetime.now():
                    screenings.append({
                        'title': film_title,
                        'datetime': screening_datetime,
                        'venue': 'Arthouse Crouch End',
                        'url': url,
                        'source': 'arthouse_baby'
                    })
            
            print(f"Found {len(screenings)} Arthouse baby-friendly screenings")
        else:
            print(f"Error fetching Arthouse: HTTP {response.status_code}")
    except Exception as e:
        print(f"Error fetching Arthouse: {e}")
    
    return screenings

