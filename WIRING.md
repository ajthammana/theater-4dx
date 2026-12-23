# Wiring and first playback

## Rack

![Signal path](rack.svg)

Power down the rack before moving cables. Note the original Pioneer input name so the Harmony activity continues to select it.

```text
Fire TV HDMI plug --> HDA-915 HDMI IN
                       |-- HDMI OUT -- 3 ft HDMI --> VSX-90 original HDMI IN
                       |                              |-- HDMI OUT --> projector
                       |                              '-- SUB 1 --> BKA1000-P --> seats
                       '-- analog L (white) / R (red)
                              --> 3.5 mm stereo TRS --> Cubilux LINE IN --> Pi USB-A
```

Use the supplied OREI adapter. Keep the Pi and Fire TV on their own power supplies. Leave Zone 2 unused. Select Bitstream if marked and keep ARC off. In Fire TV Settings > Display & Sounds > Audio > Surround Sound choose Dolby Digital if available. Check the Pioneer’s input format and the USB signal together. Try stereo PCM to diagnose a silent analog feed. Restore Dolby Digital and confirm surround again. If bypassing the extractor restores picture or sound, leave the Fire TV directly connected until the format issue is resolved.

After installation, stop the service before opening the input. Play a loud scene and run the meter.

```sh
sudo systemctl stop theater-4dx
arecord -l
alsamixer
/opt/theater-4dx/.venv/bin/python /opt/theater-4dx/main.py --inputs
sudoedit /etc/theater/config.yaml
/opt/theater-4dx/.venv/bin/python /opt/theater-4dx/main.py --levels
```

Select the Cubilux by a unique name from the input list. Each of the five lines reports one second. The gate should open during loud playback. Near clip and Overflow should stay False. Lower capture gain if peaks repeatedly approach 1.0. Repeat in silence before adjusting silence_rms. The meter discards the samples.

## Seating and outlets

![Room layout](room.svg)

Pair the strip and plugs in the appropriate TP-Link app on the same home network. Reserve their IP addresses. Use one charger per switched AC socket. The strip’s common USB ports cannot select individual scents.

| AC outlet | Exact alias | Load |
|---|---|---|
| 1 | Coffee | Fresh brewed coffee |
| 2 | Alcohol | Bourbon fragrance |
| 3 | Gunfire | Cordite fragrance |
| 4 | Bombs | Woodsmoke fragrance |
| 5 | Rain | Petrichor fragrance |
| 6 | Forest | Pine fragrance |
| A | Theater Wind | Two Vornado 530 fans, one behind each row |
| B | Theater Fog | Evergreen fogger beside row 2 |

Verify oil compatibility and dosing in the diffuser instructions. Use plain water in the fogger. Keep plugs and strip elevated above the tank, away from spray. Place the fogger on a tray. Fit the 3/4 inch Y with nominal 3 ft and 7 ft rising branches to rows 2 and 1. Allow extra length for a route clear of aisles and recliner travel. Avoid low spots and do not aim mist at faces. Leave the fogger disconnected if its instructions do not permit this installation.

## Lighting

Keep the RM4 in sight of the LED receiver. In BroadLink, choose Lamp if available and learn separate star ON, OFF and Meteor commands. Create Star Ceiling On with ON followed by Meteor, then create Star Ceiling Off. The Pi replays separately learned local packets. See the [setup guide](README.md#room-control). Only teach Meteor if it selects a repeatable mode. Leave the existing door relay exclusively under Harmony control.
