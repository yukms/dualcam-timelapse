"""Canon DSLR control via libgphoto2."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import gphoto2 as gp

logger = logging.getLogger(__name__)


@dataclass
class CameraSettings:
    iso: str = "800"
    aperture: str = "8"
    shutter: str = "1/500"
    output_dir: str = "~/Desktop/Camera/Timelapse"
    port: Optional[str] = None


class CanonCamera:
    """Controls a single Canon DSLR over USB via gphoto2."""

    def __init__(self, name: str, settings: CameraSettings, context: Optional[gp.Context] = None):
        self.name = name
        self.settings = settings
        self.context = context or gp.Context()
        self._camera: Optional[gp.Camera] = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self, port: Optional[str] = None) -> None:
        """Connect to the camera, optionally binding a specific USB port."""
        if self._connected:
            return

        port = port if port is not None else self.settings.port
        camera = gp.Camera()

        if port:
            port_info_list = gp.PortInfoList()
            port_info_list.load()
            idx = port_info_list.lookup_path(port)
            camera.set_port_info(port_info_list[idx])
            logger.info("[%s] Connecting via port %s", self.name, port)
        else:
            logger.info("[%s] Connecting via auto-detect", self.name)

        camera.init(self.context)
        self._camera = camera
        self._connected = True

        self._flush_event_queue()
        logger.info("[%s] Connected successfully", self.name)

    def _flush_event_queue(self) -> None:
        if not self._camera:
            return
        try:
            self._camera.wait_for_event(500, self.context)
        except Exception:
            pass

    def apply_settings(
        self,
        iso: Optional[str] = None,
        aperture: Optional[str] = None,
        shutter: Optional[str] = None,
    ) -> None:
        """Apply exposure settings from arguments or stored settings."""
        iso = iso if iso is not None else self.settings.iso
        aperture = aperture if aperture is not None else self.settings.aperture
        shutter = shutter if shutter is not None else self.settings.shutter

        logger.info("[%s] Applying settings ISO=%s Aperture=%s Shutter=%s", self.name, iso, aperture, shutter)
        self._set_config("iso", iso)
        self._set_config("aperture", aperture)
        self._set_config("shutterspeed", shutter)
        time.sleep(3.0)

    def _set_config(self, key: str, value: str) -> bool:
        if not self._camera:
            raise RuntimeError(f"[{self.name}] Camera not connected")

        try:
            config = self._camera.get_config(self.context)
            setting_widget = config.get_child_by_name(key)
            if setting_widget.get_value() != value:
                logger.info(
                    "[%s] Changing '%s' from [%s] -> [%s]",
                    self.name,
                    key,
                    setting_widget.get_value(),
                    value,
                )
                setting_widget.set_value(value)
                self._camera.set_config(config, self.context)
            else:
                logger.info("[%s] '%s' already set to [%s]", self.name, key, value)
            return True
        except Exception:
            logger.warning("[%s] Skipping setting change for '%s'", self.name, key)
            return False

    def capture_to(self, output_dir: Optional[str] = None, prefix: Optional[str] = None) -> Path:
        """Trigger shutter and download image with a timestamped filename."""
        if not self._camera:
            raise RuntimeError(f"[{self.name}] Camera not connected")

        output_dir = output_dir or self.settings.output_dir
        prefix = prefix or self.name
        local_dir = Path(os.path.expanduser(output_dir))
        local_dir.mkdir(parents=True, exist_ok=True)

        file_path = self._camera.capture(gp.GP_CAPTURE_IMAGE, self.context)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.jpg"
        target = local_dir / filename

        logger.info("[%s] Downloading to %s", self.name, target)
        camera_file = self._camera.file_get(
            file_path.folder,
            file_path.name,
            gp.GP_FILE_TYPE_NORMAL,
        )
        camera_file.save(str(target))
        return target

    def capture_auto(self, output_dir: Optional[str] = None, prefix: Optional[str] = None) -> Path:
        """Capture a single shot without applying manual exposure settings."""
        if not self._camera:
            raise RuntimeError(f"[{self.name}] Camera not connected")

        output_dir = output_dir or self.settings.output_dir
        prefix = prefix or self.name
        local_dir = Path(os.path.expanduser(output_dir))
        local_dir.mkdir(parents=True, exist_ok=True)

        file_path = self._camera.capture(gp.GP_CAPTURE_IMAGE, self.context)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.jpg"
        target = local_dir / filename

        logger.info("[%s] Auto-capture downloading to %s", self.name, target)
        camera_file = self._camera.file_get(
            file_path.folder,
            file_path.name,
            gp.GP_FILE_TYPE_NORMAL,
        )
        camera_file.save(str(target))
        return target

    def disconnect(self) -> None:
        """Disconnect cleanly from the camera."""
        if self._camera and self._connected:
            try:
                self._camera.exit(self.context)
            except Exception as exc:
                logger.warning("[%s] Error during disconnect: %s", self.name, exc)
            finally:
                self._camera = None
                self._connected = False
                logger.info("[%s] Disconnected", self.name)
