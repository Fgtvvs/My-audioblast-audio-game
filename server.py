"""
AudioBlast — Standalone Dedicated Server
Run on any headless Linux/Windows/Mac machine to host a permanent server.

Usage:
    python server.py
    python server.py --host 0.0.0.0 --port 9876

No display or sound card required.
"""
import sys, os, argparse, time, signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import GameServer

def main():
    parser = argparse.ArgumentParser(description="AudioBlast Dedicated Server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9876)
    args = parser.parse_args()
    print(f"AudioBlast Dedicated Server")
    print(f"Listening on {args.host}:{args.port}")
    print("Press Ctrl+C to stop.\n")
    server = GameServer(args.host, args.port)
    server.start()
    def shutdown(sig, frame):
        print("\nShutting down..."); server.stop(); sys.exit(0)
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
