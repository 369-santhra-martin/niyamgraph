"""Frozen separately from the ten baseline and thirty diagnostic prompts."""

CASES = [
    ("duration", "Are instant transfers due in 12 sec?", None, "2024-05-10"),
    ("duration", "Is the instant transfer deadline 12 mins?", None, "2024-05-10"),
    (
        "duration",
        "Instant transfer deadline of 43,200 seconds?",
        "PAY-1#3.1",
        "2024-05-10",
    ),
    ("duration", "Reconcile the transfer ledger every 0.5 days", "REC-2#2.1"),
    ("duration", "Instant transfers in 180 min", "PAY-5#3.1"),
    ("duration", "Instant transfers within 3 fortnight", None),
    ("calendar", "Settlement logs for 730 days", None),
    ("calendar", "Settlement logs for 2 yrs", "PAY-7#5.4 REC-2#2.1"),
    ("currency", "Instant transfer deadline INR 3", None),
    ("currency", "Retain transaction records for $8", None),
    ("ratio", "Is the minimum capital ratio 8 bps?", None),
    ("ratio", "Is the minimum capital ratio 800 bps?", "107-V4#4.1"),
    ("premise", "Does record retention require 8 seconds?", None),
    ("premise", "Incident reporting within 12 minutes", None),
    ("premise", "Incident reporting within 720 minutes", "103-V4#4.1"),
    ("premise", "Settlement logs 24", None),
]
