# FlashForge 3D printer for Home Assistant

[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)
[![hacs][hacsbadge]][hacs]

Monitor and control a FlashForge 3D printer from Home Assistant over your local network.
No cloud account is needed.

This is my personal version of [joseffallman/hass_flashforge][upstream], the original
integration by Josef Fällman. **For most people the original is the one to use.** I try
changes here on my own Adventurer 5M first and offer the useful ones back to the original,
so this version should get smaller over time.

## What's different here

Already part of the original (in its v0.2.2 pre-releases): one shared camera connection for
several viewers, and the time remaining and finish time sensors.

Not in the original at the moment:

- **Steadier current layer.** The printer sometimes reports the layer too high for one
  update. While printing, the layer sensor shows the lower of the last two readings, so it
  can be one update late.
- **Rides out short printer glitches.** When the printer misses an update, the sensors keep
  their last values and it's asked again after 30 seconds. They only become unavailable if
  it doesn't answer then either.
- **Clearer errors**, for example why the printer is unavailable, a print can't start or a
  button did nothing.
- **Camera and buttons in step with the sensors**, so they become unavailable and come back
  together.
- **Diagnostics download** for bug reports, without the serial number and IP address.
- **Smaller changes**: actions give up when the printer stops answering, starting a print
  needs a file name without line breaks or control characters, and the camera doesn't
  follow redirects.

I'm offering all of these to the original as pull requests.

## Compatibility

| Printer | Firmware | Status |
|---|---|---|
| Adventurer 5M | 5.2.0 | Tested, used daily |
| Adventurer 5M Pro, AD5X | | Should work (same network protocol), not tested |
| Adventurer 3 / 4 | | Supported by the original integration, not tested with this fork |
| Creator 5 / 5 Pro | | Not supported: according to community documentation it doesn't have the network protocol this integration uses |

If you use it on another printer or firmware, please open an issue with the diagnostics
file (see [Reporting a problem](#reporting-a-problem)) so the table can be updated.

## Installation

Requires Home Assistant 2026.6 or newer.

### Through HACS (recommended)

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add `https://github.com/bradyjh17/hass_flashforge` with the type **Integration**.
3. Find **FlashForge** in HACS, download it and restart Home Assistant.

### Manually

Copy the `custom_components/flashforge` folder from this repository into the
`custom_components` folder of your Home Assistant configuration, then restart Home Assistant.

### Switching from the original integration

This fork uses the same integration name (`flashforge`), so only one of the two can be
installed. In HACS, remove the original repository, add this one as above and restart.
Your printer should stay set up with its entities and history, because this fork builds
the entity IDs the same way as the original.

## Setup

Go to **Settings → Devices & services → Add integration** and search for **FlashForge**.

- Leave the IP address empty to search for the printer on your network, or enter it.
  Searching only works when the printer is on the same network as Home Assistant; on a
  separate network (VLAN), enter the IP address.
- The port is `8899` (the default).

Give the printer a fixed IP address in your router so Home Assistant can keep finding it.
If its address does change, add the integration again and search for the printer or type
the new IP address; the existing printer is moved to it.

## What you get

Default names (you can rename them in Home Assistant):

| Entity | What it shows or does |
|---|---|
| Status | Printer state, for example `READY`, `BUILDING_FROM_SD` (printing), `PAUSED`, `BUILDING_COMPLETED` |
| Print Status | Raw status line from the printer |
| Job Percentage | Print progress in % |
| File | File being printed |
| Print Layer / Layers | Current layer and total layers |
| Job Remaining / Job End | Estimated time remaining and finish time |
| Move Mode | Motion state reported by the printer |
| Extruder and Bed Current / Target | Nozzle and bed temperature and their targets |
| Camera | The printer camera, when it has one |
| Light | The printer light, on and off |
| Abort, Continue, Pause, Print File (buttons) | Control the current print, or print the file chosen in File list |
| File list (select) | Files stored on the printer |

Sensor entity IDs start with the printer's name, or its serial number when the printer
doesn't report a name, for example `sensor.myprinter_status`.

Actions (services) are also available: `flashforge.pause`, `flashforge.continue_print`,
`flashforge.abort`, `flashforge.print_file` and `flashforge.get_file_names`.

## Good to know

- **Time remaining and finish time are estimates.** The printer doesn't report the time
  left, so they are worked out from how fast the progress goes up. They stay empty until
  the print is about 10 % in, can be well off early in a print, and get close towards the
  end. For a "nearly done" notification, trigger on progress (for example 80 %) and read
  the finish time then.
- **The `flashforge.print_file` action needs the printer READY.** After a print finishes, clear the bed and
  confirm on the printer's screen first.
- **`flashforge.print_file` needs the name of a file** stored on the printer, without line
  breaks or control characters.
- **The printer is polled every 60 seconds** over your local network. You can change that
  (30 to 600 seconds) in the options of the integration. If the printer is switched off,
  its entities show as unavailable until it is back.

### Example: notify when a print finishes

```yaml
automation:
  - alias: "3D print finished"
    triggers:
      - trigger: state
        entity_id: sensor.myprinter_status
        from: BUILDING_FROM_SD
        to: BUILDING_COMPLETED
    actions:
      - action: notify.notify
        data:
          message: "{{ states('sensor.myprinter_file') }} has finished."
```

Replace `myprinter` with the start of your printer's entity IDs (see
**Settings → Devices & services → FlashForge → entities**).

## Reporting a problem

1. Go to **Settings → Devices & services → FlashForge**, open the three-dot menu and choose
   **Download diagnostics**. The file leaves out the printer's serial number, IP address,
   MAC address and name, and file names. Home Assistant also adds a section listing your Home Assistant version and
   other custom integrations; look through it before attaching.
2. If it also happens with the original integration, please
   [report it there](https://github.com/joseffallman/hass_flashforge/issues), so everybody
   gets the fix. Otherwise [open an issue here][issues] with your printer model, firmware
   version and the file.

## Credits and licence

Based on [hass_flashforge][upstream] by Josef Fällman, and the [ffpp][ffpp] library.
The time remaining and finish time sensors come from
[pull request #118](https://github.com/joseffallman/hass_flashforge/pull/118) by da4id.
MIT licence, see [LICENSE](LICENSE).

[upstream]: https://github.com/joseffallman/hass_flashforge
[ffpp]: https://pypi.org/project/ffpp/
[issues]: https://github.com/bradyjh17/hass_flashforge/issues
[commits-shield]: https://img.shields.io/github/commit-activity/y/bradyjh17/hass_flashforge.svg?style=for-the-badge
[commits]: https://github.com/bradyjh17/hass_flashforge/commits/main
[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[license-shield]: https://img.shields.io/github/license/bradyjh17/hass_flashforge.svg?style=for-the-badge
