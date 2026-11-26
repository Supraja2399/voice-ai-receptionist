"""Generate the synthetic knowledge base for the Voice AI Receptionist.

Fictional clinic: Riverside Family Clinic. All documents, names, dates,
and phone numbers are synthetic. No real data, no real PII.
Run:  python scripts/generate_kb.py
Writes: data/synthetic/docs.json and data/synthetic/appointments.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "synthetic"

DOCS = [
    # ---- Services (SVC) ----
    {
        "doc_id": "SVC-001",
        "title": "Annual physical exam",
        "type": "services",
        "text": (
            "Riverside Family Clinic offers annual physical exams for adults. "
            "The exam includes blood pressure, heart and lung checks, a basic "
            "blood panel, and a review of medications and vaccinations. "
            "Appointments last 45 minutes and are available Monday to Friday."
        ),
    },
    {
        "doc_id": "SVC-002",
        "title": "Flu shots and vaccinations",
        "type": "services",
        "text": (
            "Flu shots are available every weekday from September through March, "
            "no appointment needed for flu shots only. The clinic also gives "
            "tetanus boosters, COVID-19 boosters, and travel vaccinations by "
            "appointment. Bring your insurance card and vaccination record."
        ),
    },
    {
        "doc_id": "SVC-003",
        "title": "Pediatric checkups",
        "type": "services",
        "text": (
            "Pediatric checkups are offered for children from birth to age 17. "
            "Well-child visits include growth tracking, developmental screening, "
            "and school-required vaccinations. A parent or legal guardian must "
            "attend with the child."
        ),
    },
    {
        "doc_id": "SVC-004",
        "title": "Diabetes management",
        "type": "services",
        "text": (
            "The diabetes management program includes quarterly A1C blood tests, "
            "blood sugar log reviews, foot checks, and nutrition counselling. "
            "Patients are seen by Dr. Patel or Nurse Rivera. Bring your glucose "
            "meter and medication list to every visit."
        ),
    },
    {
        "doc_id": "SVC-005",
        "title": "Blood pressure screening",
        "type": "services",
        "text": (
            "Free blood pressure screening is available at the front desk every "
            "weekday from 8am to 5pm, no appointment needed. If your reading is "
            "high, the nurse on duty will arrange a same-day appointment with a "
            "clinician."
        ),
    },
    {
        "doc_id": "SVC-006",
        "title": "Laboratory blood work",
        "type": "services",
        "text": (
            "On-site laboratory blood work is available Monday to Friday, 7am to "
            "11am, for fasting tests, and until 4pm for non-fasting tests. Most "
            "results are ready within 2 business days and are shared by phone "
            "or through the patient portal."
        ),
    },
    {
        "doc_id": "SVC-007",
        "title": "Sports physicals",
        "type": "services",
        "text": (
            "Sports physicals for school and club athletes take 30 minutes and "
            "cost 40 dollars self-pay. Bring the school sports physical form "
            "with the parent section completed. Forms are signed at the visit "
            "and a copy is kept on file."
        ),
    },
    {
        "doc_id": "SVC-008",
        "title": "Telehealth video visits",
        "type": "services",
        "text": (
            "Telehealth video visits are available Monday to Friday for follow-up "
            "appointments, prescription reviews, and minor illness consultations. "
            "You need a smartphone or computer with a camera and a quiet room. "
            "A link is sent by text message 30 minutes before the visit."
        ),
    },
    {
        "doc_id": "SVC-009",
        "title": "Minor injury care",
        "type": "services",
        "text": (
            "The clinic treats minor injuries such as sprains, small cuts, and "
            "minor burns during opening hours. Walk-ins are accepted for minor "
            "injuries. For serious injuries, chest pain, or heavy bleeding, call "
            "emergency services immediately instead of coming to the clinic."
        ),
    },
    {
        "doc_id": "SVC-010",
        "title": "Women's health services",
        "type": "services",
        "text": (
            "Women's health services include annual well-woman exams, cervical "
            "screening, and contraception counselling. Appointments are with Dr. "
            "Chen or Nurse Alvarez. Screening reminders are sent by text message."
        ),
    },
    {
        "doc_id": "SVC-011",
        "title": "Mental health referrals",
        "type": "services",
        "text": (
            "The clinic provides mental health referrals to licensed counsellors "
            "and therapists in the local network. A clinician will discuss your "
            "needs at a regular appointment and send the referral the same day. "
            "For a mental health crisis, call the crisis helpline 988 at any time."
        ),
    },
    {
        "doc_id": "SVC-012",
        "title": "X-ray and imaging referrals",
        "type": "services",
        "text": (
            "X-ray and imaging referrals are arranged with Riverside Imaging "
            "Center, located two blocks from the clinic. The referral is sent "
            "electronically and the imaging center calls you within 1 business "
            "day to schedule. Bring your insurance card to the imaging visit."
        ),
    },
    # ---- Hours and location (HRS) ----
    {
        "doc_id": "HRS-001",
        "title": "Weekday opening hours",
        "type": "hours_location",
        "text": (
            "Riverside Family Clinic is open Monday to Friday from 8am to 6pm. "
            "The phone lines open at 8am and the last appointment of the day "
            "starts at 5:15pm."
        ),
    },
    {
        "doc_id": "HRS-002",
        "title": "Saturday opening hours",
        "type": "hours_location",
        "text": (
            "On Saturdays the clinic is open from 9am to 1pm for pre-booked "
            "appointments only. There are no walk-in appointments on Saturdays. "
            "The clinic is closed on Sundays."
        ),
    },
    {
        "doc_id": "HRS-003",
        "title": "Clinic address",
        "type": "hours_location",
        "text": (
            "Riverside Family Clinic is located at 42 Willow Street, Rivertown, "
            "NJ 08001. The entrance is on Willow Street, next to the public "
            "library. The clinic phone number is 555-014-2200."
        ),
    },
    {
        "doc_id": "HRS-004",
        "title": "Parking",
        "type": "hours_location",
        "text": (
            "Free patient parking is available in the lot behind the clinic, "
            "entered from Oak Avenue. Street parking on Willow Street is metered "
            "and limited to 2 hours. Accessible parking spaces are beside the "
            "main entrance."
        ),
    },
    {
        "doc_id": "HRS-005",
        "title": "Public transit directions",
        "type": "hours_location",
        "text": (
            "The clinic is a 5-minute walk from the Rivertown bus station. Bus "
            "routes 4 and 12 stop directly outside on Willow Street. The nearest "
            "train station is Rivertown Central, a 10-minute walk away."
        ),
    },
    {
        "doc_id": "HRS-006",
        "title": "Holiday hours",
        "type": "hours_location",
        "text": (
            "The clinic is closed on New Year's Day, Thanksgiving, and Christmas "
            "Day. On other public holidays the clinic opens 9am to 1pm for "
            "pre-booked appointments only. Holiday hours are posted on the door "
            "and the phone message two weeks in advance."
        ),
    },
    {
        "doc_id": "HRS-007",
        "title": "After-hours phone line",
        "type": "hours_location",
        "text": (
            "Outside opening hours, callers reach the after-hours nurse advice "
            "line at 555-014-2299. The line is staffed by registered nurses from "
            "6pm to 8am on weekdays and all day on Sundays. For emergencies, "
            "call emergency services."
        ),
    },
    {
        "doc_id": "HRS-008",
        "title": "Wheelchair access",
        "type": "hours_location",
        "text": (
            "The clinic is fully wheelchair accessible, with step-free access "
            "from the parking lot, an accessible restroom on the ground floor, "
            "and a lift to the first-floor consulting rooms."
        ),
    },
    # ---- Policies (POL) ----
    {
        "doc_id": "POL-001",
        "title": "Appointment cancellation policy",
        "type": "policies",
        "text": (
            "Appointments can be cancelled or rescheduled free of charge up to "
            "24 hours before the appointment time. Call 555-014-2200 or use the "
            "patient portal. Cancellations with less than 24 hours notice are "
            "recorded as late cancellations."
        ),
    },
    {
        "doc_id": "POL-002",
        "title": "No-show fee policy",
        "type": "policies",
        "text": (
            "Patients who miss an appointment without cancelling are charged a "
            "25 dollar no-show fee. After three no-shows in 12 months, future "
            "appointments must be booked by phone and a deposit may be required."
        ),
    },
    {
        "doc_id": "POL-003",
        "title": "Insurance accepted",
        "type": "policies",
        "text": (
            "The clinic accepts most major insurance plans, including Aetna, "
            "Blue Cross Blue Shield, Cigna, UnitedHealthcare, and Medicare. "
            "Medicaid is accepted for pediatric visits only. Bring your "
            "insurance card to every visit so coverage can be verified."
        ),
    },
    {
        "doc_id": "POL-004",
        "title": "Self-pay pricing",
        "type": "policies",
        "text": (
            "Self-pay prices are 120 dollars for a standard visit, 180 dollars "
            "for an annual physical, and 40 dollars for a sports physical. "
            "Payment is due at the time of the visit by card or cash. A 20 "
            "percent discount applies when the full amount is paid at booking."
        ),
    },
    {
        "doc_id": "POL-005",
        "title": "New patient registration",
        "type": "policies",
        "text": (
            "New patients must complete a registration form and bring photo "
            "identification, an insurance card, and a list of current "
            "medications to their first visit. Registration takes about 15 "
            "minutes, so please arrive 15 minutes early."
        ),
    },
    {
        "doc_id": "POL-006",
        "title": "Prescription refill policy",
        "type": "policies",
        "text": (
            "Prescription refill requests take 2 business days to process. "
            "Request refills through the patient portal or by phone. Controlled "
            "medications require an in-person visit and cannot be refilled by "
            "phone. Allow extra time before holidays."
        ),
    },
    {
        "doc_id": "POL-007",
        "title": "Referral process",
        "type": "policies",
        "text": (
            "Specialist referrals are sent electronically within 2 business days "
            "of your visit. The specialist's office will call you to schedule. "
            "If you have not heard from the specialist within 5 business days, "
            "call the clinic front desk."
        ),
    },
    {
        "doc_id": "POL-008",
        "title": "Privacy and medical records",
        "type": "policies",
        "text": (
            "Your medical information is kept private and is only shared with "
            "your care team or with your written permission. You may request a "
            "copy of your medical records at the front desk; copies are ready "
            "within 5 business days and the first copy is free."
        ),
    },
    {
        "doc_id": "POL-009",
        "title": "Walk-in policy",
        "type": "policies",
        "text": (
            "Walk-in appointments are accepted Monday to Friday for minor "
            "illness and minor injuries only, subject to availability. Walk-in "
            "patients are seen in order of arrival and may wait up to 90 "
            "minutes at busy times. Annual physicals and specialist clinics "
            "cannot be booked as walk-ins."
        ),
    },
    {
        "doc_id": "POL-010",
        "title": "Late arrival policy",
        "type": "policies",
        "text": (
            "Patients who arrive more than 15 minutes late may need to "
            "reschedule, depending on the clinician's schedule. Please call "
            "ahead if you are running late so the front desk can advise you."
        ),
    },
    {
        "doc_id": "POL-011",
        "title": "Payment methods",
        "type": "policies",
        "text": (
            "The clinic accepts credit and debit cards, cash, and checks. "
            "Payment plans are available for bills over 200 dollars; ask at the "
            "front desk. Insurance co-pays are collected at check-in."
        ),
    },
    {
        "doc_id": "POL-012",
        "title": "Interpreter services",
        "type": "policies",
        "text": (
            "Free interpreter services are available for Spanish, Mandarin, and "
            "Arabic. Request an interpreter when booking, at least 48 hours "
            "before the visit. A family member may also attend to help translate."
        ),
    },
    # ---- FAQs (FAQ) ----
    {
        "doc_id": "FAQ-001",
        "title": "How do I book an appointment?",
        "type": "faqs",
        "text": (
            "You can book an appointment by calling 555-014-2200 during opening "
            "hours, through the patient portal, or in person at the front desk. "
            "This voice assistant can also take your booking request and hold it "
            "for a staff member to confirm."
        ),
    },
    {
        "doc_id": "FAQ-002",
        "title": "What should I bring to my first visit?",
        "type": "faqs",
        "text": (
            "Bring photo identification, your insurance card, a list of current "
            "medications including doses, and any recent test results or referral "
            "letters. Arrive 15 minutes early to complete registration."
        ),
    },
    {
        "doc_id": "FAQ-003",
        "title": "How do I get my lab results?",
        "type": "faqs",
        "text": (
            "Most lab results are ready within 2 business days. Results are "
            "shared by phone or through the patient portal. If a result needs "
            "urgent follow-up, the clinic will call you the same day the result "
            "arrives."
        ),
    },
    {
        "doc_id": "FAQ-004",
        "title": "Do you offer COVID testing?",
        "type": "faqs",
        "text": (
            "COVID testing is available by appointment Monday to Friday. Rapid "
            "antigen test results are ready in 30 minutes and PCR results in 24 "
            "to 48 hours. Call ahead so staff can direct you to the testing entrance."
        ),
    },
    {
        "doc_id": "FAQ-005",
        "title": "How do I set up a telehealth visit?",
        "type": "faqs",
        "text": (
            "To set up a telehealth video visit, book by phone or through the "
            "portal and choose the video visit option. A text message with the "
            "video link is sent 30 minutes before the visit. Test your camera "
            "and microphone before the visit starts."
        ),
    },
    {
        "doc_id": "FAQ-006",
        "title": "When are flu shots available?",
        "type": "faqs",
        "text": (
            "Flu shots are available every weekday from September through March "
            "with no appointment needed. Weekend flu shot clinics are announced "
            "on the clinic notice board in October."
        ),
    },
    {
        "doc_id": "FAQ-007",
        "title": "What ages do you see for children?",
        "type": "faqs",
        "text": (
            "The clinic sees children from birth to age 17 for pediatric "
            "checkups, vaccinations, and minor illness. Teenagers aged 16 and 17 "
            "may attend alone with written parental consent."
        ),
    },
    {
        "doc_id": "FAQ-008",
        "title": "Do you validate parking?",
        "type": "faqs",
        "text": (
            "Patient parking in the lot behind the clinic is free and does not "
            "need validation. Bring your parking ticket to the front desk only "
            "if you parked in the metered spaces on Willow Street."
        ),
    },
    {
        "doc_id": "FAQ-009",
        "title": "Can I request a specific doctor?",
        "type": "faqs",
        "text": (
            "Yes, you can request a specific doctor when booking, such as Dr. "
            "Patel, Dr. Chen, or Dr. Okafor. If your preferred doctor is not "
            "available, the front desk will offer the next available clinician."
        ),
    },
    {
        "doc_id": "FAQ-010",
        "title": "How do I give feedback or complain?",
        "type": "faqs",
        "text": (
            "Feedback and complaints can be given at the front desk, by phone, "
            "or by email to feedback@riversideclinic.example. The practice "
            "manager reviews all feedback within 5 business days and will "
            "contact you if you leave your details."
        ),
    },
    {
        "doc_id": "FAQ-011",
        "title": "Do you treat sprains and minor cuts?",
        "type": "faqs",
        "text": (
            "Yes, the clinic treats sprains, small cuts, and minor burns during "
            "opening hours. Walk-ins are accepted for minor injuries. For "
            "serious injuries or heavy bleeding, call emergency services."
        ),
    },
    {
        "doc_id": "FAQ-012",
        "title": "What insurance do you take?",
        "type": "faqs",
        "text": (
            "The clinic accepts Aetna, Blue Cross Blue Shield, Cigna, "
            "UnitedHealthcare, and Medicare. Medicaid is accepted for pediatric "
            "visits only. Always bring your insurance card so coverage can be verified."
        ),
    },
    {
        "doc_id": "FAQ-013",
        "title": "How long do prescription refills take?",
        "type": "faqs",
        "text": (
            "Prescription refill requests take 2 business days to process. "
            "Request refills through the patient portal or by phone. Controlled "
            "medications need an in-person visit."
        ),
    },
    {
        "doc_id": "FAQ-014",
        "title": "Can I get an interpreter?",
        "type": "faqs",
        "text": (
            "Free interpreters are available for Spanish, Mandarin, and Arabic. "
            "Ask when booking, at least 48 hours before the visit, so the clinic "
            "can arrange one."
        ),
    },
    {
        "doc_id": "FAQ-015",
        "title": "What happens if I arrive late?",
        "type": "faqs",
        "text": (
            "If you arrive more than 15 minutes late, you may need to reschedule "
            "depending on the clinician's schedule. Call ahead if you are running "
            "late so the front desk can advise you."
        ),
    },
    {
        "doc_id": "FAQ-016",
        "title": "Is the clinic open on Sundays?",
        "type": "faqs",
        "text": (
            "No, the clinic is closed on Sundays. The after-hours nurse advice "
            "line at 555-014-2299 is available on Sundays, and the clinic "
            "reopens on Monday at 8am."
        ),
    },
]

APPOINTMENTS = [
    {
        "appointment_id": "APT-1001",
        "patient": "Jordan Ellis",
        "date": "2026-12-03",
        "time": "09:30",
        "service": "Annual physical exam",
        "doctor": "Dr. Patel",
    },
    {
        "appointment_id": "APT-1002",
        "patient": "Sam Rivera",
        "date": "2026-12-03",
        "time": "11:00",
        "service": "Diabetes management",
        "doctor": "Dr. Patel",
    },
    {
        "appointment_id": "APT-1003",
        "patient": "Alex Morgan",
        "date": "2026-12-04",
        "time": "14:00",
        "service": "Sports physical",
        "doctor": "Dr. Chen",
    },
    {
        "appointment_id": "APT-1004",
        "patient": "Taylor Brooks",
        "date": "2026-12-04",
        "time": "10:15",
        "service": "Pediatric checkup",
        "doctor": "Dr. Okafor",
    },
    {
        "appointment_id": "APT-1005",
        "patient": "Jamie Lee",
        "date": "2026-12-05",
        "time": "08:45",
        "service": "Blood pressure screening",
        "doctor": "Nurse Rivera",
    },
    {
        "appointment_id": "APT-1006",
        "patient": "Casey Nguyen",
        "date": "2026-12-05",
        "time": "13:30",
        "service": "Telehealth video visit",
        "doctor": "Dr. Chen",
    },
    {
        "appointment_id": "APT-1007",
        "patient": "Robin Patel",
        "date": "2026-12-07",
        "time": "09:00",
        "service": "Women's health services",
        "doctor": "Dr. Chen",
    },
    {
        "appointment_id": "APT-1008",
        "patient": "Drew Carter",
        "date": "2026-12-07",
        "time": "15:45",
        "service": "Laboratory blood work",
        "doctor": "Nurse Alvarez",
    },
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "docs.json").write_text(json.dumps(DOCS, indent=2), encoding="utf-8")
    (OUT / "appointments.json").write_text(
        json.dumps(APPOINTMENTS, indent=2), encoding="utf-8"
    )
    print(f"Wrote {len(DOCS)} docs and {len(APPOINTMENTS)} appointments to {OUT}")


if __name__ == "__main__":
    main()
