import re

def normalize_phone(phone):
    if not phone or str(phone).strip() == "":
        return None
    digits = re.sub(r'\D', '', str(phone))   
    if len(digits) > 10:
        digits = digits[-10:]                 
    return digits if len(digits) == 10 else None

def normalize_email(email):
    if not email or str(email).strip() == "":
        return None
    return str(email).strip().lower()

def normalize_city(city):
    if not city:
        return None
    city = str(city).strip().lower()
    aliases = {
        "gurugram": "gurgaon",
        "new delhi": "delhi",
        "delhi ncr": "delhi",
        "bangalore": "bengaluru",
    }
    return aliases.get(city, city)

def normalize_verified(val):
    if not val:
        return None
    val = str(val).strip().lower()
    return val in ("y", "yes")

def normalize_ctc(ctc):
    if ctc is None:
        return None
    ctc = float(ctc)
    if ctc < 100:          # ye lakhs mein hai (jaise 4.2 ya 8.3)
        return int(ctc * 100000)
    return int(ctc)

def normalize_name(name):
    if not name:
        return None
    return str(name).strip().title()