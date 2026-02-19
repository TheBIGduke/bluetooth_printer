from escpos.printer import File
from PIL import Image

class BluetoothPrinter:
    """
    A simple program for Xprinter XP-P502A via Bluetooth RFCOMM.
    """

    # --- ESC/POS COMMAND CONSTANTS ---
    CMD_INIT = b'\x1b\x40'
    CMD_ALIGN_LEFT = b'\x1b\x61\x00'
    CMD_ALIGN_CENTER = b'\x1b\x61\x01'
    CMD_ALIGN_RIGHT = b'\x1b\x61\x02'
    CMD_BOLD_ON = b'\x1b\x45\x01'
    CMD_BOLD_OFF = b'\x1b\x45\x00'
    CMD_FONT_A = b'\x1b\x4d\x00' # Normal
    CMD_FONT_B = b'\x1b\x4d\x01' # Small
    CMD_SIZE_NORMAL = b'\x1d\x21\x00'
    CMD_SIZE_DOUBLE = b'\x1d\x21\x11' # Double Width & Height
    CMD_CANCEL_CHINESE = b'\x1c\x2e'  # FS . (Cancel Kanji mode)
    CMD_CODEPAGE_PC437 = b'\x1b\x74\x00' # ESC t 0 (Select PC437)

    def __init__(self, port='/dev/rfcomm0'):
        self.port = port
        self.connection = None
        # Try to set profile for image printing
        try:
            self.escpos = File(self.port)
            self.escpos.profile.media['width']['pixels'] = 384
        except:
            self.escpos = None

    def connect(self):
        try:
            # Opening in binary write mode with buffering=0 (unbuffered)
            self.connection = open(self.port, 'wb', buffering=0)
            print(f"Connected to {self.port}")
            self.send_raw(self.CMD_INIT) # Reset printer on connect
            self.send_raw(self.CMD_CANCEL_CHINESE) # Disable Chinese mode
            self.send_raw(self.CMD_CODEPAGE_PC437) # Set Code Page 437
            return True

        except PermissionError:
            print(f"Error: Permission denied accessing {self.port}.")
            print("Did you run 'sudo rfcomm bind /dev/rfcomm0 86:A3:35:05:9E:76'?")
            print("Try running: sudo chmod 666 /dev/rfcomm0")

        except FileNotFoundError:
            print(f"Error: Could not find {self.port}.")
            print("Did you run hcitool scan?")

        except Exception as e:
            print(f"Connection failed: {e}")

        return False

    def close(self):
        if self.connection:
            try:
                self.connection.close()
                print("Manual connection closed.")
            except Exception as e:
                print(f"Error closing manual connection: {e}")
            self.connection = None

        if self.escpos:
            try:
                self.escpos.close()
                print("ESCPOS connection closed.")
            except Exception as e:
                print(f"Error closing ESCPOS connection: {e}")
            self.escpos = None

    def send_raw(self, data):
        """Sends raw bytes to the printer."""
        if self.connection:
            self.connection.write(data)
        else:
            print("Error: Not connected.")

    def print_text(self, text, align='left', bold=False, size='normal', font='A'):
        """High-level function to print formatted text."""
        
        # Set Alignment
        if align == 'center': self.send_raw(self.CMD_ALIGN_CENTER)
        elif align == 'right': self.send_raw(self.CMD_ALIGN_RIGHT)
        else: self.send_raw(self.CMD_ALIGN_LEFT)

        # Set Font Properties
        if bold: self.send_raw(self.CMD_BOLD_ON)
        else: self.send_raw(self.CMD_BOLD_OFF)

        if size == 'large': self.send_raw(self.CMD_SIZE_DOUBLE)
        else: self.send_raw(self.CMD_SIZE_NORMAL)

        if font == 'B': self.send_raw(self.CMD_FONT_B)
        else: self.send_raw(self.CMD_FONT_A)

        # Print the text (encoded as CP437 for Spanish accents)
        try:
            self.send_raw(text.encode('cp437')) 
        except UnicodeEncodeError:
            # Fallback if character not supported
            self.send_raw(text.encode('ascii', 'ignore'))

        # Reset to defaults
        self.send_raw(self.CMD_BOLD_OFF)
        self.send_raw(self.CMD_SIZE_NORMAL)

    def feed(self, lines=1):
        """Advance paper."""
        self.send_raw(b'\n' * lines)
    
    def print_image(self, image_path):
        """
        Prints an image using python-escpos library logic but tailored for this flow.
        """
        try:
            
            # Implementation matching original logic:
            img = Image.open(image_path)
            target_width = 376
            if img.width > target_width:
                ratio = target_width / img.width
                new_height = int(img.height * ratio)
                img = img.resize((target_width, new_height), Image.Resampling.LANCZOS)
            
            final_img = Image.new("RGB", (384, img.height), "white")
            left_margin = (384 - img.width) // 2
            final_img.paste(img, (left_margin, 0))

            width, height = final_img.size
            chunk_height = 128
            current_y = 0
            
            from escpos.printer import Dummy
            dummy = Dummy()
            
            while current_y < height:
                box = (0, current_y, width, min(current_y + chunk_height, height))
                strip = final_img.crop(box)
                dummy.image(strip, impl="bitImageColumn")
                current_y += chunk_height
            
            # Send the generated bytes
            self.send_raw(dummy.output)
            
        except Exception as e:
            print(f"Image print error: {e}")
