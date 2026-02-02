# Home Assistant Power Dashboard Setup

This repository contains tools to set up a power usage dashboard in your Home Assistant instance.

## Quick Start

### Option 1: Automatic Setup (Recommended)

Run the Python script to automatically discover your power sensors and create a dashboard:

```bash
python3 setup_power_dashboard.py
```

The script will:
1. Connect to your Home Assistant instance
2. Discover all power and energy sensors
3. Generate a customized dashboard configuration
4. Attempt to create the dashboard via the API
5. Save the configuration to `power_dashboard.yaml` for reference

### Option 2: Manual Setup

1. Copy the contents of `power_dashboard_template.yaml`
2. In Home Assistant, go to **Settings > Dashboards**
3. Click **Add Dashboard** > **New dashboard from scratch**
4. Name it "Power Dashboard" and save
5. Open the new dashboard and click the three dots menu > **Edit Dashboard**
6. Click the three dots menu again > **Raw configuration editor**
7. Paste the YAML content and replace the sensor entity IDs with your actual sensors

## Configuration

### Finding Your Sensors

To find your power/energy sensors in Home Assistant:

1. Go to **Developer Tools > States**
2. Filter by `sensor.`
3. Look for sensors with:
   - `device_class: power` (measured in W or kW)
   - `device_class: energy` (measured in kWh or Wh)
   - Names containing "power", "energy", "consumption", etc.

### Customizing the Dashboard

Edit the entity IDs in the YAML to match your sensors:

```yaml
# Replace this:
entity: sensor.daily_energy

# With your actual sensor:
entity: sensor.your_actual_energy_sensor
```

## Connection Details

The script is configured for:
- **URL**: `http://192.168.68.123:8123`
- **Token**: Pre-configured in the script

To change these, edit the `HA_URL` and `HA_TOKEN` variables in `setup_power_dashboard.py`.

## Troubleshooting

### "Failed to connect to Home Assistant"
- Verify Home Assistant is running
- Check the URL is correct (no trailing slash)
- Ensure your token is valid (create a new one if needed)

### No sensors found
- Make sure you have power monitoring devices configured
- Check that the sensors are reporting values (not `unavailable`)

### Dashboard not appearing
- Refresh your browser
- Check the sidebar settings in Home Assistant
- Try creating the dashboard manually using the template

## Files

- `setup_power_dashboard.py` - Automated setup script
- `power_dashboard_template.yaml` - Dashboard template for manual setup
- `power_dashboard.yaml` - Generated configuration (created by script)
