
from computer_vision.live_camera import run_live_camera
from computer_vision.live_text_camera import run_live_text_camera
from computer_vision.demo_registration_summary import generate_registration_summary
from computer_vision.demo_event_handoff import generate_demo_event


def run_scps_demo():

    print("\n======================================")
    print("       SCPS SYSTEM DEMONSTRATION")
    print("======================================")

    # 1. Anonymous live vehicle detection
    print("\n[1] LIVE VEHICLE DETECTION")
    input("Press ENTER to start vehicle detection... ")
    run_live_camera()

    # 2. Synthetic live OCR
    print("\n[2] SYNTHETIC LIVE OCR")
    input("Press ENTER to start synthetic OCR... ")
    run_live_text_camera()

    # 3. Database summary
    print("\n[3] DATABASE REGISTRATION SUMMARY")
    generate_registration_summary()

    # 4. Synthetic role and parking-zone handoff
    print("\n[4] PERSON 3 EVENT HANDOFF")

    event = generate_demo_event("DEMO123", "CS-01")

    print("Handoff data:")
    print(event)

    print("\n======================================")
    print("       SCPS DEMO COMPLETED")
    print("======================================")


if __name__ == "__main__":
    run_scps_demo()

