"""Multi-camera manager with YAML configuration and parallel capture."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

import gphoto2 as gp
import yaml

from .camera import CameraSettings, CanonCamera

logger = logging.getLogger(__name__)


class CameraManager:
    """Manages named Canon cameras loaded from YAML configuration."""

    def __init__(
        self,
        cameras: Dict[str, CanonCamera],
        timelapse_config: Optional[Dict[str, Any]] = None,
        context: Optional[gp.Context] = None,
    ):
        self._cameras = cameras
        self._timelapse_config = timelapse_config or {}
        self._context = context or gp.Context()
        self._connected = False

    @classmethod
    def from_yaml(cls, config_path: str) -> "CameraManager":
        """Load camera definitions and timelapse settings from a YAML file."""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(path, "r", encoding="utf-8") as handle:
            config = yaml.safe_load(handle) or {}

        cameras_config = config.get("cameras", {})
        if not cameras_config:
            raise ValueError("YAML config must contain a 'cameras' section")

        context = gp.Context()
        cameras: Dict[str, CanonCamera] = {}
        for name, cam_config in cameras_config.items():
            settings = CameraSettings(
                iso=str(cam_config.get("iso", "800")),
                aperture=str(cam_config.get("aperture", "8")),
                shutter=str(cam_config.get("shutter", "1/500")),
                output_dir=cam_config.get("output_dir", "~/Desktop/Camera/Timelapse"),
                port=cam_config.get("port"),
            )
            cameras[name] = CanonCamera(name=name, settings=settings, context=context)

        return cls(
            cameras=cameras,
            timelapse_config=config.get("timelapse", {}),
            context=context,
        )

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "CameraManager":
        """Build a manager from an already-loaded configuration dictionary."""
        cameras_config = config.get("cameras", {})
        if not cameras_config:
            raise ValueError("Config must contain a 'cameras' section")

        context = gp.Context()
        cameras: Dict[str, CanonCamera] = {}
        for name, cam_config in cameras_config.items():
            settings = CameraSettings(
                iso=str(cam_config.get("iso", "800")),
                aperture=str(cam_config.get("aperture", "8")),
                shutter=str(cam_config.get("shutter", "1/500")),
                output_dir=cam_config.get("output_dir", "~/Desktop/Camera/Timelapse"),
                port=cam_config.get("port"),
            )
            cameras[name] = CanonCamera(name=name, settings=settings, context=context)

        return cls(
            cameras=cameras,
            timelapse_config=config.get("timelapse", {}),
            context=context,
        )

    @property
    def camera_names(self) -> List[str]:
        return list(self._cameras.keys())

    def get(self, name: str) -> CanonCamera:
        """Return a named camera instance."""
        if name not in self._cameras:
            raise KeyError(f"Unknown camera '{name}'. Available: {self.camera_names}")
        return self._cameras[name]

    def connect_all(self) -> Dict[str, bool]:
        """Connect all configured cameras. Returns per-camera success map."""
        results: Dict[str, bool] = {}
        for name, camera in self._cameras.items():
            try:
                camera.connect()
                results[name] = True
            except gp.GPhoto2Error as exc:
                logger.error("[%s] Connection failed: %s", name, exc)
                results[name] = False
            except Exception as exc:
                logger.error("[%s] Unexpected connection error: %s", name, exc)
                results[name] = False

        self._connected = any(results.values())
        return results

    def disconnect_all(self) -> None:
        """Disconnect all cameras."""
        for camera in self._cameras.values():
            camera.disconnect()
        self._connected = False

    def apply_settings_all(self) -> None:
        """Apply manual exposure settings on all connected cameras."""
        for camera in self._cameras.values():
            if camera.is_connected:
                camera.apply_settings()

    def capture(self, name: str) -> Optional[Path]:
        """Capture a single image from a named camera."""
        camera = self.get(name)
        if not camera.is_connected:
            camera.connect()
            camera.apply_settings()

        try:
            return camera.capture_to()
        except gp.GPhoto2Error as exc:
            logger.error("[%s] Capture failed: %s", name, exc)
            return None
        except Exception as exc:
            logger.error("[%s] Unexpected capture error: %s", name, exc)
            return None

    def _capture_worker(self, name: str) -> tuple[str, Optional[Path], Optional[str]]:
        """Thread worker for parallel capture with isolated error handling."""
        camera = self.get(name)
        try:
            if not camera.is_connected:
                camera.connect()
            path = camera.capture_to()
            return name, path, None
        except gp.GPhoto2Error as exc:
            return name, None, str(exc)
        except Exception as exc:
            return name, None, str(exc)

    def capture_all_parallel(self) -> Dict[str, Optional[Path]]:
        """Capture from all cameras in parallel using threads."""
        results: Dict[str, Optional[Path]] = {}
        names = self.camera_names

        with ThreadPoolExecutor(max_workers=len(names)) as pool:
            futures = {pool.submit(self._capture_worker, name): name for name in names}
            for future in as_completed(futures):
                name, path, error = future.result()
                if error:
                    logger.error("[%s] Parallel capture failed: %s", name, error)
                else:
                    logger.info("[%s] Parallel capture saved to %s", name, path)
                results[name] = path

        return results

    def run_timelapse(
        self,
        interval_seconds: Optional[int] = None,
        total_photos: Optional[int] = None,
    ) -> bool:
        """Run a parallel timelapse across all configured cameras."""
        interval = interval_seconds or self._timelapse_config.get("interval_seconds", 10)
        total = total_photos or self._timelapse_config.get("total_photos", 3)

        logger.info(
            "Starting timelapse: %d frames every %ds across %s",
            total,
            interval,
            ", ".join(self.camera_names),
        )

        connect_results = self.connect_all()
        if not any(connect_results.values()):
            logger.error("No cameras connected; aborting timelapse")
            return False

        self.apply_settings_all()

        try:
            for frame in range(1, total + 1):
                start_time = time.time()
                logger.info("[%d/%d] Triggering parallel capture", frame, total)
                self.capture_all_parallel()

                elapsed = time.time() - start_time
                sleep_needed = max(0, interval - elapsed)
                if frame < total:
                    logger.info("Sleeping %.2fs until next interval", sleep_needed)
                    time.sleep(sleep_needed)

            logger.info("Timelapse completed successfully")
            return True
        finally:
            self.disconnect_all()
