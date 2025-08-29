"""
Barbican Baby-Friendly Screenings Parser

This module handles scraping baby-friendly screenings from the Barbican Centre,
specifically their "Parent & Baby Screenings" series.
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


def fetch_barbican_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from Barbican with dates and times"""
    screenings = []
    url = "https://www.barbican.org.uk/whats-on/series/parent-and-baby-screenings"
    
    try:
        print("Fetching Barbican baby-friendly screenings...")
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Debug mode
            save_debug_page(soup.get_text(), response.text, 'barbican', url, debug_mode)
            
            # Look for event titles in the new structure
            title_elements = soup.find_all('h2', class_='listing-title listing-title--event')
            
            for title_elem in title_elements:
                title_text = title_elem.get_text().strip()
                
                # Check if this is a baby-friendly screening
                if 'Parent & Baby Screening:' in title_text:
                    # Extract the film title
                    title = title_text.replace('Parent & Baby Screening:', '').strip()
                    
                    # Find the parent container to look for date/time and individual URL
                    parent_container = title_elem.find_parent('div', class_='search-listing')
                    if parent_container:
                        # Look for the film URL - usually in an <a> tag wrapping the title
                        film_url = url  # Default to main page
                        title_link = title_elem.find('a') or parent_container.find('a')
                        if title_link and title_link.get('href'):
                            film_url = "https://www.barbican.org.uk" + title_link.get('href')
                        
                        # Look for the time element with datetime attribute
                        time_elem = parent_container.find('time')
                        if time_elem:
                            # Get the datetime attribute (ISO format)
                            datetime_attr = time_elem.get('datetime')
                            if datetime_attr:
                                try:
                                    # Parse the ISO datetime (e.g., "2025-08-30T10:15:00Z")
                                    # Note: The datetime is in UTC, but the display time is local
                                    # For simplicity, we'll use the display text
                                    display_text = time_elem.get_text().strip()
                                    
                                    # Parse the display text (e.g., "Sat 30 Aug 2025, 11:15")
                                    # This is more reliable than the UTC datetime
                                    date_match = re.search(r'(\w{3})\s+(\d{1,2})\s+(\w{3})\s+(\d{4}),\s+(\d{1,2}):(\d{2})', display_text)
                                    
                                    if date_match:
                                        day_name, day, month, year, hour, minute = date_match.groups()
                                        
                                        # Convert month name to number
                                        month_num = datetime.strptime(month, '%b').month
                                        
                                        # Create datetime object
                                        screening_datetime = datetime(int(year), month_num, int(day), int(hour), int(minute))
                                        
                                        # Only include future screenings
                                        if screening_datetime > datetime.now():
                                            screenings.append({
                                                'title': title,
                                                'datetime': screening_datetime,
                                                'venue': 'Barbican',
                                                'url': film_url,
                                                'source': 'barbican_baby'
                                            })
                                except Exception as e:
                                    print(f"Error parsing date for {title}: {e}")
            
            print(f"Found {len(screenings)} future Barbican baby-friendly screenings")
        else:
            print(f"Error fetching Barbican: HTTP {response.status_code}")
    except Exception as e:
        print(f"Error fetching Barbican: {e}")
    
    return screenings

