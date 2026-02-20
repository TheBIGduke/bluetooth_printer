import asyncio
import websockets
import json
import os
import logging
from datetime import datetime
from printer_driver import BluetoothPrinter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ticket.log")),
        logging.StreamHandler()
    ]
)

# Spanish month names
MONTHS_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
}

# Prize Messages Configuration
# Maps prize number (int) to the message to be printed (str)
PRIZE_MESSAGES = {
    1: "FreePlay 100",
    2: "FreePlay 500",
    3: "FreePlay 200",
    4: "FreePlay 150",
    5: "FreePlay 250",
    6: "FreePlay 1000"
}

def print_ticket(prize_text):
    printer = BluetoothPrinter()
    try:
        if not printer.connect():
            return False, "Failed to connect to printer"

        # Use the integrated verify-image-print logic
        # Assuming logo.png is in the same directory as ticket.py
        current_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(current_dir, "logo.png")
        printer.print_image(logo_path)
        
        # Get current date
        now = datetime.now()
        date_str = f"{now.day} de {MONTHS_ES[now.month]}, {now.year}\n"
        
        # Print ticket content
        printer.print_text(date_str, align='center', font='B')
        printer.feed(1)
        printer.print_text("Felicidades! acabas de ganar...\n", align='center', bold=True)
        printer.print_text("--------------------------------\n")
        printer.feed(1)
        # Use dynamic prize text from mapping
        printer.print_text(f"{prize_text}\n", align='center', size='large', bold=True)
        printer.feed(1)
        printer.print_text("--------------------------------\n")
        printer.print_text("El premio es intransferible\n", align='center', bold=True)
        printer.feed(1)
        printer.print_text("Válido una vez por cliente por jornada\n", align='center', font='B')
        printer.print_text("Solo se podrá canjear el beneficio en\n", font='B', align='center')
        printer.print_text("la jornada que se emita el ticket\n", font='B', align='center')
        printer.print_text("La vigencia de uso del FreePlay\n", font='B', align='center')
        printer.print_text("es de 1 jornada\n", font='B', align='center')

        # Finish
        printer.feed(3) # Give room to tear off
        return True, "Ticket printed successfully"
    except Exception as e:
        logging.error(f"Printing error: {e}")
        return False, str(e)
    finally:
        printer.close()

async def handler(websocket):
    logging.info("Client connected")
    try:
        async for message in websocket:
            logging.info(f"Received: {message}")
            try:
                data = json.loads(message)
                command = data.get('command')
                
                if command == 'print_ticket':
                    # Extract prize number and map to message
                    prize_number = data.get('number')
                    prize_text = PRIZE_MESSAGES.get(prize_number, f"Premio #{prize_number}")
                    
                    logging.info(f"Printing message for prize #{prize_number}: {prize_text}")

                    # Run blocking printer code in executor to avoid blocking the event loop
                    loop = asyncio.get_running_loop()
                    success, msg = await loop.run_in_executor(None, print_ticket, prize_text)
                    
                    response = {
                        "type": "print_status",
                        "status": "success" if success else "error",
                        "message": msg
                    }
                    await websocket.send(json.dumps(response))
                else:
                    await websocket.send(json.dumps({"status": "error", "message": "Unknown command"}))
            
            except json.JSONDecodeError:
                await websocket.send(json.dumps({"status": "error", "message": "Invalid JSON"}))
            except Exception as e:
                logging.error(f"Error handling message: {e}")
                await websocket.send(json.dumps({"status": "error", "message": str(e)}))
    except websockets.exceptions.ConnectionClosed:
        logging.info("Client disconnected")

async def main():
    async with websockets.serve(handler, "0.0.0.0", 5000):
        logging.info("WebSocket server started on port 5000")
        await asyncio.get_running_loop().create_future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())