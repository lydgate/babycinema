#!/usr/bin/env python3
"""
Baby-Friendly Film Finder
A dedicated tool for finding baby-friendly cinema screenings with dates and times.

This modular version imports individual cinema parsers from the baby_cinema_parsers package.
"""

import argparse
import sys
from datetime import datetime
from collections import defaultdict

# Import configuration
try:
    from config import VENUE_CONFIG, get_venue_config, is_configurable, validate_venues, get_available_venues
except ImportError:
    print("Warning: config.py not found. Using default configuration.")
    print("Copy config.example.py to config.py to customize venues for your area.")
    from config.example import VENUE_CONFIG, get_venue_config, is_configurable, validate_venues, get_available_venues

# Import cinema parsers
from baby_cinema_parsers import (
    fetch_rio_baby_screenings,
    fetch_barbican_baby_screenings,
    fetch_phoenix_baby_screenings,
    fetch_arthouse_baby_screenings,
    fetch_picturehouse_baby_screenings,
    fetch_curzon_baby_screenings,
    fetch_everyman_baby_screenings,
    fetch_lexi_baby_screenings,
)


def get_available_cinemas():
    """Return a dictionary of available cinema functions and their descriptions"""
    cinema_functions = {
        'barbican': fetch_barbican_baby_screenings,
        'phoenix': fetch_phoenix_baby_screenings,
        'arthouse': fetch_arthouse_baby_screenings,
        'picturehouse': fetch_picturehouse_baby_screenings,
        'curzon': fetch_curzon_baby_screenings,
        'everyman': fetch_everyman_baby_screenings,
        'rio': fetch_rio_baby_screenings,
        'lexi': fetch_lexi_baby_screenings,
    }
    
    available_cinemas = {}
    for cinema_id, function in cinema_functions.items():
        config = get_venue_config(cinema_id)
        if config:
            available_cinemas[cinema_id] = {
                'function': function,
                'description': config['description'],
                'url': config['url'],
                'venues': config['venues'],
                'configurable': config.get('configurable', False)
            }
    
    return available_cinemas


def generate_calendar_html(screenings, venues_with_no_films=None):
    """Generate a calendar-style HTML view of baby-friendly screenings"""
    
    if venues_with_no_films is None:
        venues_with_no_films = set()
    
    # Get current time for timestamp
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Build venue URLs from configuration
    main_venue_urls = {}
    for cinema_id, config in VENUE_CONFIG.items():
        for venue in config['venues']:
            main_venue_urls[venue] = config['url']
    
    # Group screenings by date
    screenings_by_date = defaultdict(list)
    for screening in screenings:
        date_key = screening['datetime'].strftime('%Y-%m-%d')
        screenings_by_date[date_key].append(screening)
    
    # Sort dates
    sorted_dates = sorted(screenings_by_date.keys())
    
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Baby-Friendly Film Calendar</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #ff69b4;
            margin-bottom: 10px;
        }}
        .timestamp {{
            color: #666;
            font-size: 14px;
            margin-top: 10px;
            font-style: italic;
        }}
        .urls-section {{
            max-width: 800px;
            margin: 0 auto 30px auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .urls-header {{
            background: #ff69b4;
            color: white;
            padding: 15px 20px;
            font-weight: bold;
            font-size: 18px;
        }}
        .urls-content {{
            padding: 20px;
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            justify-content: center;
        }}
        .venue-urls {{
            margin-bottom: 0;
        }}
        .venue-name {{
            font-weight: bold;
            font-size: 16px;
        }}
        .venue-name a {{
            color: #007bff;
            text-decoration: none;
            padding: 8px 12px;
            background: #f8f9fa;
            border-radius: 5px;
            border-left: 3px solid #ff69b4;
            display: inline-block;
        }}
        .venue-name a:hover {{
            text-decoration: underline;
            background: #e9ecef;
        }}
        .venue-name a.no-films {{
            color: #dc3545;
            border-left: 3px solid #dc3545;
        }}
        .venue-name a.no-films:hover {{
            background: #f8d7da;
        }}
        .calendar {{
            max-width: 800px;
            margin: 0 auto;
        }}
        .date-group {{
            background: white;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .date-header {{
            background: #ff69b4;
            color: white;
            padding: 15px 20px;
            font-weight: bold;
            font-size: 18px;
        }}
        .screenings {{
            padding: 0;
        }}
        .screening {{
            padding: 15px 20px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .screening:last-child {{
            border-bottom: none;
        }}
        .screening-info {{
            flex: 1;
        }}
        .screening-title {{
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
        }}
        .screening-title a:hover {{
            text-decoration: underline !important;
            color: #007bff !important;
        }}
        .screening-venue {{
            color: #666;
            font-size: 14px;
        }}
        .screening-time {{
            background: #ff69b4;
            color: white;
            padding: 8px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        .no-screenings {{
            padding: 20px;
            text-align: center;
            color: #666;
            font-style: italic;
        }}
        .filter-controls {{
            text-align: center;
            margin-bottom: 20px;
        }}
        .filter-controls select {{
            padding: 10px 15px;
            border: 2px solid #ff69b4;
            border-radius: 5px;
            font-size: 16px;
            background: white;
        }}
        .hidden {{
            display: none !important;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🍼 Baby-Friendly Film Calendar</h1>
        <p>Find baby-friendly cinema screenings in London</p>
        <p class="timestamp">Page generated: {current_time}</p>
    </div>
    
    <div class="filter-controls">
        <select id="venueFilter" onchange="filterContent()">
            <option value="all">All Venues</option>
"""
    
    # Add filter options for all configured venues
    for cinema_id, config in VENUE_CONFIG.items():
        for venue in config['venues']:
            html += f'            <option value="{venue}">{venue}</option>\n'
    
    html += """        </select>
    </div>
    
    <div class="urls-section" id="urlsSection">
        <div class="urls-header">📋 Scraped URLs by Venue</div>
        <div class="urls-content">
"""
    
    # Add URL sections for each venue
    for venue, url in main_venue_urls.items():
        # Apply red styling if venue has no films
        css_class = "no-films" if venue in venues_with_no_films else ""
        html += f"""
            <div class="venue-urls" data-venue="{venue}">
                <div class="venue-name">
                    <a href="{url}" target="_blank" class="{css_class}">{venue}</a>
                </div>
            </div>
"""
    
    html += """
        </div>
    </div>
    
    <div class="calendar">
"""
    
    if not sorted_dates:
        html += """
        <div class="no-screenings">
            <h3>No baby-friendly screenings found</h3>
            <p>Check back later for upcoming screenings!</p>
        </div>
        """
    else:
        for date_key in sorted_dates:
            date_obj = datetime.strptime(date_key, '%Y-%m-%d')
            date_display = date_obj.strftime('%A, %B %d, %Y')
            
            html += f"""
        <div class="date-group">
            <div class="date-header">{date_display}</div>
            <div class="screenings">
"""
            
            # Sort screenings by time
            day_screenings = sorted(screenings_by_date[date_key], key=lambda x: x['datetime'])
            
            for screening in day_screenings:
                time_display = screening['datetime'].strftime('%I:%M %p')
                html += f"""
                <div class="screening" data-venue="{screening['venue']}">
                    <div class="screening-info">
                        <div class="screening-title">
                            <a href="{screening['url']}" target="_blank" style="color: inherit; text-decoration: none;">
                                {screening['title']}
                            </a>
                        </div>
                        <div class="screening-venue">{screening['venue']}</div>
                    </div>
                    <div class="screening-time">{time_display}</div>
                </div>
"""
            
            html += """
            </div>
        </div>
"""
    
    html += """
    </div>
    
    <script>
        function filterContent() {
            const filter = document.getElementById('venueFilter').value;
            
            // Filter URL sections
            const venueUrls = document.querySelectorAll('.venue-urls');
            venueUrls.forEach(venueUrl => {
                const venue = venueUrl.getAttribute('data-venue');
                if (filter === 'all' || venue === filter) {
                    venueUrl.style.display = 'block';
                } else {
                    venueUrl.style.display = 'none';
                }
            });
            
            // Filter screenings
            const screenings = document.querySelectorAll('.screening');
            screenings.forEach(screening => {
                const venue = screening.getAttribute('data-venue');
                if (filter === 'all' || venue === filter) {
                    screening.style.display = 'flex';
                } else {
                    screening.style.display = 'none';
                }
            });
        }
    </script>
</body>
</html>
"""
    
    return html


def main():
    """Main function to fetch baby-friendly screenings and generate calendar"""
    parser = argparse.ArgumentParser(
        description='Baby-Friendly Film Calendar Generator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python baby_friendly.py                                    # Scan all cinemas
  python baby_friendly.py --cinemas barbican                 # Scan only Barbican
  python baby_friendly.py --cinemas phoenix picturehouse     # Scan Phoenix and Picturehouse
  python baby_friendly.py --list                             # List available cinemas
  python baby_friendly.py --list-venues                      # List available venues
  python baby_friendly.py --everyman-venues "Muswell Hill" "Hampstead"  # Custom Everyman venues
  python baby_friendly.py --picturehouse-venues "London - Brixton"      # Custom Picturehouse venues
  python baby_friendly.py --debug                            # Enable debug mode
        """
    )
    
    parser.add_argument(
        '--cinemas', 
        nargs='+', 
        choices=['barbican', 'phoenix', 'arthouse', 'picturehouse', 'curzon', 'everyman', 'rio', 'lexi'],
        help='Specific cinemas to scan (default: all)'
    )
    parser.add_argument(
        '--list', 
        action='store_true',
        help='List available cinemas and exit'
    )
    parser.add_argument(
        '--list-venues',
        action='store_true',
        help='List available venues for each cinema chain'
    )
    parser.add_argument(
        '--everyman-venues',
        nargs='+',
        help='Specific Everyman venues to scan (e.g., "Muswell Hill" "Hampstead")'
    )
    parser.add_argument(
        '--picturehouse-venues',
        nargs='+',
        help='Specific Picturehouse venues to scan (e.g., "London - Crouch End" "London - Finsbury Park")'
    )
    parser.add_argument(
        '--curzon-venues',
        nargs='+',
        help='Specific Curzon venues to scan (e.g., "Hoxton" "Aldgate")'
    )
    parser.add_argument(
        '--debug', 
        action='store_true',
        help='Enable debug mode (save page content to files)'
    )
    
    args = parser.parse_args()
    
    # Get available cinemas
    available_cinemas = get_available_cinemas()
    
    # Handle --list option
    if args.list:
        print("🍼 Available Cinemas:")
        print("=" * 50)
        for cinema_id, cinema_info in available_cinemas.items():
            print(f"{cinema_id:12} - {cinema_info['description']}")
            print(f"{'':12}   {cinema_info['url']}")
            if cinema_info.get('configurable'):
                venues = ', '.join(cinema_info['venues'])
                print(f"{'':12}   Venues: {venues}")
        print()
        return
    
    # Handle --list-venues option
    if args.list_venues:
        print("🍼 Available Venues by Cinema Chain:")
        print("=" * 50)
        for cinema_id, cinema_info in available_cinemas.items():
            print(f"\n{cinema_id.upper()}:")
            if cinema_info.get('configurable'):
                print(f"  Configurable venues: {', '.join(cinema_info['venues'])}")
                print(f"  All available venues: {', '.join(get_available_venues(cinema_id))}")
            else:
                print(f"  Single venue: {', '.join(cinema_info['venues'])}")
        print()
        return
    
    print("🍼 Baby-Friendly Film Calendar Generator")
    print("=" * 50)
    
    # Determine which cinemas to scan
    if args.cinemas:
        cinemas_to_scan = args.cinemas
        print(f"Scanning selected cinemas: {', '.join(cinemas_to_scan)}")
    else:
        cinemas_to_scan = list(available_cinemas.keys())
        print("Scanning all available cinemas")
    
    # Enable debug mode
    debug_mode = args.debug
    if debug_mode:
        print("Debug mode enabled - page content will be saved to files")
    
    # Build venue overrides from command line arguments
    venue_overrides = {}
    if args.everyman_venues:
        venue_overrides['everyman'] = args.everyman_venues
    if args.picturehouse_venues:
        venue_overrides['picturehouse'] = args.picturehouse_venues
    if args.curzon_venues:
        venue_overrides['curzon'] = args.curzon_venues
    
    # Fetch screenings from selected sources
    all_screenings = []
    venues_with_no_films = set()
    
    for cinema_id in cinemas_to_scan:
        if cinema_id in available_cinemas:
            cinema_info = available_cinemas[cinema_id]
            print(f"\nFetching {cinema_info['description']}...")
            
            # Get venues for this cinema (use override if provided)
            venues = venue_overrides.get(cinema_id, cinema_info.get('venues', []))
            if venues:
                print(f"  Venues: {', '.join(venues)}")
            
            try:
                # Pass venues to the function if it's configurable
                if cinema_info.get('configurable') and venues:
                    # Validate venues
                    if not validate_venues(cinema_id, venues):
                        print(f"  Skipping {cinema_id} due to invalid venues")
                        continue
                    
                    # Call function with venues parameter
                    screenings = cinema_info['function'](debug_mode=debug_mode, venues=venues)
                else:
                    # Call function without venues parameter
                    screenings = cinema_info['function'](debug_mode=debug_mode)
                
                all_screenings.extend(screenings)
                print(f"Found {len(screenings)} screenings from {cinema_id}")
                
                # Track venues with no films
                if len(screenings) == 0:
                    venue_name = cinema_info['description'].split(' - ')[0]
                    venues_with_no_films.add(venue_name)
                    print(f"❌ No films found for {venue_name}")
                    
            except Exception as e:
                print(f"Error fetching {cinema_id}: {e}")
                # Also mark as no films if there was an error
                venue_name = cinema_info['description'].split(' - ')[0]
                venues_with_no_films.add(venue_name)
        else:
            print(f"Unknown cinema: {cinema_id}")
    
    # Sort all screenings by datetime
    all_screenings.sort(key=lambda x: x['datetime'])
    
    print(f"\nTotal baby-friendly screenings found: {len(all_screenings)}")
    
    # Generate HTML calendar
    html_content = generate_calendar_html(all_screenings, venues_with_no_films)
    
    # Write to file
    with open('baby_friendly_calendar.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("✅ Generated baby_friendly_calendar.html")
    
    if not args.debug:
        print("\nNext steps for improvement:")
        print("1. Parse actual dates from Phoenix and other venues")
        print("2. Add more sophisticated date/time extraction")
        print("3. Consider using browser automation for dynamic content")
        print("4. Add booking links and ticket prices")


if __name__ == "__main__":
    main()
