import os
import time
import subprocess
import argparse


def launch_shortcut(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Shortcut not found: {path}")
    # On Windows, os.startfile will follow .lnk
    os.startfile(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--path', required=True, help='Path to .lnk or executable')
    parser.add_argument('--wait', type=int, default=6, help='Seconds to wait after launch')
    args = parser.parse_args()

    print(f"Launching {args.path}")
    launch_shortcut(args.path)
    print(f"Waiting {args.wait}s for the game to start...")
    time.sleep(args.wait)
    print("Done")
