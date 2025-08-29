"""
Baby-Friendly Cinema Configuration

This file allows users to configure which venues to scan for each cinema chain.
Users can customize this file to match their local area and preferences.
"""

# Venue configuration for each cinema chain
VENUE_CONFIG = {
    'everyman': {
        'venues': ['Muswell Hill', 'Hampstead', 'King\'s Cross', 'Screen on the Green'],
        'description': 'Everyman Cinema - Baby Club',
        'url': 'https://www.everymancinema.com/events/26734-baby-club/',
        'configurable': True
    },
    'picturehouse': {
        'venues': ['London - Crouch End', 'London - Finsbury Park'],
        'description': 'Picturehouse - Watch with Baby',
        'url': 'https://www.picturehouses.com/event-details/0000000008/watch-with-baby/100',
        'configurable': True
    },
    'curzon': {
        'venues': ['Hoxton', 'Aldgate'],
        'description': 'Curzon - Baby Club',
        'url': 'https://www.curzon.com/community-screenings/baby-club/',
        'configurable': True
    },
    'barbican': {
        'venues': ['Barbican Centre'],
        'description': 'Barbican Centre - Parent & Baby Screenings',
        'url': 'https://www.barbican.org.uk/whats-on/series/parent-and-baby-screenings',
        'configurable': False  # Single venue
    },
    'phoenix': {
        'venues': ['Phoenix Cinema'],
        'description': 'Phoenix Cinema - Bring Up Baby',
        'url': 'https://www.phoenixcinema.co.uk/bring-up-baby',
        'configurable': False  # Single venue
    },
    'arthouse': {
        'venues': ['Arthouse Crouch End'],
        'description': 'Arthouse Crouch End - Babes in Arms',
        'url': 'https://www.arthousecrouchend.co.uk/babes-in-arms/',
        'configurable': False  # Single venue
    },
    'rio': {
        'venues': ['Rio Cinema Dalston'],
        'description': 'Rio Cinema Dalston - Carers & Babies',
        'url': 'https://riocinema.org.uk/Rio.dll/WhatsOn?pg=68902&sp=70040',
        'configurable': False  # Single venue
    },
    'lexi': {
        'venues': ['The Lexi Cinema'],
        'description': 'The Lexi Cinema - Baby-Friendly Screenings (Monday 11am)',
        'url': 'https://thelexicinema.co.uk/TheLexiCinema.dll/WhatsOn?pg=2&sp=0',
        'configurable': False  # Single venue
    }
}

# Available venues for each chain (for reference and validation)
AVAILABLE_VENUES = {
    'everyman': [
        'Muswell Hill', 'Hampstead', 'King\'s Cross', 'Screen on the Green',
        'Belsize Park', 'Canary Wharf', 'Chelsea', 'Clapham', 'Crystal Palace',
        'East Dulwich', 'Greenwich', 'Hackney', 'Islington', 'Maida Vale',
        'Peckham', 'Stratford', 'Tottenham Court Road', 'Wimbledon'
    ],
    'picturehouse': [
        'London - Crouch End', 'London - Finsbury Park', 'London - Central',
        'London - Clapham', 'London - Hackney', 'London - Stratford',
        'London - Brixton', 'London - Greenwich', 'London - Islington'
    ],
    'curzon': [
        'Hoxton', 'Aldgate', 'Bloomsbury', 'Camden', 'Chelsea', 'Croydon',
        'Hackney', 'Hammersmith', 'Mayfair', 'Richmond', 'Soho', 'Victoria'
    ]
}

def get_venue_config(cinema_id):
    """Get venue configuration for a specific cinema"""
    return VENUE_CONFIG.get(cinema_id, {})

def get_available_venues(cinema_id):
    """Get list of available venues for a cinema chain"""
    return AVAILABLE_VENUES.get(cinema_id, [])

def is_configurable(cinema_id):
    """Check if a cinema chain supports venue configuration"""
    config = VENUE_CONFIG.get(cinema_id, {})
    return config.get('configurable', False)

def validate_venues(cinema_id, venues):
    """Validate that the specified venues are available for the cinema chain"""
    if not is_configurable(cinema_id):
        return True  # Non-configurable cinemas don't need validation
    
    available = get_available_venues(cinema_id)
    if not available:  # No validation list available
        return True
    
    for venue in venues:
        if venue not in available:
            print(f"Warning: '{venue}' is not in the known venues for {cinema_id}")
            print(f"Available venues: {', '.join(available)}")
            return False
    return True


