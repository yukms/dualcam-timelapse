# Dual Canon Camera Timelapse

Control two Canon Rebel T7 (EOS 2000D) cameras simultaneously for timelapse photography using libgphoto2.

Named cameras **Hangang** and **Nakdong** are configured in `config/cameras.yaml`.

## Requirements

- Linux with libgphoto2 installed
- Python 3.9+
- Two Canon cameras connected via USB

```bash
# System packages (Debian/Ubuntu)
sudo apt install libgphoto2-dev gphoto2

# Python packages
pip install -r requirements.txt
```

## Configuration

Edit `config/cameras.yaml` to set exposure and output paths per camera:

```yaml
cameras:
  Hangang:
    port: null          # null = auto-detect; set to "usb:001,002" once known
    iso: "800"
    aperture: "8"
    shutter: "1/500"
    output_dir: "~/Desktop/Camera/Timelapse/Hangang"
  Nakdong:
    port: null
    iso: "800"
    aperture: "8"
    shutter: "1/500"
    output_dir: "~/Desktop/Camera/Timelapse/Nakdong"

timelapse:
  interval_seconds: 10
  total_photos: 3
```

List connected cameras to find port values:

```bash
python dual_timelapse.py --list-cameras
# or: python -m dualcam.discover
```

## Workflow

### Step 1: Automatic baseline (per camera)

Switch lens to **AF** and dial to **Auto (A+)**.

```bash
python capture_auto.py --camera Hangang
python capture_auto.py --camera Nakdong
```

Check EXIF on saved images for ISO, aperture, and shutter speed.

### Step 2: Manual calibration (per camera)

Switch lens to **MF** and dial to **Manual (M)**. Update `config/cameras.yaml` with tuned values, then:

```bash
python capture.py --camera Hangang
python capture.py --camera Nakdong
```

### Step 3: Production timelapse (both cameras in parallel)

Ensure both cameras are on **M** / **MF**. Run:

```bash
python dual_timelapse.py
```

Images save as `Hangang_YYYYMMDD_HHMMSS.jpg` and `Nakdong_YYYYMMDD_HHMMSS.jpg` in each camera's output directory.

Override settings from the command line:

```bash
python dual_timelapse.py --interval 15 --total 100
```

## Python API

```python
from dualcam import CameraManager

mgr = CameraManager.from_yaml("config/cameras.yaml")
mgr.capture("Hangang")
mgr.capture_all_parallel()
mgr.run_timelapse()
```

## Legacy single-camera scripts

`timelapse.py` and `timelapse_filename_in_time.py` remain as original single-camera references. Use `dual_timelapse.py` for dual-camera production.

## Troubleshooting

- **I/O in progress**: power-cycle the camera battery to reset the USB buffer
- **Setting change skipped**: ensure the dial is on Manual (M)
- **No cameras detected**: run `--list-cameras` and set explicit `port` values in YAML
