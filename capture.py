#!/usr/bin/env python3
"""Capture a single manual-exposure test shot from a named camera."""

import argparse
import logging
import subprocess
import sys

from dualcam import CameraManager

DEFAULT_CONFIG = "config/cameras.yaml"


def main() -> int:
    parser = argparse.ArgumentParser(description="Single manual-exposure capture")
    parser.add_argument(
        "--camera",
        default="Hangang",
        help="Camera name from config (default: Hangang)",
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help=f"Path to cameras YAML config (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument("--no-preview", action="store_true", help="Do not open the saved image")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    manager = CameraManager.from_yaml(args.config)
    camera = manager.get(args.camera)

    try:
        camera.connect()
        camera.apply_settings()
        path = camera.capture_to()
        camera.disconnect()

        if path and not args.no_preview:
            subprocess.call(["xdg-open", str(path)])

        return 0 if path else 1
    except Exception as exc:
        logging.error("Capture failed: %s", exc)
        camera.disconnect()
        return 1


if __name__ == "__main__":
    sys.exit(main())
