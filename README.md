# AJ’s home theater setup

[Shre’s remote guide](SHRE.txt) covers everyday use. This installation starts in preview mode. No Pi or room devices have been commissioned from this PC.

[AV rack diagram](rack.svg) · [Room and power diagram](room.svg) · [Wiring and audio checks](WIRING.md)

## What happens during a movie

Harmony keeps control of the projector, receiver, Fire TV, curtains and existing room equipment. The Pi watches the Hub’s local activity state. Entering Watch Movie starts mono capture and optionally sends the RM4 Pro’s separate ON commands. Leaving that activity stops capture, clears effect timers and requests OFF. A pause keeps movie lighting active. Menus, trailers and previews can also trigger sounds. An upstream Fire TV can keep streaming when the receiver is off, so the Harmony activity matters.

The Pi runs [Google YAMNet](https://www.kaggle.com/models/google/yamnet/tfLite/classification-tflite/1) locally. Each prediction uses 15,600 samples at 16 kHz, including the extra samples for its 0.96 s analysis window. Predictions advance by 7,680 samples. Two of the last three scores for the same group must meet its threshold. Each row shares a cooldown. Wind and fog use the latest requested end time. No audio files are saved.

| Cue | Outlets | Seconds on / cooldown |
|---|---|---|
| Rain or thunderstorm | Rain, wind, fog | 5, 8, 4 / 30 |
| Explosion or fire | Bombs, wind, fog | 5, 6, 4 / 25 |
| Gunshot | Gunfire | 4 / 20 |
| Bird or wind | Forest, wind | 5, 8 / 45 |
| Pour, clink or glass | Alcohol | 4 / 45 |
| Dishes | Coffee | 4 / 45 |

These are sound associations. The [class map](https://github.com/tensorflow/models/blob/master/research/audioset/yamnet/yamnet_class_map.csv) cannot identify coffee, whiskey or a forest scene directly. All six groups are mapped in live mode. Remove either proxy group from YAML to suppress it. Below silence_rms the service clears votes and skips inference. Adjust thresholds after previewing dialogue, music and action. Audio recognition and physical effects arrive after the sound.

## Prepare the Pi

Use Raspberry Pi Imager with Raspberry Pi OS Lite 64-bit, Python 3.11 or later. Use a spare microSD card since imaging erases it. Set hostname theater, a login, SSH and Wi-Fi or Ethernet. Boot it on the same LAN as the Hub and plugs. Reserve Hub, RM4, HS300 and both plug addresses in the router. In Windows PowerShell from this folder, replace USER with the Pi login.

```
scp -r . USER@theater.local:theater
ssh USER@theater.local
cd ~/theater
bash install.sh
```

The installer fetches Python and OS packages and copies the bundled model. If upgrading the original project, stop and disable the old theater.service before starting theater-4dx. Transfer settings from the old JSON to the new YAML manually. It preserves existing configuration. In VS Code Remote SSH open ~/theater for editing. Run the Install on Pi task there after source changes, then restart the service. The runtime copy lives in /opt/theater-4dx with its own Python environment.

## Audio chain

With equipment off, connect Fire TV to OREI HDMI IN, HDMI OUT to the original Pioneer input, and analog L/R to the Cubilux stereo line input via RCA to 3.5 mm. Plug the adapter into the Pi. Leave the ButtKicker connected to the AVR. Start with Bitstream, ARC off and Fire TV Dolby Digital 5.1 if offered. Confirm surround at the AVR and sound on both capture channels for each streaming app. If silent, try PCM temporarily to isolate a codec issue. Check picture and HDR on the actual chain.

```
arecord -l
alsamixer
/opt/theater-4dx/.venv/bin/python /opt/theater-4dx/main.py --inputs
arecord -D plughw:CARD=USB,DEV=0 -f S16_LE -r 16000 -c 2 -d 20 -V stereo /dev/null
```

Replace USB with the card ID from arecord. In alsamixer select the adapter with F6 and capture with F4. During loud scenes keep peaks below full scale. If the adapter has no gain control and clips, attenuate the analog input. Set input in /etc/theater/config.yaml to a unique PortAudio device name fragment. If mono fails, set channels to 2 to downmix in software. For a 48 kHz only adapter expose an ALSA plug device in /etc/asound.conf and select its listed name.

## Room control

1. Set harmony to the Hub IP and activity to the exact existing activity name using `sudoedit /etc/theater/config.yaml`. The [local Harmony client](https://pypi.org/project/aioharmony/) uses WebSockets. No activity edits are required.
2. Pair RM4 Pro in BroadLink on 2.4 GHz Wi-Fi. Add remote, choose Lamp if offered, learn the AMKI RF buttons by holding for frequency detection then pressing briefly for learning. Aim the LED remote at the RM4 for IR. Confirm separate ON and OFF commands by repeating each. Skip devices with only a toggle. Keep IR line of sight. If Harmony already switches the LED strip, let it remain the sole controller.
3. Set broadlink to its IP. Enable local access in the app if locked. The Pi needs its own [learned packets](https://github.com/mjg59/python-broadlink). Run the command below for stars_on and stars_off, optionally stars_meteor (only if repeatable) and strip_on and strip_off. Set lighting to true only after learning both directions. The lighting setting applies in live mode.
4. For optional voice access create Star Ceiling On and Off scenes in BroadLink. In Google Home choose Add, Works with Google Home and link BroadLink Smart Home and optionally TP-Link Kasa. Check which scenes appear. Keep effects outlets out of voice routines. Account linking is optional and cloud dependent. No Google or IFTTT starter is required.

```
sudo /opt/theater-4dx/.venv/bin/python /opt/theater-4dx/main.py --learn stars_on
```

## Commission and start

Enter the three reserved Kasa addresses under `ips` in `/etc/theater/config.yaml`. Name the dedicated HS300 Theater Scents with sockets Coffee, Alcohol, Gunfire, Bombs, Rain and Forest in order. Name the two dedicated plugs Theater Wind and Theater Fog. Use unique aliases. If required, put KASA_USERNAME and KASA_PASSWORD on separate KEY=value lines in /etc/theater/credentials owned by root with mode 600. Local discovery pins host and MAC in /var/lib/theater/pins.json on first live startup. If replacing a device, stop the service and move that file aside before rediscovery.

```
sudo systemctl start theater-4dx
journalctl -u theater-4dx -f
```

With live false, start Watch Movie and check the logs for events, then press Off. Preview skips Kasa and lighting. If the Pi falls behind, capture gaps reset the vote history. Confirm sustained operation on the actual Pi before enabling outputs.

With appliances disconnected, set live true and restart using `sudo systemctl restart theater-4dx`. Startup sends OFF to all eight dedicated outlets. Verify aliases, timing and shutdown using indicators or lamps. Check lighting, switch activities, and repeat with WAN disconnected while keeping the LAN available and using playable audio. Then enable boot startup with `sudo systemctl enable theater-4dx`. Stop with `sudo systemctl stop theater-4dx`.

Use only loads rated for the switches, including motor startup current. Verify each appliance resumes safely on power restoration. Use fragrance only in devices approved for it. Keep mist away from electronics and walkways. Water mist can affect detectors. Keep alarms operational. A lost network or Pi power failure can leave outlets on despite software timers. Use an independent local cutoff where needed and leave fog and fragrance disconnected until shutoff is reliable. If the service loses a plug, check physical power immediately.
