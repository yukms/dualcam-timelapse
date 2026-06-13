"""USB port discovery helper for connected gphoto2 cameras."""

from __future__ import annotations

import sys

import gphoto2 as gp


def list_cameras() -> list[tuple[str, str]]:
    """Return detected cameras as (model_name, port) tuples."""
    return list(gp.Camera.autodetect())


def main() -> int:
    cameras = list_cameras()
    if not cameras:
        print("No cameras detected. Connect cameras and try again.")
        print("You can also run: gphoto2 --auto-detect")
        return 1

    print("Detected cameras:")
    for model, port in cameras:
        print(f"  {model}  ->  {port}")
    print("\nCopy the port values into config/cameras.yaml under each camera's 'port' key.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
