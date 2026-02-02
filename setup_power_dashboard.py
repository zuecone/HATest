#!/usr/bin/env python3
"""
Home Assistant Power Dashboard Setup Script

This script connects to your Home Assistant instance, discovers power/energy sensors,
and creates a dashboard for monitoring daily power usage.

Usage:
    python3 setup_power_dashboard.py
"""

import urllib.request
import urllib.error
import json
import ssl

# Configuration
HA_URL = "http://192.168.68.123:8123"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiIxYjI0MTIyYTM3Zjc0YWMyOTY0MzdhOGJmNDdkNTM5YSIsImlhdCI6MTc3MDA2NzQyMiwiZXhwIjoyMDg1NDI3NDIyfQ.3FeRcMJx-umdbuAhMeOvxnr0jDlaw0yQhayvXgicXpo"


def make_request(endpoint, method="GET", data=None):
    """Make an authenticated request to Home Assistant API."""
    url = f"{HA_URL}/api/{endpoint}"
    headers = {
        "Authorization": f"Bearer {HA_TOKEN}",
        "Content-Type": "application/json",
    }

    req = urllib.request.Request(url, headers=headers, method=method)
    if data:
        req.data = json.dumps(data).encode('utf-8')

    try:
        # Create SSL context that doesn't verify (for local instances)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.reason}")
        try:
            error_body = e.read().decode()
            print(f"Response: {error_body}")
        except:
            pass
        return None
    except urllib.error.URLError as e:
        print(f"URL Error: {e.reason}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def get_all_states():
    """Get all entity states from Home Assistant."""
    return make_request("states")


def find_power_sensors(states):
    """Find all power and energy related sensors."""
    power_keywords = [
        'power', 'energy', 'watt', 'kwh', 'consumption', 'usage',
        'electricity', 'voltage', 'current', 'ampere'
    ]

    power_sensors = []
    energy_sensors = []

    for entity in states:
        entity_id = entity.get('entity_id', '')
        friendly_name = entity.get('attributes', {}).get('friendly_name', '')
        unit = entity.get('attributes', {}).get('unit_of_measurement', '')
        device_class = entity.get('attributes', {}).get('device_class', '')
        state = entity.get('state', '')

        # Check if it's a sensor
        if not entity_id.startswith('sensor.'):
            continue

        # Check for power sensors (W, kW)
        if device_class == 'power' or unit in ['W', 'kW', 'mW']:
            power_sensors.append({
                'entity_id': entity_id,
                'friendly_name': friendly_name,
                'unit': unit,
                'state': state,
                'device_class': device_class
            })
            continue

        # Check for energy sensors (kWh, Wh)
        if device_class == 'energy' or unit in ['kWh', 'Wh', 'MWh']:
            energy_sensors.append({
                'entity_id': entity_id,
                'friendly_name': friendly_name,
                'unit': unit,
                'state': state,
                'device_class': device_class
            })
            continue

        # Check by name keywords
        name_lower = (entity_id + friendly_name).lower()
        if any(kw in name_lower for kw in power_keywords):
            if unit in ['W', 'kW', 'mW']:
                power_sensors.append({
                    'entity_id': entity_id,
                    'friendly_name': friendly_name,
                    'unit': unit,
                    'state': state,
                    'device_class': device_class
                })
            elif unit in ['kWh', 'Wh', 'MWh']:
                energy_sensors.append({
                    'entity_id': entity_id,
                    'friendly_name': friendly_name,
                    'unit': unit,
                    'state': state,
                    'device_class': device_class
                })

    return power_sensors, energy_sensors


def generate_dashboard_yaml(power_sensors, energy_sensors):
    """Generate a Lovelace dashboard YAML configuration."""

    cards = []

    # Title card
    cards.append({
        'type': 'markdown',
        'content': '# Power Usage Dashboard\nMonitor your daily power consumption'
    })

    # Energy summary cards (if we have energy sensors)
    if energy_sensors:
        # Create gauge cards for main energy sensors
        for sensor in energy_sensors[:4]:  # Limit to first 4
            cards.append({
                'type': 'gauge',
                'entity': sensor['entity_id'],
                'name': sensor['friendly_name'] or sensor['entity_id'].replace('sensor.', '').replace('_', ' ').title(),
                'min': 0,
                'max': 100,
                'severity': {
                    'green': 0,
                    'yellow': 50,
                    'red': 80
                }
            })

        # Energy history graph
        cards.append({
            'type': 'history-graph',
            'title': 'Energy Consumption History',
            'hours_to_show': 24,
            'entities': [{'entity': s['entity_id']} for s in energy_sensors[:5]]
        })

        # Statistics graph for energy
        if len(energy_sensors) > 0:
            cards.append({
                'type': 'statistics-graph',
                'title': 'Daily Energy Statistics',
                'entities': [s['entity_id'] for s in energy_sensors[:3]],
                'stat_types': ['mean', 'min', 'max'],
                'days_to_show': 7
            })

    # Power monitoring cards
    if power_sensors:
        # Current power entities card
        cards.append({
            'type': 'entities',
            'title': 'Current Power Usage',
            'entities': [s['entity_id'] for s in power_sensors[:10]]
        })

        # Power history graph
        cards.append({
            'type': 'history-graph',
            'title': 'Power Usage History',
            'hours_to_show': 24,
            'entities': [{'entity': s['entity_id']} for s in power_sensors[:5]]
        })

    # Energy distribution card (if available)
    if energy_sensors:
        cards.append({
            'type': 'energy-distribution',
            'title': 'Energy Distribution',
            'link_dashboard': True
        })

    dashboard = {
        'title': 'Power Dashboard',
        'views': [{
            'title': 'Daily Power Usage',
            'path': 'power-usage',
            'icon': 'mdi:lightning-bolt',
            'cards': cards
        }]
    }

    return dashboard


def create_dashboard_via_api(dashboard_config):
    """Create a dashboard using the Home Assistant API."""

    # First, get existing dashboards
    dashboards = make_request("lovelace/dashboards")

    # Check if power-dashboard already exists
    dashboard_exists = False
    if dashboards:
        for d in dashboards:
            if d.get('url_path') == 'power-dashboard':
                dashboard_exists = True
                break

    if not dashboard_exists:
        # Create new dashboard
        new_dashboard = {
            'url_path': 'power-dashboard',
            'title': 'Power Dashboard',
            'icon': 'mdi:lightning-bolt',
            'require_admin': False,
            'show_in_sidebar': True
        }

        result = make_request("lovelace/dashboards", method="POST", data=new_dashboard)
        if result is None:
            print("Note: Could not create dashboard via API. You may need to create it manually.")

    # Set dashboard configuration
    config_endpoint = "lovelace/dashboards/power-dashboard/config"
    result = make_request(config_endpoint, method="POST", data=dashboard_config)

    return result


def save_yaml_config(dashboard_config, filename="power_dashboard.yaml"):
    """Save the dashboard configuration as a YAML file."""
    import yaml

    try:
        with open(filename, 'w') as f:
            yaml.dump(dashboard_config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        print(f"Dashboard configuration saved to {filename}")
        return True
    except ImportError:
        # If PyYAML is not available, save as JSON
        with open(filename.replace('.yaml', '.json'), 'w') as f:
            json.dump(dashboard_config, f, indent=2)
        print(f"Dashboard configuration saved to {filename.replace('.yaml', '.json')}")
        return True
    except Exception as e:
        print(f"Error saving config: {e}")
        return False


def main():
    print("=" * 60)
    print("Home Assistant Power Dashboard Setup")
    print("=" * 60)
    print(f"\nConnecting to: {HA_URL}")

    # Test connection
    print("\n1. Testing connection...")
    api_status = make_request("")
    if api_status is None:
        print("Failed to connect to Home Assistant.")
        print("\nPlease verify:")
        print("  - Home Assistant is running")
        print("  - The URL is correct")
        print("  - The token is valid")
        return

    print(f"   Connected! Message: {api_status.get('message', 'OK')}")

    # Get all states
    print("\n2. Fetching all entities...")
    states = get_all_states()
    if states is None:
        print("Failed to fetch entity states.")
        return

    print(f"   Found {len(states)} entities")

    # Find power sensors
    print("\n3. Discovering power/energy sensors...")
    power_sensors, energy_sensors = find_power_sensors(states)

    print(f"\n   Power sensors found ({len(power_sensors)}):")
    for sensor in power_sensors:
        print(f"   - {sensor['entity_id']}: {sensor['state']} {sensor['unit']}")

    print(f"\n   Energy sensors found ({len(energy_sensors)}):")
    for sensor in energy_sensors:
        print(f"   - {sensor['entity_id']}: {sensor['state']} {sensor['unit']}")

    if not power_sensors and not energy_sensors:
        print("\n   No power/energy sensors found!")
        print("   Make sure you have power monitoring devices configured.")
        return

    # Generate dashboard
    print("\n4. Generating dashboard configuration...")
    dashboard_config = generate_dashboard_yaml(power_sensors, energy_sensors)

    # Save configuration locally
    print("\n5. Saving dashboard configuration...")
    save_yaml_config(dashboard_config)

    # Try to create dashboard via API
    print("\n6. Creating dashboard in Home Assistant...")
    result = create_dashboard_via_api(dashboard_config)

    if result is not None:
        print("   Dashboard created successfully!")
        print(f"\n   View your dashboard at: {HA_URL}/power-dashboard")
    else:
        print("   Could not create dashboard via API.")
        print("\n   To manually add the dashboard:")
        print("   1. Go to Settings > Dashboards")
        print("   2. Click 'Add Dashboard'")
        print("   3. Choose 'New dashboard from scratch'")
        print("   4. Edit the dashboard and use Raw Configuration Editor")
        print("   5. Paste the contents of power_dashboard.yaml")

    print("\n" + "=" * 60)
    print("Setup complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
