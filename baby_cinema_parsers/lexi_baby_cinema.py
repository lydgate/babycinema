"""
The Lexi Cinema Baby-Friendly Screenings Parser

This module handles scraping baby-friendly screenings from The Lexi Cinema,
specifically their Monday 11am "bring a baby" screenings.
"""

import re
import json
import requests
from datetime import datetime, timedelta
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


def fetch_lexi_baby_screenings(debug_mode=False):
    """Fetch baby-friendly screenings from The Lexi Cinema with dates and times"""
    screenings = []
    
    # The Lexi has baby-friendly screenings info on their main what's on page
    url = "https://thelexicinema.co.uk/TheLexiCinema.dll/WhatsOn?pg=2&sp=0"
    
    try:
        print("Fetching Lexi Cinema baby-friendly screenings...")
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            # Debug mode
            save_debug_page("", response.text, 'lexi', url, debug_mode)
            
            # Extract JSON data from the page which contains the cinema listings
            # The Lexi Cinema loads events via JSON with baby-friendly flags
            current_films = _extract_films_from_json(response.text, url)
            
            if current_films:
                for film_info in current_films:
                    film_title = film_info['title']
                    film_url = film_info.get('url', url)
                    screening_datetime = film_info['datetime']
                    
                    screenings.append({
                        'title': film_title,
                        'datetime': screening_datetime,
                        'venue': 'The Lexi Cinema',
                        'url': film_url,
                        'source': 'lexi_baby'
                    })
                    print(f"  Added: {film_title} on {screening_datetime.strftime('%Y-%m-%d %H:%M')}")
            else:
                print("  No baby-friendly screenings found in JSON data")
            
            print(f"Found {len(screenings)} Lexi Cinema baby-friendly screenings")
        else:
            print(f"Error fetching Lexi Cinema: HTTP {response.status_code}")
    except Exception as e:
        print(f"Error fetching Lexi Cinema: {e}")
    
    return screenings


def _extract_films_from_json(html_content, base_url):
    """Extract baby-friendly films from the JSON data embedded in the page"""
    films_with_dates = []
    
    try:
        # Look for JSON data in the HTML - it's embedded in a JavaScript variable
        # The JSON is quite large and can be malformed, so we need to be more careful
        
        # Look for the start of the Events array
        events_start = html_content.find('{"Events":[')
        if events_start == -1:
            print("  Could not find Events array start")
            return films_with_dates
            
        # Find the end of the Events array by looking for the closing bracket and brace
        # We need to count brackets to find the matching close
        bracket_count = 0
        brace_count = 0
        i = events_start
        
        while i < len(html_content):
            char = html_content[i]
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
            elif char == '[':
                bracket_count += 1
            elif char == ']':
                bracket_count -= 1
                
            # When we get back to 0 braces and 0 brackets, we've found the end
            if brace_count == 0 and bracket_count == 0:
                events_end = i + 1
                break
            i += 1
        else:
            print("  Could not find complete JSON structure")
            return films_with_dates
            
        json_str = html_content[events_start:events_end]
        print(f"  Extracted JSON of length {len(json_str)}")
        
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"  JSON parsing failed: {e}")
            # Try to clean up common JSON issues
            json_str = json_str.replace('",\n}', '"\n}')  # Remove trailing commas
            json_str = json_str.replace(',\n]', '\n]')     # Remove trailing commas before array end
            try:
                data = json.loads(json_str)
                print("  JSON parsing succeeded after cleanup")
            except json.JSONDecodeError as e2:
                print(f"  JSON parsing still failed after cleanup: {e2}")
                return films_with_dates
                
        print(f"  Found {len(data.get('Events', []))} events in JSON data")
        
        # Look through all events for baby-friendly performances
        for event in data.get('Events', []):
            event_title = event.get('Title', '')
            event_url = event.get('URL', base_url)
            
            # Check all performances for this event
            for performance in event.get('Performances', []):
                # Look for baby-friendly flag
                is_baby_friendly = performance.get('BF') == 'Y'
                
                if is_baby_friendly:
                    # Parse the date and time
                    start_date = performance.get('StartDate')  # e.g., "2025-09-01"
                    start_time = performance.get('StartTime')  # e.g., "1100"
                    
                    if start_date and start_time:
                        try:
                            # Parse date (YYYY-MM-DD format)
                            date_parts = start_date.split('-')
                            year = int(date_parts[0])
                            month = int(date_parts[1])
                            day = int(date_parts[2])
                            
                            # Parse time (HHMM format)
                            hour = int(start_time[:2])
                            minute = int(start_time[2:]) if len(start_time) > 2 else 0
                            
                            screening_datetime = datetime(year, month, day, hour, minute)
                            
                            # Only include future screenings
                            if screening_datetime >= datetime.now():
                                # Build the full URL for the event
                                if event_url.startswith('http'):
                                    full_url = event_url
                                else:
                                    full_url = f"https://thelexicinema.co.uk/{event_url}"
                                
                                films_with_dates.append({
                                    'title': event_title,
                                    'url': full_url,
                                    'datetime': screening_datetime
                                })
                                print(f"    Found baby-friendly: {event_title} on {screening_datetime.strftime('%Y-%m-%d %H:%M')}")
                            else:
                                print(f"    Skipped past screening: {event_title} on {screening_datetime.strftime('%Y-%m-%d %H:%M')}")
                                
                        except (ValueError, IndexError) as e:
                            print(f"    Error parsing date/time for {event_title}: {e}")
                    else:
                        print(f"    Missing date/time for baby-friendly {event_title}")
        else:
            print("  No JSON data found in page")
            
    except Exception as e:
        print(f"  Error parsing JSON data: {e}")
    
    return films_with_dates