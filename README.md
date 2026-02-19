# Bluetooth Printer Scripts

Scripts for Xprinter XP-P502A.

## Setup Connection

1. **Scan for devices:**
   ```bash
   hcitool scan
   # Look for device P502A-9e76 with MAC 86:A3:35:05:9E:76
   ```

2. **Bind RFCOMM port:**
   ```bash
   sudo rfcomm bind /dev/rfcomm0 86:A3:35:05:9E:76
   ```

3. **Permission (if needed):**
   ```bash
   sudo chmod 666 /dev/rfcomm0
   ```

## Usage

After binding, you can run the ticket script:

```bash
python3 ticket.py
```