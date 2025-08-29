#!/usr/bin/env python3
"""
Interactive Configuration Setup

This script helps users set up their venue configuration for the baby-friendly cinema finder.
"""

import os
import sys
from config import VENUE_CONFIG, AVAILABLE_VENUES

def print_header():
    """Print the setup header"""
    print("🍼 Baby-Friendly Cinema Finder - Configuration Setup")
    print("=" * 60)
    print("This script will help you configure venues for your local area.")
    print()

def get_user_choice(prompt, options):
    """Get user choice from a list of options"""
    while True:
        print(prompt)
        for i, option in enumerate(options, 1):
            print(f"  {i}. {option}")
        print(f"  {len(options) + 1}. Skip this cinema")
        
        try:
            choice = int(input(f"\nEnter your choice (1-{len(options) + 1}): "))
            if 1 <= choice <= len(options):
                return options[choice - 1]
            elif choice == len(options) + 1:
                return None
            else:
                print("Invalid choice. Please try again.")
        except ValueError:
            print("Please enter a number.")

def get_venue_selection(cinema_id, current_venues):
    """Get venue selection for a specific cinema"""
    available = AVAILABLE_VENUES.get(cinema_id, [])
    if not available:
        return current_venues
    
    print(f"\n📍 {cinema_id.upper()} CINEMAS")
    print("-" * 40)
    print(f"Current venues: {', '.join(current_venues)}")
    print(f"Available venues: {', '.join(available)}")
    
    choice = input("\nWould you like to customize venues for this cinema? (y/n): ").lower()
    if choice not in ['y', 'yes']:
        return current_venues
    
    selected_venues = []
    print(f"\nSelect venues for {cinema_id} (press Enter when done):")
    
    for venue in available:
        if venue in current_venues:
            default = "y"
        else:
            default = "n"
        
        response = input(f"  {venue}? (y/n) [{default}]: ").lower()
        if response == "":
            response = default
        
        if response in ['y', 'yes']:
            selected_venues.append(venue)
    
    return selected_venues if selected_venues else current_venues

def generate_config_file(updated_config):
    """Generate the config.py file"""
    config_content = '''"""
Baby-Friendly Cinema Configuration

This file allows users to configure which venues to scan for each cinema chain.
Users can customize this file to match their local area and preferences.
"""

# Venue configuration for each cinema chain
VENUE_CONFIG = {
'''
    
    for cinema_id, config in updated_config.items():
        config_content += f"    '{cinema_id}': {{\n"
        config_content += f"        'venues': {config['venues']},\n"
        config_content += f"        'description': '{config['description']}',\n"
        config_content += f"        'url': '{config['url']}',\n"
        config_content += f"        'configurable': {config['configurable']}\n"
        config_content += "    },\n"
    
    config_content += '''}

# Available venues for each chain (for reference and validation)
AVAILABLE_VENUES = {
'''
    
    for cinema_id, venues in AVAILABLE_VENUES.items():
        config_content += f"    '{cinema_id}': {venues},\n"
    
    config_content += '''}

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
'''
    
    return config_content

def main():
    """Main setup function"""
    print_header()
    
    # Check if config.py already exists
    if os.path.exists('config.py'):
        print("⚠️  config.py already exists!")
        choice = input("Do you want to overwrite it? (y/n): ").lower()
        if choice not in ['y', 'yes']:
            print("Setup cancelled.")
            return
    
    print("Let's configure venues for your local area.")
    print("For each cinema chain, you can select which venues to include.")
    print()
    
    # Update configuration based on user input
    updated_config = VENUE_CONFIG.copy()
    
    for cinema_id, config in VENUE_CONFIG.items():
        if config.get('configurable'):
            updated_venues = get_venue_selection(cinema_id, config['venues'])
            if updated_venues:
                updated_config[cinema_id]['venues'] = updated_venues
        else:
            print(f"\n📍 {cinema_id.upper()} - Single venue: {', '.join(config['venues'])}")
    
    # Generate the config file
    config_content = generate_config_file(updated_config)
    
    # Write the file
    with open('config.py', 'w') as f:
        f.write(config_content)
    
    print("\n✅ Configuration saved to config.py!")
    print("\nYour custom configuration:")
    print("-" * 40)
    for cinema_id, config in updated_config.items():
        if config.get('configurable'):
            print(f"{cinema_id}: {', '.join(config['venues'])}")
        else:
            print(f"{cinema_id}: {', '.join(config['venues'])} (single venue)")
    
    print("\n🎯 Next steps:")
    print("1. Run: python3 baby_friendly.py --list-venues")
    print("2. Run: python3 baby_friendly.py")
    print("3. Open baby_friendly_calendar.html in your browser")

if __name__ == "__main__":
    main()


