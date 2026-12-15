import json
from collections import Counter

from gateway import Gateway


def main():
    gateway = Gateway()
    results = [
        ("Lookup public fields", gateway.lookup_customer("C003", ["first_name", "city", "plan"])),
        ("Lookup contact fields", gateway.lookup_customer("C003", ["email", "phone"])),
        ("Lookup protected fields", gateway.lookup_customer("C003", ["national_id", "health_note"])),
        ("Search by city", gateway.search_customers("Sample Bay")),
        ("Attempt access request", gateway.access_request("C003")),
    ]
    counts = Counter()
    for label, (rows, decisions, message) in results:
        print(f"\n{label}\n{json.dumps(rows, indent=2)}")
        if message:
            print(message)
        counts.update(decisions.values())
    print("\nRequested | Allowed | Redacted | Denied")
    print(f"{sum(counts.values()):9}"
          f" | {counts['allow']:7} | {counts['redact']:8} | {counts['deny']:6}")
    return results


if __name__ == "__main__":
    main()
