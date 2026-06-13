#!/usr/bin/env python3
"""Run a parallel timelapse across all configured cameras."""

import argparse
import logging
import sys

from dualcam import CameraManager

DEFAULT_CONFIG = "config/cameras.yaml"


def main() -> int:
    parser = argparse.ArgumentParser(description="Dual-camera parallel timelapse")
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help=f"Path to cameras YAML config (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=None,
        help="Override interval_seconds from config",
    )
    parser.add_argument(
        "--total",
        type=int,
        default=None,
        help="Override total_photos from config",
    )
    parser.add_argument(
        "--list-cameras",
        action="store_true",
        help="List detected USB cameras and exit",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    if args.list_cameras:
        from dualcam.discover import main as discover_main

        return discover_main()

    manager = CameraManager.from_yaml(args.config)
    success = manager.run_timelapse(
        interval_seconds=args.interval,
        total_photos=args.total,
    )
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
