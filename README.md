# lovingcool-aio-linux

Linux feeder for the Lovingcool ("Topika") AIO pump-head digital display (model AK-03, USB `5131:200b`).
The vendor software is Windows-only; without it the display shows `8 8 8` forever. This script
sends the display live **CPU temperature, usage, frequency and power**.

Tested on: Ryzen 5 1600 (k10temp + RAPL), Linux 6.x, Python 3.14. Not tested on Intel or other AIO models.
Other Lovingcool/OEM displays on the same vendor ID (`5131`) may use different protocols.

## Install

    git clone https://github.com/lonesheldon/lovingcool-aio-linux && cd lovingcool-aio-linux && ./install.sh

This installs `aio_live.py` to `/usr/local/lib/aio-display/` and a hardened systemd service
(`aio-display`) that starts at boot, restarts on failure and survives replugging the device.

    systemctl status aio-display
    journalctl -u aio-display -n 20 --no-pager
    sudo systemctl restart aio-display
    sudo systemctl disable --now aio-display     # remove autostart

## Manual use

    sudo python3 -I aio_live.py                  # dry run: shows sources found + an example packet
    sudo python3 -I aio_live.py --go             # stream live data (Ctrl-C to stop)
    sudo python3 -I aio_live.py --go --test      # fixed test values for 8 s (41C 12% 65W 4.2GHz)
    sudo python3 -I aio_live.py --go --mode N    # display-mode byte (0-3), meaning per model unknown

The display goes blank if the stream stops, so it must run continuously (the service does this).

## Data sources

- Temperature: `k10temp`/`coretemp`/`zenpower` hwmon
- Usage: `/proc/stat`
- Frequency: average `scaling_cur_freq`
- Power: Intel RAPL `energy_uj` (package) or `zenpower` `power1_input`. Needs root; reads 0 if no source exists.

## Protocol notes (reverse-engineered)

HID raw device, 64-byte output report, no report IDs. The vendor app's packet array has the report-ID
byte first; on the wire the first byte is dropped, so the device receives `packet[1:] + 00`.
Sent every 200 ms. Byte indexes below are in the vendor's array (before dropping byte 0):

| idx | meaning |
|-----|---------|
| 0-3 | `01 00 01 02` header |
| 4, 5 | CPU temp integer, hundredths |
| 6 | 0 = Celsius, 1 = Fahrenheit |
| 7 | CPU usage % |
| 8, 9 | CPU power W integer, hundredths (byte 35 = W / 100) |
| 10, 11 | CPU frequency MHz / 100, MHz % 100 |
| 14-23 | GPU equivalents, fan values (unused on this display) |
| 26-33 | date/time: century, year, month, day, hour, minute, second, weekday |
| 34 | memory usage % |
| 37, 41, 42, 48 | display mode |
| 38 | cycle interval (s) |
| 40 | "dark flash" flag |

`tools_field_probe.py` is the probe that was used to find which fields the display renders.
This project does not touch the display's firmware-update (IAP/OTA) commands, and neither should you.

## Legal

Independent interoperability work. Not affiliated with Lovingcool. The vendor's software is not included.
