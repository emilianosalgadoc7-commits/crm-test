"""Small, auditable English/Spanish intent grammars. Unknown text passes to project help."""
import re

RULES = {
    "stockroom": [
        (r"(?:how many|stock de) ([\w.-]+)(?: are left)?", "stock {}"),
        (r"(?:reserve|reserva) (\d+) ([\w.-]+)", "hold {1} {0}"),
        (r"(?:my holds|mis reservas)", "mine"),
    ],
    "parcel_trace": [
        (r"(?:where is|dónde está|donde esta) ([\w.-]+)", "track {}"),
        (r"(?:show history for|historial de) ([\w.-]+)", "timeline {}"),
        (r"(?:my shipments|mis envíos)", "shipments"),
    ],
    "slot_book": [
        (r"(?:available slots in|horarios en) ([\w.-]+)", "slots {}"),
        (r"(?:book slot|reserva el turno) (\d+)", "book {}"),
        (r"(?:my bookings|mis citas)", "mine"),
    ],
    "runbook_desk": [
        (r"(?:look up|busca|how do i handle) (.+)", "find {}"),
        (r"(?:bookmark|guarda) ([\w.-]+)", "save {}"),
    ],
    "receivables": [
        (r"(?:what do i owe|cuánto debo|cuanto debo)", "balance"),
        (r"(?:show my open invoices|mis facturas pendientes)", "open"),
        (r"(?:show invoice|muestra factura) ([\w.-]+)", "invoice {}"),
    ],
    "incident_room": [
        (r"(?:report an incident|reporta incidente) (.+)", "open {}"),
        (r"(?:assign me incident|asígname incidente) (\d+)", "claim {}"),
        (r"(?:show the queue|muestra la cola)", "queue"),
    ],
    "quote_desk": [
        (r"(?:start a quote|nueva cotización)", "new"),
        (r"(?:add|agrega) (\d+) (?:units of |unidades de )?([\w.-]+)", "add {1} {0}"),
        (r"(?:ship to|destino) (.+)", "destination {}"),
        (r"(?:show my request|revisa mi solicitud)", "review"),
        (r"(?:confirm request|confirma solicitud)", "submit"),
    ],
}


def normalize(project, text):
    phrase = text.strip().strip("¿?¡!").strip()
    for pattern, command in RULES.get(project, ()):
        match = re.fullmatch(pattern, phrase, re.IGNORECASE)
        if match:
            return command.format(*match.groups())
    return text.strip()
