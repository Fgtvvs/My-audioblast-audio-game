"""
AudioBlast - A Fully Accessible Audio Shooting Game
Cross-platform: Windows, macOS, Linux, Android
Online multiplayer with embedded server
Full TTS accessibility - uses Android native TTS on Android,
pyttsx3 on desktop.
"""

import pygame
import sys
import os
import json
import math
import time
import random
import socket
import threading
import queue
import struct
import platform
from datetime import datetime

# ─────────────────────────────────────────────────────────────
#  PLATFORM DETECTION
# ─────────────────────────────────────────────────────────────
IS_ANDROID = 'ANDROID_ARGUMENT' in os.environ or platform.system() == 'Linux' and 'ANDROID_ROOT' in os.environ

# ─────────────────────────────────────────────────────────────
#  TTS ENGINE
#  Android: uses pyjnius to call Android's TextToSpeech API
#  Desktop: uses pyttsx3
# ─────────────────────────────────────────────────────────────
_tts_queue: queue.Queue = queue.Queue()
_android_tts = None

def _init_android_tts():
    global _android_tts
    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
        Locale = autoclass('java.util.Locale')
        context = PythonActivity.mActivity

        class TTSListener:
            def onInit(self, status):
                if status == TextToSpeech.SUCCESS:
                    _android_tts.setLanguage(Locale.US)

        _android_tts = TextToSpeech(context, TTSListener())
        return True
    except Exception as e:
        print(f"[TTS] Android TTS init failed: {e}")
        return False

def _init_desktop_tts():
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 175)
        engine.setProperty('volume', 1.0)
        return engine
    except Exception:
        return None

_desktop_tts = None
_tts_ready = False

def _tts_worker():
    global _desktop_tts, _tts_ready
    if IS_ANDROID:
        _tts_ready = _init_android_tts()
    else:
        _desktop_tts = _init_desktop_tts()
        _tts_ready = _desktop_tts is not None

    while True:
        text = _tts_queue.get()
        if text is None:
            break
        try:
            if IS_ANDROID and _android_tts:
                from jnius import autoclass
                TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
                _android_tts.speak(text, TextToSpeech.QUEUE_FLUSH, None)
            elif _desktop_tts:
                _desktop_tts.say(text)
                _desktop_tts.runAndWait()
        except Exception as e:
            print(f"[TTS] Speak error: {e}")
        _tts_queue.task_done()

_tts_thread = threading.Thread(target=_tts_worker, daemon=True)
_tts_thread.start()

def speak(text: str, interrupt: bool = True):
    if interrupt:
        try:
            while True:
                _tts_queue.get_nowait()
                _tts_queue.task_done()
        except queue.Empty:
            pass
    _tts_queue.put(text)
    print(f"[SPEAK] {text}")

# ─────────────────────────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 800, 200
FPS = 60
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".audioblast_settings.json")

DEFAULT_SETTINGS = {
    "sfx_volume": 0.8,
    "music_volume": 0.5,
    "tts_rate": 175,
    "tts_volume": 1.0,
    "menu_music": "",
    "game_music": "",
    "player_name": "Player",
    "server_host": "127.0.0.1",
    "server_port": 9876,
    "sfx_stereo_pan": True,
    "mono_mode": False,
}

BLACK  = (0,   0,   0)
WHITE  = (255, 255, 255)
GREEN  = (0,   200, 100)
RED    = (200, 50,  50)
BLUE   = (50,  100, 200)
YELLOW = (230, 200, 0)

MSG_JOIN  = 0x01
MSG_LEAVE = 0x02
MSG_SHOOT = 0x03
MSG_HIT   = 0x04
MSG_STATE = 0x05
MSG_CHAT  = 0x06
MSG_PING  = 0x07
MSG_PONG  = 0x08
MSG_KILL  = 0x09

# ─────────────────────────────────────────────────────────────
#  SETTINGS
# ─────────────────────────────────────────────────────────────
class Settings:
    def __init__(self):
        self.data = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self):
        try:
            if os.path.exists(SETTINGS_FILE):
                with open(SETTINGS_FILE) as f:
                    self.data.update(json.load(f))
        except Exception:
            pass

    def save(self):
        try:
            with open(SETTINGS_FILE, "w") as f:
                json.dump(self.data, f, indent=2)
        except Exception:
            pass

    def __getitem__(self, k):       return self.data[k]
    def __setitem__(self, k, v):    self.data[k] = v; self.save()
    def get(self, k, d=None):       return self.data.get(k, d)
    def pop(self, k, d=None):       return self.data.pop(k, d)

# ─────────────────────────────────────────────────────────────
#  SOUND GENERATOR
# ─────────────────────────────────────────────────────────────
import array as arr

def _gen_tone(freq, duration, volume=0.5, wave="sine", sample_rate=44100):
    n = int(sample_rate * duration)
    buf = arr.array('h')
    for i in range(n):
        t = i / sample_rate
        if wave == "sine":
            v = math.sin(2 * math.pi * freq * t)
        elif wave == "square":
            v = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        elif wave == "sawtooth":
            v = 2 * ((freq * t) % 1.0) - 1.0
        elif wave == "noise":
            v = random.uniform(-1.0, 1.0)
        else:
            v = math.sin(2 * math.pi * freq * t)
        env = max(0.0, 1.0 - i / n)
        val = max(-32768, min(32767, int(v * env * volume * 32767)))
        buf.append(val); buf.append(val)  # stereo
    return pygame.mixer.Sound(buffer=bytes(buf))

def _gen_noise(duration, volume=0.5, sample_rate=44100):
    n = int(sample_rate * duration)
    buf = arr.array('h')
    for i in range(n):
        env = max(0.0, 1.0 - i / n)
        val = max(-32768, min(32767, int(random.uniform(-1,1) * env * volume * 32767)))
        buf.append(val); buf.append(val)
    return pygame.mixer.Sound(buffer=bytes(buf))

class SoundBank:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.sounds = {}
        self._build()

    def _build(self):
        v = self.settings["sfx_volume"]
        self.sounds = {
            "shoot":        _gen_noise(0.12, v),
            "enemy_shoot":  _gen_noise(0.10, v * 0.8),
            "hit":          _gen_tone(880,  0.15, v, "square"),
            "player_hit":   _gen_tone(200,  0.25, v, "sawtooth"),
            "kill":         _gen_tone(440,  0.40, v, "sine"),
            "death":        _gen_tone(100,  0.60, v, "sawtooth"),
            "step_left":    _gen_noise(0.08, v * 0.5),
            "step_right":   _gen_noise(0.08, v * 0.5),
            "menu_sel":     _gen_tone(660,  0.08, v, "sine"),
            "menu_move":    _gen_tone(440,  0.05, v * 0.6, "sine"),
            "reload":       _gen_tone(300,  0.30, v * 0.7, "sawtooth"),
            "ammo_pickup":  _gen_tone(1000, 0.20, v, "sine"),
            "health_pickup":_gen_tone(600,  0.30, v, "sine"),
            "beep_high":    _gen_tone(880,  0.15, v, "sine"),
            "beep_low":     _gen_tone(440,  0.15, v, "sine"),
            "empty":        _gen_tone(200,  0.05, v, "square"),
            "radar":        _gen_tone(1200, 0.10, v * 0.7, "sine"),
            "win":          _gen_tone(523,  0.80, v, "sine"),
            "lose":         _gen_tone(196,  0.80, v, "sawtooth"),
        }

    def play(self, name: str, pan: float = 0.0):
        snd = self.sounds.get(name)
        if not snd:
            return
        vol = self.settings["sfx_volume"]
        if self.settings["sfx_stereo_pan"] and not self.settings["mono_mode"] and pan != 0.0:
            l = max(0.0, 1.0 - max(0.0,  pan)) * vol
            r = max(0.0, 1.0 - max(0.0, -pan)) * vol
            ch = snd.play()
            if ch:
                ch.set_volume(l, r)
        else:
            snd.set_volume(vol)
            snd.play()

# ─────────────────────────────────────────────────────────────
#  MUSIC PLAYER
# ─────────────────────────────────────────────────────────────
class MusicPlayer:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._current = ""

    def play(self, key: str):
        path = self.settings[key]
        if path and os.path.isfile(path):
            if self._current != path:
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(self.settings["music_volume"])
                    pygame.mixer.music.play(-1)
                    self._current = path
                except Exception as e:
                    print(f"[Music] Error: {e}")
        else:
            pygame.mixer.music.stop()
            self._current = ""

    def stop(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self._current = ""

    def set_volume(self, v: float):
        try:
            pygame.mixer.music.set_volume(v)
        except Exception:
            pass

# ─────────────────────────────────────────────────────────────
#  NETWORK – SERVER
# ─────────────────────────────────────────────────────────────
class GameServer:
    MAX_PLAYERS = 8

    def __init__(self, host="0.0.0.0", port=9876):
        self.host = host
        self.port = port
        self._running = False
        self._clients = {}
        self._lock = threading.Lock()
        self._next_id = 1
        self._sock = None

    def start(self):
        self._running = True
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self._running = False
        try:
            if self._sock: self._sock.close()
        except Exception:
            pass

    def _run(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._sock.bind((self.host, self.port))
            self._sock.listen(self.MAX_PLAYERS)
            print(f"[Server] Listening on {self.host}:{self.port}")
        except OSError as e:
            print(f"[Server] Bind error: {e}")
            return
        while self._running:
            try:
                self._sock.settimeout(1.0)
                conn, addr = self._sock.accept()
                threading.Thread(target=self._handle, args=(conn, addr), daemon=True).start()
            except socket.timeout:
                continue
            except Exception:
                break

    def _send(self, sock, msg_type, payload=b""):
        try:
            sock.sendall(struct.pack("!BH", msg_type, len(payload)) + payload)
        except Exception:
            pass

    def _recv(self, sock):
        def exact(n):
            d = b""
            while len(d) < n:
                c = sock.recv(n - len(d))
                if not c: raise ConnectionError()
                d += c
            return d
        h = exact(3)
        mt, ln = struct.unpack("!BH", h)
        return mt, exact(ln) if ln else b""

    def _broadcast(self, mt, payload, exclude=-1):
        with self._lock:
            clients = dict(self._clients)
        for cid, info in clients.items():
            if cid != exclude:
                self._send(info["sock"], mt, payload)

    def _handle(self, conn, addr):
        cid = -1
        try:
            conn.settimeout(30.0)
            mt, payload = self._recv(conn)
            if mt != MSG_JOIN:
                conn.close(); return
            name = payload.decode("utf-8", errors="replace")[:32]
            with self._lock:
                if len(self._clients) >= self.MAX_PLAYERS:
                    self._send(conn, MSG_LEAVE, b"full"); conn.close(); return
                cid = self._next_id; self._next_id += 1
                pos = random.randint(10, 90)
                self._clients[cid] = {"sock": conn, "name": name, "pos": pos,
                                       "health": 100, "ammo": 30, "kills": 0,
                                       "deaths": 0, "alive": True}
            join_data = struct.pack("!I", cid) + json.dumps({
                "id": cid, "name": name, "pos": pos,
                "players": {k: {"name": v["name"], "pos": v["pos"],
                                "health": v["health"], "alive": v["alive"]}
                            for k, v in self._clients.items()}
            }).encode()
            self._send(conn, MSG_JOIN, join_data)
            self._broadcast(MSG_STATE, json.dumps({"event": "join", "id": cid, "name": name, "pos": pos}).encode(), exclude=cid)
            print(f"[Server] {name} (id={cid}) joined")
            conn.settimeout(60.0)
            while self._running:
                mt, payload = self._recv(conn)
                self._process(cid, mt, payload)
        except Exception as e:
            print(f"[Server] Client {cid} error: {e}")
        finally:
            if cid >= 0:
                with self._lock: self._clients.pop(cid, None)
                self._broadcast(MSG_LEAVE, struct.pack("!I", cid))
            try: conn.close()
            except Exception: pass

    def _process(self, cid, mt, payload):
        with self._lock:
            shooter = self._clients.get(cid)
            if not shooter: return

        if mt == MSG_SHOOT:
            if not shooter["alive"] or shooter["ammo"] <= 0:
                self._send(shooter["sock"], MSG_STATE, json.dumps({"event": "empty"}).encode())
                return
            shooter["ammo"] -= 1
            pos = shooter["pos"]
            hits = []
            with self._lock:
                for tid, t in self._clients.items():
                    if tid != cid and t["alive"]:
                        d = abs(t["pos"] - pos)
                        if d <= 15: hits.append((tid, t, d))
            if hits:
                hits.sort(key=lambda x: x[2])
                tid, target, dist = hits[0]
                dmg = max(5, 30 - int(dist))
                target["health"] -= dmg
                self._broadcast(MSG_HIT, json.dumps({
                    "event": "hit", "shooter_id": cid, "target_id": tid,
                    "damage": dmg, "target_health": max(0, target["health"]),
                    "shooter_pos": shooter["pos"], "target_pos": target["pos"],
                }).encode())
                if target["health"] <= 0:
                    target["alive"] = False
                    shooter["kills"] += 1
                    target["deaths"] += 1
                    self._broadcast(MSG_KILL, json.dumps({
                        "event": "kill", "killer_id": cid, "victim_id": tid,
                        "killer_name": shooter["name"], "victim_name": target["name"],
                    }).encode())
                    def respawn(t_id=tid):
                        time.sleep(5)
                        with self._lock:
                            t = self._clients.get(t_id)
                            if t:
                                t["alive"] = True; t["health"] = 100
                                t["pos"] = random.randint(10, 90)
                        self._broadcast(MSG_STATE, json.dumps({"event": "respawn", "id": t_id,
                            "pos": self._clients.get(t_id, {}).get("pos", 50)}).encode())
                    threading.Thread(target=respawn, daemon=True).start()
            else:
                self._broadcast(MSG_STATE, json.dumps({
                    "event": "miss", "shooter_id": cid, "shooter_pos": shooter["pos"]
                }).encode())

        elif mt == MSG_STATE:
            try:
                d = json.loads(payload)
                with self._lock:
                    if cid in self._clients:
                        self._clients[cid]["pos"] = max(0, min(100, d.get("pos", 50)))
                self._broadcast(MSG_STATE, json.dumps({
                    "event": "move", "id": cid, "pos": self._clients[cid]["pos"]
                }).encode(), exclude=cid)
            except Exception: pass

        elif mt == MSG_PING:
            self._send(shooter["sock"], MSG_PONG, payload)

        elif mt == MSG_CHAT:
            text = payload.decode("utf-8", errors="replace")[:256]
            self._broadcast(MSG_CHAT, json.dumps({
                "event": "chat", "from_id": cid,
                "from_name": shooter["name"], "text": text
            }).encode())

# ─────────────────────────────────────────────────────────────
#  NETWORK – CLIENT
# ─────────────────────────────────────────────────────────────
class GameClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._sock = None
        self._connected = False
        self.my_id = -1
        self.my_pos = 50.0
        self.my_health = 100
        self.my_ammo = 30
        self.my_alive = True
        self.my_kills = 0
        self.players = {}
        self.events = queue.Queue()
        self.ping_ms = 0.0
        self._ping_sent = 0.0

    def connect(self, host, port, name) -> bool:
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.settimeout(5.0)
            self._sock.connect((host, port))
            self._sock.settimeout(None)
            self._send(MSG_JOIN, name.encode())
            mt, payload = self._recv()
            if mt != MSG_JOIN or len(payload) < 4: return False
            self.my_id = struct.unpack("!I", payload[:4])[0]
            data = json.loads(payload[4:])
            self.my_pos = data.get("pos", 50)
            for pid, pd in data.get("players", {}).items():
                self.players[int(pid)] = pd
            self._connected = True
            threading.Thread(target=self._recv_loop, daemon=True).start()
            threading.Thread(target=self._ping_loop, daemon=True).start()
            return True
        except Exception as e:
            print(f"[Client] Connect error: {e}")
            return False

    def disconnect(self):
        self._connected = False
        try:
            if self._sock: self._sock.close()
        except Exception: pass

    def _send(self, mt, payload=b""):
        try:
            self._sock.sendall(struct.pack("!BH", mt, len(payload)) + payload)
        except Exception:
            self._connected = False

    def _recv(self):
        def exact(n):
            d = b""
            while len(d) < n:
                c = self._sock.recv(n - len(d))
                if not c: raise ConnectionError()
                d += c
            return d
        h = exact(3)
        mt, ln = struct.unpack("!BH", h)
        return mt, exact(ln) if ln else b""

    def _recv_loop(self):
        while self._connected:
            try:
                mt, payload = self._recv()
                self._handle(mt, payload)
            except Exception:
                self._connected = False
                self.events.put({"event": "disconnected"})
                break

    def _handle(self, mt, payload):
        try:
            if mt == MSG_HIT:
                d = json.loads(payload)
                self.events.put(d)
                if d.get("target_id") == self.my_id:
                    self.my_health = max(0, d.get("target_health", self.my_health))
            elif mt == MSG_KILL:
                d = json.loads(payload)
                self.events.put(d)
                if d.get("victim_id") == self.my_id:
                    self.my_alive = False
                elif d.get("killer_id") == self.my_id:
                    self.my_kills += 1
            elif mt == MSG_STATE:
                d = json.loads(payload)
                ev = d.get("event")
                if ev == "move":
                    pid = d.get("id")
                    if pid and pid != self.my_id:
                        if pid not in self.players: self.players[pid] = {}
                        self.players[pid]["pos"] = d.get("pos", 50)
                elif ev == "respawn":
                    pid = d.get("id")
                    if pid == self.my_id:
                        self.my_alive = True; self.my_health = 100
                        self.my_pos = d.get("pos", 50)
                    elif pid in self.players:
                        self.players[pid]["alive"] = True
                elif ev == "join":
                    pid = d.get("id")
                    if pid and pid != self.my_id:
                        self.players[pid] = {"name": d.get("name"), "pos": d.get("pos", 50), "alive": True}
                self.events.put(d)
            elif mt == MSG_CHAT:
                self.events.put(json.loads(payload))
            elif mt == MSG_LEAVE:
                if len(payload) >= 4:
                    pid = struct.unpack("!I", payload[:4])[0]
                    self.players.pop(pid, None)
                    self.events.put({"event": "leave", "id": pid})
            elif mt == MSG_PONG:
                self.ping_ms = (time.time() - self._ping_sent) * 1000
        except Exception: pass

    def shoot(self):
        self._send(MSG_SHOOT)
        if self.my_ammo > 0: self.my_ammo -= 1

    def move(self, pos: float):
        self.my_pos = max(0.0, min(100.0, pos))
        self._send(MSG_STATE, json.dumps({"pos": self.my_pos}).encode())

    def chat(self, text: str):
        self._send(MSG_CHAT, text.encode())

    def _ping_loop(self):
        while self._connected:
            self._ping_sent = time.time()
            self._send(MSG_PING, struct.pack("!d", self._ping_sent))
            time.sleep(2.0)

# ─────────────────────────────────────────────────────────────
#  UI HELPERS
# ─────────────────────────────────────────────────────────────
_font_cache = {}

def get_font(size):
    if size not in _font_cache:
        _font_cache[size] = pygame.font.SysFont("Arial", size)
    return _font_cache[size]

def draw_text(surface, text, x, y, size=20, color=WHITE, center=False):
    f = get_font(size)
    s = f.render(text, True, color)
    r = s.get_rect()
    if center: r.centerx = x; r.y = y
    else: r.x = x; r.y = y
    surface.blit(s, r)

def draw_bar(surface, x, y, w, h, val, maxv, color=GREEN):
    pygame.draw.rect(surface, (50,50,50), (x,y,w,h))
    fill = int(w * (val/maxv)) if maxv > 0 else 0
    pygame.draw.rect(surface, color, (x,y,fill,h))
    pygame.draw.rect(surface, WHITE, (x,y,w,h), 1)

# ─────────────────────────────────────────────────────────────
#  MENU SYSTEM
# ─────────────────────────────────────────────────────────────
class MenuItem:
    def __init__(self, label, action=None, value_key=""):
        self.label = label
        self.action = action
        self.value_key = value_key

class Menu:
    def __init__(self, title, items, sounds, settings, back_action=None):
        self.title = title
        self.items = items
        self.sounds = sounds
        self.settings = settings
        self.back_action = back_action
        self.index = 0
        self._spoken = False

    def enter(self):
        if not self._spoken:
            speak(f"Menu: {self.title}. Up and down arrows to navigate. Enter or Space to select. Escape to go back.")
            self._spoken = True
        else:
            speak(f"{self.title} menu.")
        self._speak_item()

    def _speak_item(self):
        item = self.items[self.index]
        label = item.label
        if item.value_key:
            val = self.settings[item.value_key]
            label += f", {int(val*100) if isinstance(val,float) else val}"
        speak(f"{self.index+1} of {len(self.items)}: {label}")

    def handle_key(self, key):
        if key in (pygame.K_UP, pygame.K_w):
            self.sounds.play("menu_move")
            self.index = (self.index - 1) % len(self.items)
            self._speak_item(); return "stay"
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sounds.play("menu_move")
            self.index = (self.index + 1) % len(self.items)
            self._speak_item(); return "stay"
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.sounds.play("menu_sel")
            item = self.items[self.index]
            if item.action: item.action()
            return "select"
        elif key == pygame.K_ESCAPE:
            if self.back_action: self.back_action()
            return "back"
        elif key == pygame.K_LEFT and self.items[self.index].value_key:
            vk = self.items[self.index].value_key
            val = self.settings[vk]
            if isinstance(val, float):
                self.settings[vk] = max(0.0, round(val - 0.1, 1))
                self._speak_item()
        elif key == pygame.K_RIGHT and self.items[self.index].value_key:
            vk = self.items[self.index].value_key
            val = self.settings[vk]
            if isinstance(val, float):
                self.settings[vk] = min(1.0, round(val + 0.1, 1))
                self._speak_item()
        return "stay"

    def draw(self, surface):
        surface.fill(BLACK)
        draw_text(surface, self.title, SCREEN_W//2, 10, 26, YELLOW, center=True)
        y = 55
        for i, item in enumerate(self.items):
            color = GREEN if i == self.index else WHITE
            label = item.label
            if item.value_key:
                val = self.settings[item.value_key]
                label += f"  [{int(val*100) if isinstance(val,float) else val}%]"
            draw_text(surface, ("► " if i == self.index else "  ") + label, 20, y, 17, color)
            y += 25
            if y > SCREEN_H - 15: break

# ─────────────────────────────────────────────────────────────
#  FILE PICKER
# ─────────────────────────────────────────────────────────────
class FilePicker:
    AUDIO_EXTS = {".mp3", ".ogg", ".wav", ".flac", ".m4a", ".aac"}

    def __init__(self, sounds, settings, key):
        self.sounds = sounds
        self.settings = settings
        self.key = key
        self.path = os.path.expanduser("~")
        self.entries = []
        self.index = 0
        self._refresh()

    def _refresh(self):
        self.entries = []
        parent = os.path.dirname(self.path)
        if parent != self.path:
            self.entries.append(("..", parent, True))
        try:
            for e in sorted(os.scandir(self.path), key=lambda x: (not x.is_dir(), x.name.lower())):
                if e.is_dir():
                    self.entries.append((e.name + "/", e.path, True))
                elif os.path.splitext(e.name)[1].lower() in self.AUDIO_EXTS:
                    self.entries.append((e.name, e.path, False))
        except PermissionError:
            pass
        self.index = 0
        speak(f"File browser. {self.path}. {len(self.entries)} items. Up down to navigate, Enter to select, Escape to cancel.")

    def handle_key(self, key):
        if key == pygame.K_UP:
            self.sounds.play("menu_move")
            self.index = (self.index - 1) % max(1, len(self.entries))
            if self.entries:
                n, _, d = self.entries[self.index]
                speak(f"{'Folder' if d else 'File'}: {n}")
        elif key == pygame.K_DOWN:
            self.sounds.play("menu_move")
            self.index = (self.index + 1) % max(1, len(self.entries))
            if self.entries:
                n, _, d = self.entries[self.index]
                speak(f"{'Folder' if d else 'File'}: {n}")
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if not self.entries: return "stay"
            name, full, is_dir = self.entries[self.index]
            if is_dir:
                self.path = full; self._refresh()
            else:
                self.settings[self.key] = full
                self.sounds.play("menu_sel")
                speak(f"Selected: {name}")
                return "done"
        elif key == pygame.K_ESCAPE:
            return "cancel"
        return "stay"

    def draw(self, surface):
        surface.fill(BLACK)
        draw_text(surface, f"Select Music: {self.path[-50:]}", 10, 5, 14, YELLOW)
        y = 30
        for i, (name, _, is_dir) in enumerate(self.entries):
            if y > SCREEN_H - 10: break
            color = GREEN if i == self.index else (BLUE if is_dir else WHITE)
            draw_text(surface, ("► " if i == self.index else "  ") + name, 10, y, 15, color)
            y += 20

# ─────────────────────────────────────────────────────────────
#  GAME SESSION
# ─────────────────────────────────────────────────────────────
MOVE_SPEED = 0.5
RADAR_INTERVAL = 3.0

class GameSession:
    def __init__(self, sounds, music, settings, client=None, solo=False):
        self.sounds = sounds
        self.music = music
        self.settings = settings
        self.client = client
        self.solo = solo
        self.running = True
        self.paused = False

        self.pos = 50.0
        self.health = 100
        self.ammo = 30
        self.alive = True
        self.kills = 0
        self.deaths = 0

        self.bots = []
        if solo:
            for i in range(3):
                self.bots.append({
                    "id": -(i+1), "name": f"Bot {i+1}",
                    "pos": random.randint(10,90), "health": 100,
                    "alive": True, "ammo": 999,
                    "move_dir": random.choice([-1,1]),
                    "shoot_timer": random.uniform(1,3),
                })

        self._move_left = False
        self._move_right = False
        self._last_radar = 0.0
        self._shoot_cd = 0.0
        self._reload_timer = 0.0
        self._reloading = False

        speak("Game started! Left right arrows to move. Space to shoot. R to reload. Q for radar. H for health. Tab for stats. Escape to pause.")

    def _pos(self):    return self.client.my_pos    if self.client else self.pos
    def _hp(self):     return self.client.my_health if self.client else self.health
    def _ammo(self):   return self.client.my_ammo   if self.client else self.ammo
    def _alive(self):  return self.client.my_alive  if self.client else self.alive

    def handle_key(self, key, etype):
        if etype == pygame.KEYDOWN:
            if key == pygame.K_ESCAPE:
                self.paused = not self.paused
                speak("Paused. Escape to resume, M for main menu." if self.paused else "Resumed.")
                return
            if self.paused:
                if key == pygame.K_m: self.running = False
                return
            if key in (pygame.K_LEFT, pygame.K_a):   self._move_left = True
            elif key in (pygame.K_RIGHT, pygame.K_d): self._move_right = True
            elif key == pygame.K_SPACE: self._shoot()
            elif key == pygame.K_r:     self._reload()
            elif key == pygame.K_q:     self._radar()
            elif key == pygame.K_TAB:   self._stats()
            elif key == pygame.K_h:
                speak(f"Health: {self._hp()}. Ammo: {self._ammo()}. Position: {int(self._pos())}.")
        elif etype == pygame.KEYUP:
            if key in (pygame.K_LEFT, pygame.K_a):    self._move_left = False
            elif key in (pygame.K_RIGHT, pygame.K_d): self._move_right = False

    def _shoot(self):
        if not self._alive(): speak("You are dead. Respawning soon."); return
        if self._shoot_cd > 0: return
        if self._reloading: speak("Reloading, please wait."); return
        if self._ammo() <= 0:
            self.sounds.play("empty"); speak("Out of ammo! Press R to reload."); return
        self._shoot_cd = 0.5
        if self.client:
            self.client.shoot(); self.sounds.play("shoot")
        else:
            self.sounds.play("shoot")
            self.ammo -= 1
            my_pos = self.pos
            hit = False
            for bot in self.bots:
                if not bot["alive"]: continue
                dist = abs(bot["pos"] - my_pos)
                if dist <= 15:
                    dmg = max(5, 30 - int(dist))
                    bot["health"] -= dmg
                    pan = max(-1.0, min(1.0, (bot["pos"] - my_pos) / 50.0))
                    self.sounds.play("hit", pan=pan)
                    speak(f"Hit {bot['name']}! {max(0,bot['health'])} health remaining.")
                    if bot["health"] <= 0:
                        bot["alive"] = False; self.kills += 1
                        self.sounds.play("kill")
                        speak(f"You eliminated {bot['name']}! Kills: {self.kills}.")
                        def respawn(b=bot):
                            time.sleep(5)
                            b["alive"] = True; b["health"] = 100
                            b["pos"] = random.randint(10,90)
                            speak(f"{b['name']} has respawned.", interrupt=False)
                        threading.Thread(target=respawn, daemon=True).start()
                    hit = True; break
            if not hit: speak("Miss!")

    def _reload(self):
        if self._reloading: return
        if self._ammo() >= 30: speak("Ammo is already full."); return
        self._reloading = True; self._reload_timer = 2.0
        self.sounds.play("reload"); speak("Reloading...")

    def _radar(self):
        my_pos = self._pos()
        enemies = []
        if self.client:
            for pid, p in self.client.players.items():
                if pid != self.client.my_id and p.get("alive", True):
                    enemies.append((p.get("name","Enemy"), p.get("pos",50)))
        else:
            for bot in self.bots:
                if bot["alive"]: enemies.append((bot["name"], bot["pos"]))
        if not enemies: speak("No enemies detected."); return
        self.sounds.play("radar")
        parts = []
        for i, (name, epos) in enumerate(enemies):
            dist = abs(epos - my_pos)
            direction = "right" if epos > my_pos else "left"
            if dist < 5: direction = "very close"
            parts.append(f"{name}: {int(dist)} units to the {direction}")
            pan = max(-1.0, min(1.0, (epos - my_pos) / 50.0))
            threading.Timer(0.3 * (i+1), lambda p=pan: self.sounds.play("radar", pan=p)).start()
        speak(". ".join(parts))

    def _stats(self):
        if self.client:
            speak(f"Kills: {self.client.my_kills}. Health: {self.client.my_health}. "
                  f"Ammo: {self.client.my_ammo}. Position: {int(self.client.my_pos)}. "
                  f"Ping: {int(self.client.ping_ms)} milliseconds. "
                  f"Players online: {1 + len(self.client.players)}.")
        else:
            speak(f"Kills: {self.kills}. Deaths: {self.deaths}. "
                  f"Health: {self.health}. Ammo: {self.ammo}. Position: {int(self.pos)}.")

    def update(self, dt):
        if self.paused: return
        if self._move_left:
            if self.client: self.client.move(self.client.my_pos - MOVE_SPEED)
            else: self.pos = max(0.0, self.pos - MOVE_SPEED); self.sounds.play("step_left")
        if self._move_right:
            if self.client: self.client.move(self.client.my_pos + MOVE_SPEED)
            else: self.pos = min(100.0, self.pos + MOVE_SPEED); self.sounds.play("step_right")
        if self._shoot_cd > 0: self._shoot_cd -= dt
        if self._reloading:
            self._reload_timer -= dt
            if self._reload_timer <= 0:
                self._reloading = False
                if self.client: self.client.my_ammo = 30
                else: self.ammo = 30
                speak("Reload complete. 30 rounds ready.")
        if self.solo: self._update_bots(dt)
        if self.client: self._process_net()
        now = time.time()
        if now - self._last_radar >= RADAR_INTERVAL:
            self._last_radar = now
            my_pos = self._pos()
            nearest_dist, nearest_pos = 999, None
            src = list(self.client.players.values()) if self.client else self.bots
            for p in src:
                if p.get("alive", True):
                    d = abs(p.get("pos", 50) - my_pos)
                    if d < nearest_dist: nearest_dist = d; nearest_pos = p.get("pos",50)
            if nearest_pos and nearest_dist < 30:
                pan = max(-1.0, min(1.0, (nearest_pos - my_pos) / 50.0))
                self.sounds.play("radar", pan=pan)

    def _update_bots(self, dt):
        for bot in self.bots:
            if not bot["alive"]: continue
            bot["pos"] += bot["move_dir"] * MOVE_SPEED * 0.5
            if bot["pos"] <= 0 or bot["pos"] >= 100: bot["move_dir"] *= -1
            bot["shoot_timer"] -= dt
            if bot["shoot_timer"] <= 0:
                bot["shoot_timer"] = random.uniform(1.5, 4.0)
                dist = abs(bot["pos"] - self.pos)
                if dist <= 20 and self.alive:
                    dmg = max(3, 20 - int(dist))
                    self.health -= dmg
                    pan = max(-1.0, min(1.0, (bot["pos"] - self.pos) / 50.0))
                    self.sounds.play("enemy_shoot", pan=pan)
                    self.sounds.play("player_hit")
                    speak(f"{bot['name']} hit you! Health: {max(0,self.health)}.", interrupt=False)
                    if self.health <= 0:
                        self.alive = False; self.deaths += 1
                        self.sounds.play("death")
                        speak("You have been eliminated! Respawning in 5 seconds.")
                        def respawn():
                            time.sleep(5)
                            self.alive = True; self.health = 100; self.pos = 50.0
                            speak("You have respawned!")
                        threading.Thread(target=respawn, daemon=True).start()

    def _process_net(self):
        try:
            while True:
                ev = self.client.events.get_nowait()
                e = ev.get("event")
                my_id = self.client.my_id
                my_pos = self.client.my_pos
                if e == "hit":
                    if ev.get("target_id") == my_id:
                        self.sounds.play("player_hit")
                        speak(f"You were hit! Health: {ev.get('target_health',0)}.", interrupt=False)
                    elif ev.get("shooter_id") == my_id:
                        pan = max(-1.0, min(1.0, (ev.get("target_pos",50) - my_pos) / 50.0))
                        self.sounds.play("hit", pan=pan)
                        speak(f"Hit! Target health: {ev.get('target_health',0)}.", interrupt=False)
                    else:
                        pan = max(-1.0, min(1.0, (ev.get("shooter_pos",50) - my_pos) / 50.0))
                        self.sounds.play("enemy_shoot", pan=pan)
                elif e == "kill":
                    if ev.get("victim_id") == my_id:
                        self.sounds.play("death")
                        speak(f"You were eliminated by {ev.get('killer_name','enemy')}. Respawning in 5 seconds.")
                    elif ev.get("killer_id") == my_id:
                        self.sounds.play("kill")
                        speak(f"You eliminated {ev.get('victim_name','enemy')}!", interrupt=False)
                    else:
                        speak(f"{ev.get('killer_name')} eliminated {ev.get('victim_name')}.", interrupt=False)
                elif e == "empty":
                    self.sounds.play("empty")
                elif e == "chat":
                    speak(f"{ev.get('from_name')}: {ev.get('text')}", interrupt=False)
                elif e == "leave":
                    speak("A player has left the game.", interrupt=False)
                elif e == "disconnected":
                    speak("Disconnected from server!")
                    self.running = False
        except queue.Empty:
            pass

    def draw(self, surface):
        surface.fill((10,10,30))
        pygame.draw.rect(surface, (40,40,40), (50,80,700,20))
        pygame.draw.rect(surface, WHITE, (50,80,700,20), 1)
        my_x = int(50 + (self._pos()/100)*700)
        pygame.draw.rect(surface, GREEN, (my_x-5,75,10,30))
        src = list(self.client.players.values()) if self.client else self.bots
        for p in src:
            ex = int(50 + (p.get("pos",50)/100)*700)
            color = RED if p.get("alive",True) else (80,80,80)
            pygame.draw.rect(surface, color, (ex-4,77,8,26))
        hp = self._hp(); ammo = self._ammo()
        draw_bar(surface, 50,120,200,16, hp,100, GREEN if hp>30 else RED)
        draw_text(surface, f"HP:{hp}", 255,120,16,WHITE)
        draw_bar(surface, 400,120,150,16, ammo,30, BLUE)
        draw_text(surface, f"AMMO:{ammo}", 555,120,16,WHITE)
        if self._reloading:
            draw_text(surface, "RELOADING...", SCREEN_W//2,140,15,YELLOW,center=True)
        if self.paused:
            draw_text(surface, "── PAUSED ──", SCREEN_W//2,30,28,YELLOW,center=True)
            draw_text(surface, "ESC: Resume   M: Main Menu", SCREEN_W//2,65,16,WHITE,center=True)
        draw_text(surface, "← → Move  SPACE Shoot  R Reload  Q Radar  H Health  TAB Stats  ESC Pause",
                  SCREEN_W//2,175,12,(150,150,150),center=True)

# ─────────────────────────────────────────────────────────────
#  CONNECT SCREEN
# ─────────────────────────────────────────────────────────────
class ConnectScreen:
    def __init__(self, sounds, settings):
        self.sounds = sounds
        self.settings = settings
        self.client = None
        self.status = ""
        speak(f"Connect to server. Address: {settings['server_host']} port {settings['server_port']}. "
              f"Press Enter to connect. Press Escape to cancel.")

    def handle_key(self, key):
        if key == pygame.K_RETURN:
            speak("Connecting...")
            c = GameClient(self.settings)
            if c.connect(self.settings["server_host"], self.settings["server_port"], self.settings["player_name"]):
                self.client = c; speak("Connected! Starting game."); return "connected"
            else:
                self.status = "Connection failed."
                speak("Connection failed. Check the server address in Settings and try again.")
                return "stay"
        elif key == pygame.K_ESCAPE:
            return "cancel"
        return "stay"

    def draw(self, surface):
        surface.fill(BLACK)
        draw_text(surface, "Join Online Game", SCREEN_W//2, 20, 24, YELLOW, center=True)
        draw_text(surface, f"Server: {self.settings['server_host']}:{self.settings['server_port']}", SCREEN_W//2, 65, 18, WHITE, center=True)
        draw_text(surface, f"Player: {self.settings['player_name']}", SCREEN_W//2, 90, 18, GREEN, center=True)
        if self.status:
            draw_text(surface, self.status, SCREEN_W//2, 120, 16, RED, center=True)
        draw_text(surface, "Enter: Connect   Escape: Back", SCREEN_W//2, 160, 15, (150,150,150), center=True)

# ─────────────────────────────────────────────────────────────
#  HOW TO PLAY TEXT
# ─────────────────────────────────────────────────────────────
HOW_TO_PLAY = (
    "AudioBlast: How to Play. "
    "This is a one-dimensional audio shooting game. "
    "You and other players occupy positions on a 100-unit line. "
    "Use left and right arrow keys to move. "
    "Press Space to shoot. Enemies within 15 units can be hit. "
    "Closer enemies take more damage, up to 30 points. "
    "Press R to reload. Reloading takes 2 seconds and gives you 30 rounds. "
    "Press Q for a radar ping. You will hear each enemy's name, distance, and direction. "
    "Stereo audio tells you where enemies are. Left ear means they are to your left. Right ear means to your right. "
    "Press H to hear your health and ammo. "
    "Press Tab for full statistics. "
    "Press Escape to pause the game. "
    "You respawn 5 seconds after being eliminated. "
    "Good luck!"
)

# ─────────────────────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────────────────────
class App:
    def __init__(self):
        pygame.init()
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init(44100, -16, 2, 512)
        pygame.mixer.set_num_channels(32)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("AudioBlast")
        self.clock = pygame.time.Clock()
        self.settings = Settings()
        self.sounds = SoundBank(self.settings)
        self.music = MusicPlayer(self.settings)
        self.server = GameServer(self.settings["server_host"], self.settings["server_port"])
        self.state = "main_menu"
        self.session = None
        self.connect_screen = None
        self.file_picker = None
        self._build_menus()
        self.server.start()
        self.music.play("menu_music")
        speak("Welcome to AudioBlast! A fully accessible audio shooting game. Use arrow keys to navigate menus.")

    def _back_to_main(self):
        self.music.stop()
        self.music.play("menu_music")
        self.main_menu._spoken = False
        self.main_menu.enter()
        self.state = "main_menu"

    def _build_menus(self):
        def start_solo():
            self.music.stop(); self.music.play("game_music")
            self.session = GameSession(self.sounds, self.music, self.settings, solo=True)
            self.state = "game"

        def start_host():
            speak("Starting host. Connecting to local server.")
            self.music.stop(); self.music.play("game_music")
            c = GameClient(self.settings)
            if c.connect("127.0.0.1", self.settings["server_port"], self.settings["player_name"]):
                self.session = GameSession(self.sounds, self.music, self.settings, client=c)
                self.state = "game"
            else:
                speak("Failed to connect to local server. Please try again.")

        def start_join():
            self.connect_screen = ConnectScreen(self.sounds, self.settings)
            self.state = "connect"

        def open_settings():
            self.settings_menu._spoken = False
            self.settings_menu.enter()
            self.state = "settings"

        def open_help():
            speak(HOW_TO_PLAY)
            self.state = "help"

        def quit_game():
            speak("Goodbye!")
            pygame.time.wait(800)
            self.server.stop(); pygame.quit(); sys.exit(0)

        self.main_menu = Menu("AudioBlast Main Menu", [
            MenuItem("Practice Solo versus bots", action=start_solo),
            MenuItem("Host Online Game", action=start_host),
            MenuItem("Join Online Game", action=start_join),
            MenuItem("Settings", action=open_settings),
            MenuItem("How to Play", action=open_help),
            MenuItem("Quit", action=quit_game),
        ], self.sounds, self.settings)
        self.main_menu.enter()

        def pick_music(key, label):
            def _fn():
                speak(f"Opening file browser to choose {label}.")
                self.settings["_pick_key"] = key
            return _fn

        def clear_music(key):
            def _fn():
                self.settings[key] = ""
                speak("Music cleared.")
            return _fn

        def toggle_stereo():
            self.settings["sfx_stereo_pan"] = not self.settings["sfx_stereo_pan"]
            speak(f"Stereo panning {'on' if self.settings['sfx_stereo_pan'] else 'off'}.")

        def toggle_mono():
            self.settings["mono_mode"] = not self.settings["mono_mode"]
            speak(f"Mono mode {'on' if self.settings['mono_mode'] else 'off'}.")

        self.settings_menu = Menu("Settings", [
            MenuItem("Sound Effects Volume (left right arrows)", value_key="sfx_volume"),
            MenuItem("Music Volume (left right arrows)", value_key="music_volume"),
            MenuItem("Choose Menu Music", action=pick_music("menu_music", "menu music")),
            MenuItem("Clear Menu Music", action=clear_music("menu_music")),
            MenuItem("Choose In-Game Music", action=pick_music("game_music", "in-game music")),
            MenuItem("Clear In-Game Music", action=clear_music("game_music")),
            MenuItem("Toggle Stereo Panning", action=toggle_stereo),
            MenuItem("Toggle Mono Mode", action=toggle_mono),
            MenuItem("Back", action=self._back_to_main),
        ], self.sounds, self.settings, back_action=self._back_to_main)

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.server.stop(); pygame.quit(); sys.exit(0)
                elif event.type in (pygame.KEYDOWN, pygame.KEYUP):
                    self._handle_key(event)
            self._update(dt)
            self._draw()
            pygame.display.flip()

    def _handle_key(self, event):
        key = event.key; etype = event.type
        if self.state == "main_menu":
            if etype == pygame.KEYDOWN: self.main_menu.handle_key(key)
        elif self.state == "settings":
            if etype == pygame.KEYDOWN:
                self.settings_menu.handle_key(key)
                pk = self.settings.pop("_pick_key", None)
                if pk:
                    self.file_picker = FilePicker(self.sounds, self.settings, pk)
                    self.state = "file_picker"
        elif self.state == "file_picker":
            if etype == pygame.KEYDOWN and self.file_picker:
                result = self.file_picker.handle_key(key)
                if result in ("done", "cancel"):
                    if result == "cancel": speak("Cancelled.")
                    self.file_picker = None
                    self.settings_menu._spoken = False
                    self.settings_menu.enter()
                    self.state = "settings"
        elif self.state == "connect":
            if etype == pygame.KEYDOWN and self.connect_screen:
                result = self.connect_screen.handle_key(key)
                if result == "connected" and self.connect_screen.client:
                    self.music.stop(); self.music.play("game_music")
                    self.session = GameSession(self.sounds, self.music, self.settings, client=self.connect_screen.client)
                    self.connect_screen = None; self.state = "game"
                elif result == "cancel":
                    self.connect_screen = None; self._back_to_main()
        elif self.state == "game":
            if self.session: self.session.handle_key(key, etype)
        elif self.state == "help":
            if etype == pygame.KEYDOWN and key == pygame.K_ESCAPE:
                self._back_to_main()

    def _update(self, dt):
        if self.state == "game" and self.session:
            self.session.update(dt)
            if not self.session.running:
                if self.session.client: self.session.client.disconnect()
                self.session = None
                self._back_to_main()

    def _draw(self):
        if self.state == "main_menu":           self.main_menu.draw(self.screen)
        elif self.state == "settings":          self.settings_menu.draw(self.screen)
        elif self.state == "file_picker" and self.file_picker: self.file_picker.draw(self.screen)
        elif self.state == "connect" and self.connect_screen:  self.connect_screen.draw(self.screen)
        elif self.state == "game" and self.session:            self.session.draw(self.screen)
        elif self.state == "help":
            self.screen.fill(BLACK)
            draw_text(self.screen, "How to Play - Press ESC to return", SCREEN_W//2, 80, 18, YELLOW, center=True)
            draw_text(self.screen, "(Instructions are being spoken via text-to-speech)", SCREEN_W//2, 110, 14, WHITE, center=True)

if __name__ == "__main__":
    App().run()
