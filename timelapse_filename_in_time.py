import os
import sys
import time
from datetime import datetime
import gphoto2 as gp

# --- CONFIGURATION SETTINGS ---
INTERVAL_SECONDS = 10    # Time between photos
TOTAL_PHOTOS = 3        # Number of pictures to take total

TARGET_ISO = "800"
TARGET_APERTURE = "8"
TARGET_SHUTTER = "1/500"
# ------------------------------

def set_camera_config(camera, context, key, value):
    """Safely updates a camera property config tree without freezing the bus."""
    try:
        config = camera.get_config(context)
        setting_widget = config.get_child_by_name(key)
        if setting_widget.get_value() != value:
            print(f"  Changing '{key}' from [{setting_widget.get_value()}] -> [{value}]")
            setting_widget.set_value(value)
            camera.set_config(config, context)
        else:
            print(f"  '{key}' is already set to [{value}]")
        return True
    except Exception:
        # If it fails, log it but don't let it crash the script execution
        print(f"  [!] Skipping setting change for '{key}' (Hardware busy or unchanged).")
        return False

def main():
    print("Connecting to Canon Rebel T7...")
    context = gp.Context()
    camera = gp.Camera()
    
    try:
        camera.init(context)
        print("Successfully connected.")
        
        # --- HARDWARE FLUSH ---
        print("Flushing camera USB event queue...")
        try:
            camera.wait_for_event(500, context)
        except:
            pass

        # --- PHASE 1: Apply Settings ---
        print("\n--- Applying Custom Camera Profiles ---")
        set_camera_config(camera, context, "iso", TARGET_ISO)
        set_camera_config(camera, context, "aperture", TARGET_APERTURE)
        set_camera_config(camera, context, "shutterspeed", TARGET_SHUTTER)
        
        print("  Waiting 3 seconds for physical hardware to stabilize...")
        time.sleep(3.0)
        
        # --- PHASE 2: Time-lapse Sequence ---
        print(f"\n--- Starting Time-Lapse ({TOTAL_PHOTOS} frames, every {INTERVAL_SECONDS}s) ---")
        
        local_dir = os.path.expanduser('~/Desktop/Camera/Timelapse')
        os.makedirs(local_dir, exist_ok=True)

        for i in range(1, TOTAL_PHOTOS + 1):
            start_time = time.time()
            print(f"\n[{i}/{TOTAL_PHOTOS}] Triggering Shutter...")
            
            # Simple, standard trigger sequence
            file_path = camera.capture(gp.GP_CAPTURE_IMAGE, context)
            
            # Generate filename using current date and time (YYYYMMDD_HHMMSS)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{timestamp}.jpg"
            
            target_destination = os.path.join(local_dir, filename)
            print(f"  Downloading data to {target_destination}...")
            
            # Direct warning-free download logic
            camera_file = camera.file_get(
                file_path.folder, 
                file_path.name, 
                gp.GP_FILE_TYPE_NORMAL
            )
            camera_file.save(target_destination)
            
            # Enforce intervals cleanly by keeping track of overhead processing time
            elapsed = time.time() - start_time
            sleep_needed = max(0, INTERVAL_SECONDS - elapsed)
            
            if i < TOTAL_PHOTOS:
                print(f"  Sleeping {sleep_needed:.2f} seconds until next shot...")
                time.sleep(sleep_needed)

        # Finished everything cleanly
        camera.exit(context)
        print("\n Time-Lapse Completed Successfully!")
        
    except gp.GPhoto2Error as e:
        print(f"\n[!] Hardware Error: {e.string}")
        print("If 'I/O in progress', power-cycle the camera battery and try again.")
        return 1
    except Exception as e:
        print(f"\n[!] Unexpected Error: {e}")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
