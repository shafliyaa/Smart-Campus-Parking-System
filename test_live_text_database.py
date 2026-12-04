
from computer_vision.live_text_database import save_live_text

record_id = save_live_text(
    detected_text="HELLO SCPS",
    confidence=0.95
)

print("Live text saved successfully!")
print("Record ID:", record_id)
