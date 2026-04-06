# 🎯 AudioBlast
### A Fully Accessible Online Audio Shooting Game

**Platforms:** Windows · macOS · Linux · Android  
**Accessibility:** Full TTS, stereo directional audio, screen-reader compatible, mono mode  
**Multiplayer:** Built-in embedded server + standalone dedicated server  
**No external assets required** — all sounds are procedurally generated

---

## How to Get the Android APK (From Your Phone, No PC Needed)

### Step 1 — Fork or Upload This Repo to GitHub
1. Go to **github.com** on your phone
2. Create a free account if you don't have one
3. Tap the **+** button → **New repository**
4. Name it `audioblast`
5. Make it **Public**
6. Tap **Create repository**
7. Upload all files from this folder into the repo

### Step 2 — Trigger the Build
1. In your repo, tap **Actions** at the top
2. Tap **Build AudioBlast APK** in the left sidebar
3. Tap **Run workflow** → **Run workflow**
4. Wait **15–30 minutes** — GitHub's free Linux servers build it for you

### Step 3 — Download Your APK
1. When the workflow shows a green checkmark ✅, tap on it
2. Scroll down to **Artifacts**
3. Tap **AudioBlast-APK** to download the zip
4. Unzip it — inside is `AudioBlast-1.0-arm64-v8a-debug.apk`
5. Tap the APK to install it on your Android phone
6. If prompted, enable **Install from unknown sources** in your Android settings

### That's it! No Termux, no Linux, no PC required.

---

## How to Play

### The World
AudioBlast takes place on a **100-unit straight line**. You and all other players exist as positions on this line (0 = far left, 100 = far right). You start at position 50 (center). Everything in the game is communicated through **sound and speech**.

### The Goal
Eliminate other players by shooting them. Stay alive. Rack up kills.

### Combat Rules
- You can **hit enemies within 15 units** of your position
- **Damage scales with proximity**: point-blank (0 units) = 30 damage, max range (15 units) = 5 damage
- Each player has **100 health points**
- You carry **30 rounds** before you must reload
- After being eliminated, you **respawn in 5 seconds** at a random position

---

## Controls

### In Menus

| Key | Action |
|-----|--------|
| ↑ / W | Move up through menu items |
| ↓ / S | Move down through menu items |
| Enter or Space | Select the highlighted item |
| ← (Left arrow) | Decrease a slider value (volume settings) |
| → (Right arrow) | Increase a slider value (volume settings) |
| Escape | Go back / Cancel |

### In Game

| Key | Action |
|-----|--------|
| ← / A | Move left along the line |
| → / D | Move right along the line |
| Space | **Shoot** — fires at any enemy within 15 units |
| R | **Reload** — takes 2 seconds, restores 30 rounds |
| Q | **Radar ping** — announces all nearby enemies with direction and distance |
| H | **Health check** — speaks your current health, ammo, and position |
| Tab | **Statistics** — full stats including kills, deaths, ping (online) |
| Escape | **Pause** the game |
| M | *(while paused)* Return to Main Menu |

---

## Audio Cues Guide

AudioBlast is designed to be played **entirely by ear**. Here is what every sound means:

| Sound | What it Means |
|-------|--------------|
| Sharp noise burst (center) | You fired your weapon |
| Sharp noise burst (left/right) | An enemy fired — direction indicates their position |
| High-pitched square wave | You hit an enemy |
| Low sawtooth wave | You were hit by an enemy |
| Rising sine tone | You eliminated an enemy |
| Deep descending tone | You were eliminated |
| Short click | Your gun is empty — reload! |
| High ping tone (directional) | Radar — indicates enemy position |
| Footstep sounds | You are moving |
| Sawtooth sweep | Reloading in progress |

### Stereo Directional Audio
The most important accessibility feature: **all sounds from enemies are panned left or right** based on where they are relative to you.

- Enemy **to your left** → sound comes from **left ear**
- Enemy **to your right** → sound comes from **right ear**
- Enemy **very close** → sound is loud and centered
- Enemy **far away** → sound is quieter

This means you can locate enemies **purely by listening** without any visual information.

---

## Main Menu Items

### 1. Practice Solo versus Bots
Starts an offline single-player game against **3 AI bots**. Perfect for:
- Learning the controls
- Getting used to the audio cues
- Practicing before going online

The bots move around the line automatically and will shoot at you when you get within range.

### 2. Host Online Game
Starts the **embedded server** on your device and immediately connects you as the first player. Other players can join by:
1. Opening Settings
2. Setting the Server Address to your IP address
3. Selecting Join Online Game

Share your local network IP (e.g. 192.168.1.x) with friends on the same WiFi, or your public IP for internet play (requires port forwarding on port 9876).

### 3. Join Online Game
Connect to an existing game server. Before selecting this:
1. Go to **Settings**
2. Set **Server Address** to the host's IP
3. Come back and select Join Online Game
4. Press Enter to connect

### 4. Settings
Opens the Settings menu. See Settings section below.

### 5. How to Play
Speaks the full game instructions aloud via text-to-speech. Press Escape when done listening to return to the main menu.

### 6. Quit
Exits the game cleanly, shutting down the embedded server.

---

## Settings Menu

### Sound Effects Volume
Controls the volume of all in-game sounds: gunshots, hits, footsteps, radar pings, etc.
- **Use Left/Right arrow keys** to adjust from 0% to 100%
- Default: 80%

### Music Volume
Controls the volume of background music (if you have selected music files).
- **Use Left/Right arrow keys** to adjust from 0% to 100%
- Default: 50%

### Choose Menu Music
Opens a **file browser** so you can select any audio file from your device to play as background music in the main menu and other menus.

Supported formats: **MP3, OGG, WAV, FLAC, M4A, AAC**

Navigate the file browser with Up/Down arrows, Enter to open folders or select files, Escape to cancel.

### Clear Menu Music
Removes the selected menu music. The menus will play in silence.

### Choose In-Game Music
Same as Choose Menu Music, but for **during gameplay**. This music plays while you are in a match.

### Clear In-Game Music
Removes the selected in-game music.

### Toggle Stereo Panning
Turns the directional stereo audio **on or off**.
- **On** (default): Enemy sounds pan left/right based on their position relative to you
- **Off**: All sounds play in the center

Most players should leave this ON as it is the primary way to locate enemies.

### Toggle Mono Mode
For players who use only **one ear** or one headphone:
- **On**: Collapses all stereo audio to mono (both ears hear the same thing)
- **Off** (default): Normal stereo audio

When Mono Mode is on, use the **radar (Q key)** and **TTS announcements** to determine enemy directions, since stereo cues won't work.

### Back
Returns to the Main Menu.

---

## Accessibility Features

### Text-to-Speech (TTS)
Every single piece of game information is spoken aloud:
- All menu items and their current values
- Navigation position ("3 of 6")
- Every game event (hits, kills, deaths, respawns)
- Health and ammo status
- Enemy positions via radar
- Connection status
- Settings changes

**On Android**: Uses Android's native Text-to-Speech engine. Make sure a TTS voice is installed in your Android Settings → Accessibility → Text-to-Speech.

**On Desktop**: Uses the pyttsx3 library with your system's TTS engine.

### Continuous Health Feedback
Your current health is spoken every time you take damage so you always know your status without having to ask.

### Auto-Radar
Every **3 seconds**, if an enemy is within 30 units of you, you automatically hear a directional radar ping from their direction — even without pressing Q.

### Manual Radar (Q)
Press Q at any time for a full spoken report of all enemies: their names, distances, and directions, plus individual stereo audio pings.

### Ammo Warnings
When you run out of ammo, the game plays an empty-gun click sound and tells you to reload. The reload progress is also announced.

---

## Multiplayer Details

### Server Capacity
The embedded server supports up to **8 players** simultaneously.

### Hit Detection
Hit detection happens on the **server** — the server determines whether your shot connects based on positions at the time of shooting. This prevents cheating.

### Respawn System
After elimination, you respawn at a **random position** (between 10 and 90 on the line) after 5 seconds. Your health is restored to 100 and ammo to 30.

### Ping Display
Press Tab during online play to hear your current **ping in milliseconds**. Under 100ms is excellent. Under 200ms is playable.

### Chat
In online play, chat messages from other players are spoken aloud via TTS as they arrive.

---

## Running a Dedicated Server

To host a permanent server that others can always join (on a Raspberry Pi, VPS, etc.):

```bash
python server.py --host 0.0.0.0 --port 9876
```

No display or sound card needed. The server runs headlessly.

---

## Building From Source

### Desktop (Windows / macOS / Linux)
```bash
pip install pygame pyttsx3
python main.py
```

### Build an Executable
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name AudioBlast main.py
```

### Android APK (via GitHub Actions — recommended)
See the "How to Get the Android APK" section at the top of this document.

### Android APK (via local Linux machine)
```bash
pip install buildozer cython==0.29.36
buildozer android debug
```

---

## File Structure

```
audioblast/
├── main.py                          # Main game — run this to play
├── buildozer.spec                   # Android build configuration
├── .github/
│   └── workflows/
│       └── build.yml                # GitHub Actions APK builder
└── README.md                        # This documentation
```

---

## Troubleshooting

### TTS is not speaking
- **Android**: Go to Settings → Accessibility → Text-to-Speech and make sure a voice engine is installed and a language pack is downloaded
- **Desktop**: Install pyttsx3: `pip install pyttsx3`
- **Desktop Linux**: You may also need: `sudo apt install espeak`

### No sound at all
- Make sure your phone or computer is not on silent/mute
- Check that SFX Volume in Settings is above 0%
- On Android, make sure the media volume (not ringer volume) is turned up

### Cannot connect to online game
- Make sure the host has selected **Host Online Game** first
- Check that the Server Address in Settings matches the host's IP
- The default port is 9876 — make sure it is not blocked by a firewall
- On the same WiFi: use the host's local IP (e.g. 192.168.1.x)
- Over the internet: use the host's public IP and make sure they have forwarded port 9876

### APK won't install
- Enable **Install from unknown sources** in Android Settings → Security
- The APK built by GitHub Actions is a **debug APK** — this is normal and safe for personal use

---

## Quick Controls Card

```
════════════════════════════════
         AUDIOBLAST
      Quick Controls Card
════════════════════════════════

MENUS:
  ↑ / ↓      Navigate items
  Enter       Select
  ← / →       Adjust volume
  Escape      Back

IN GAME:
  ← / A       Move left
  → / D       Move right
  SPACE       SHOOT
  R           Reload
  Q           Radar ping
  H           Health + ammo
  TAB         Full stats
  ESC         Pause
  M           Main menu (paused)

AUDIO GUIDE:
  Left ear = enemy to your left
  Right ear = enemy to your right
  Loud = close   Soft = far away

════════════════════════════════
```

---

*AudioBlast — Play without sight. Win by sound.*
