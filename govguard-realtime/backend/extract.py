import re

def extract_entities(text: str) -> dict:
    lines = text.split("\n")
    data = {
        "vendor":     "Unknown Vendor",
        "department": "Unknown Department",
        "amount":     0,
        "date":       "Unknown",
    }
    for line in lines:
        line  = line.strip()
        lower = line.lower()
        if not line:
            continue
        if lower.startswith("vendor"):
            data["vendor"] = line.split(":", 1)[-1].strip()
        elif lower.startswith("department") or lower.startswith("dept"):
            data["department"] = line.split(":", 1)[-1].strip()
        elif lower.startswith("amount") or lower.startswith("total") or lower.startswith("invoice amount"):
            raw     = line.split(":", 1)[-1].strip()
            cleaned = re.sub(r"[₹$,\s]", "", raw)
            try:
                data["amount"] = int(float(cleaned))
            except ValueError:
                data["amount"] = 0
        elif lower.startswith("date") or lower.startswith("invoice date"):
            data["date"] = line.split(":", 1)[-1].strip()
    return data
