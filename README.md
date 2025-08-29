# Baby-Friendly Cinema Finder

A dedicated tool for finding baby-friendly cinema screenings in London, designed specifically for parents planning cinema trips with infants.

## Features

- **Calendar-style layout** - Organized by date for easy planning
- **Time-specific screenings** - Shows actual screening times, not just film titles
- **Venue filtering** - Filter by specific cinema chains and venues
- **Configurable venues** - Customize which cinemas to scan for your local area
- **Future-only listings** - Only shows upcoming screenings
- **Mobile-friendly design** - Responsive layout for on-the-go planning

## Quick Start

### 1. Install Dependencies

```bash
pip install requests beautifulsoup4 playwright
playwright install chromium
```

### 2. Configure Venues (Optional)

Copy the example configuration and customize it for your area:

```bash
cp config.example.py config.py
```

Edit `config.py` to include your local cinemas. For example, if you're in South London:

```python
VENUE_CONFIG = {
    'everyman': {
        'venues': ['Clapham', 'Crystal Palace', 'Peckham'],  # Your local venues
        'description': 'Everyman Cinema - Baby Club',
        'url': 'https://www.everymancinema.com/events/26734-baby-club/',
        'configurable': True
    },
    # ... other cinemas
}
```

### 3. Run the Tool

```bash
# Scan all cinemas
python3 baby_friendly.py

# Scan only specific cinemas
python3 baby_friendly.py --cinemas everyman picturehouse

# Use custom venues for specific chains
python3 baby_friendly.py --everyman-venues "Clapham" "Crystal Palace"

# List available cinemas and venues
python3 baby_friendly.py --list-venues
```

## Supported Venues

### Configurable Cinema Chains

These cinema chains support multiple venues and can be customized:

#### Everyman Cinemas
- **Available venues**: Muswell Hill, Hampstead, King's Cross, Screen on the Green, Belsize Park, Canary Wharf, Chelsea, Clapham, Crystal Palace, East Dulwich, Greenwich, Hackney, Islington, Maida Vale, Peckham, Stratford, Tottenham Court Road, Wimbledon

#### Picturehouse
- **Available venues**: London - Crouch End, London - Finsbury Park, London - Central, London - Clapham, London - Hackney, London - Stratford, London - Brixton, London - Greenwich, London - Islington

#### Curzon
- **Available venues**: Hoxton, Aldgate, Bloomsbury, Camden, Chelsea, Croydon, Hackney, Hammersmith, Mayfair, Richmond, Soho, Victoria

### Single Venue Cinemas

These cinemas have only one location:

- **Barbican Centre** - Parent & Baby Screenings
- **Phoenix Cinema** - Bring Up Baby
- **Arthouse Crouch End** - Babes in Arms
- **Rio Cinema Dalston** - Carers & Babies
- **The Lexi Cinema** - Baby-Friendly Screenings

## Usage Examples

### Basic Usage

```bash
# Generate calendar for all cinemas
python3 baby_friendly.py

# Generate calendar for specific cinemas
python3 baby_friendly.py --cinemas everyman picturehouse

# Enable debug mode (saves page content to files)
python3 baby_friendly.py --debug
```

### Venue Configuration

```bash
# List all available venues
python3 baby_friendly.py --list-venues

# Use custom venues for Everyman
python3 baby_friendly.py --everyman-venues "Clapham" "Crystal Palace"

# Use custom venues for Picturehouse
python3 baby_friendly.py --picturehouse-venues "London - Brixton" "London - Clapham"

# Use custom venues for Curzon
python3 baby_friendly.py --curzon-venues "Richmond" "Chelsea"

# Combine multiple custom venues
python3 baby_friendly.py --everyman-venues "Clapham" --picturehouse-venues "London - Brixton"
```

### Information Commands

```bash
# List available cinemas
python3 baby_friendly.py --list

# List available venues by cinema chain
python3 baby_friendly.py --list-venues
```

## Configuration

### Customizing Venues

1. Copy the example configuration:
   ```bash
   cp config.example.py config.py
   ```

2. Edit `config.py` to customize venues for your area:
   ```python
   VENUE_CONFIG = {
       'everyman': {
           'venues': ['Clapham', 'Crystal Palace', 'Peckham'],  # Your local venues
           'description': 'Everyman Cinema - Baby Club',
           'url': 'https://www.everymancinema.com/events/26734-baby-club/',
           'configurable': True
       },
       # ... customize other cinemas
   }
   ```

3. Run the tool - it will automatically use your custom configuration.

### Configuration Options

- **venues**: List of venue names to scan
- **description**: Display name for the cinema chain
- **url**: Source URL for baby-friendly screenings
- **configurable**: Whether this cinema supports multiple venues

## Output

The tool generates `baby_friendly_calendar.html` with:

- **Calendar view** - Screenings organized by date
- **Venue filtering** - Dropdown to filter by specific venues
- **Direct links** - Click to visit cinema websites
- **Mobile-friendly** - Responsive design for phones and tablets

## Automation

### Cron Job Setup

Set up automatic updates with cron:

```bash
# Edit crontab
crontab -e

# Add line to run every day at 9am
0 9 * * * cd /path/to/baby-friendly-cinema-finder && python3 baby_friendly.py
```

### Deployment Script

Use the included deployment script:

```bash
./deploy_baby_friendly.sh
```

## Troubleshooting

### Common Issues

1. **"config.py not found"** - Copy the example configuration:
   ```bash
   cp config.example.py config.py
   ```

2. **No screenings found** - Some cinemas may not have current baby-friendly screenings. Try:
   ```bash
   python3 baby_friendly.py --debug
   ```

3. **Playwright errors** - Install Playwright browser:
   ```bash
   playwright install chromium
   ```

### Debug Mode

Enable debug mode to save page content for troubleshooting:

```bash
python3 baby_friendly.py --debug
```

This creates debug files that can help identify issues with specific cinema websites.

## Contributing

To add support for a new venue:

1. Create a new parser function in `baby_cinema_parsers/`
2. Add the venue to the configuration in `config.py`
3. Update the `__init__.py` file to export the new function
4. Test with `python3 baby_friendly.py --debug`

## Technical Details

### Architecture

- **Modular parsers** - Each cinema has its own parser module
- **Configuration-driven** - Venues and settings in config files
- **Command-line interface** - Flexible options for different use cases
- **HTML output** - Self-contained calendar view

### Dependencies

- **requests** - HTTP requests for web scraping
- **beautifulsoup4** - HTML parsing
- **playwright** - Browser automation for dynamic content
- **Standard library** - datetime, argparse, collections

## License

This project is open source. Feel free to use and modify for your own needs.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Enable debug mode to get more information
3. Review the configuration examples


