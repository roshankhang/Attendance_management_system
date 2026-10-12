import os
import django
import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ams.settings')
django.setup()

from home.models import Program, Routine, TimeSlot

def populate():
    # 1. Ensure TimeSlots exist
    slots_data = [
        (datetime.time(6, 15), datetime.time(7, 5)),   # Slot 1
        (datetime.time(7, 5), datetime.time(7, 55)),   # Slot 2
        (datetime.time(7, 55), datetime.time(8, 45)),  # Slot 3
        (datetime.time(8, 45), datetime.time(9, 15)),  # Slot 4 (Break)
        (datetime.time(9, 15), datetime.time(10, 5)),  # Slot 5
        (datetime.time(10, 5), datetime.time(10, 55)), # Slot 6
    ]

    time_slots = []
    print("Creating/Getting Time Slots...")
    for start, end in slots_data:
        slot, created = TimeSlot.objects.get_or_create(start_time=start, end_time=end)
        time_slots.append(slot)
        if created:
            print(f"Created slot: {slot}")

    # Map slots for easy access
    s_615 = time_slots[0]
    s_705 = time_slots[1]
    s_755 = time_slots[2]
    s_915 = time_slots[4]

    # 2. Get Program BIT
    try:
        bit_program = Program.objects.get(code='bit')
    except Program.DoesNotExist:
        print("Program 'bit' not found. Creating it...")
        bit_program = Program.objects.create(name="Bachelor of Information Technology", code="bit")

    SEMESTER = 3

    # 3. Clear existing routines for BIT Sem 3 to avoid duplicates
    print(f"Clearing existing routines for {bit_program.code} Semester {SEMESTER}...")
    Routine.objects.filter(program=bit_program, semester=SEMESTER).delete()

    # 4. Define Schedule Data
    # Days: 1=Mon, 2=Tue, 3=Wed, 4=Thu, 5=Fri, 6=Sat, 7=Sun
    # Based on Image:
    schedule = [
        # SUN (7)
        (7, s_615, "Information System Ethics", "Ms. Lubina Sharma"),
        (7, s_705, "Database Management System", "Er. Aakriti Gupta"),
        (7, s_915, "Data Structure & Algorithms", "Er. Deeyo Ranjan Dongol"),
        
        # MON (1)
        (1, s_615, "Information System Ethics", "Ms. Lubina Sharma"),
        (1, s_705, "Database Management System", "Er. Aakriti Gupta"),
        (1, s_915, "Data Structure & Algorithms", "Er. Deeyo Ranjan Dongol"),

        # TUE (2)
        (2, s_615, "Information System Ethics", "Ms. Lubina Sharma"),
        (2, s_705, "Database Management System", "Er. Aakriti Gupta"), # Visual placement looked like Col 2
        (2, s_915, "Operating Systems", "Er. Deeyo Ranjan Dongol"),

        # WED (3)
        (3, s_615, "Discrete Mathematics", "Er. Khem Nath Khatiwada"),
        (3, s_755, "Database Management System", "Er. Aakriti Gupta"), # Col 3
        (3, s_915, "Project-III", "Faculty from DOCSE, KU"),

        # THU (4)
        (4, s_615, "Discrete Mathematics", "Er. Khem Nath Khatiwada"),
        (4, s_755, "Operating Systems", "Er. Deeyo Ranjan Dongol"), # Col 3
        (4, s_915, "Project-III", "Faculty from DOCSE, KU"),

        # FRI (5)
        (5, s_615, "Discrete Mathematics", "Er. Khem Nath Khatiwada"),
        (5, s_755, "Operating Systems", "Er. Deeyo Ranjan Dongol"), # Col 3
        (5, s_915, "Project-III", "Faculty from DOCSE, KU"),
    ]

    # 5. Create Routines
    print("Creating Routines...")
    for day_num, slot, subject, venue_instructor in schedule:
        Routine.objects.create(
            program=bit_program,
            semester=SEMESTER,
            day=day_num,
            time_slot=slot,
            subject=subject,
            venue=venue_instructor, # Using venue field for Instructor name as per typical usage if no instructor field
            start_time=slot.start_time,
            end_time=slot.end_time
        )
        print(f"Added: {subject} on Day {day_num} at {slot.start_time}")

    print("Done! Routine populated successfully.")

if __name__ == '__main__':
    populate()
