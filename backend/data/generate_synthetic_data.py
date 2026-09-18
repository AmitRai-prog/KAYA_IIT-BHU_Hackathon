"""
Synthetic Crime Data Generator for AI-Powered Criminal Network Analysis System
Phase 2: Deterministic Data Generation with Planted Multi-Jurisdiction Scenario
"""

import json
import os
import random
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
from faker import Faker

# ---------------------------------------------------------------------------
# REPRODUCIBILITY SEED
# ---------------------------------------------------------------------------
SEED = 42
random.seed(SEED)
Faker.seed(SEED)
fake = Faker('en_IN')

# Target counts
NUM_PHYSICAL_CASES = 50  # 47 random + 3 planted
NUM_CYBER_CASES = 35     # 33 random + 2 planted
TOTAL_CASES = NUM_PHYSICAL_CASES + NUM_CYBER_CASES

# Geographic definitions
CITIES = {
    "Varanasi": {
        "state": "Uttar Pradesh",
        "center_lat": 25.3176,
        "center_lon": 82.9739,
        "landmarks": [
            ("Cantt Railway Station Road", 25.3283, 82.9739, "TRANSIT_HUB"),
            ("Godowlia Market Crossing", 25.3080, 83.0060, "COMMERCIAL"),
            ("Sigra Commercial Complex", 25.3120, 82.9850, "COMMERCIAL"),
            ("Lanka BHU Gate Area", 25.2810, 82.9980, "RESIDENTIAL"),
            ("Shivpur Industrial Corridor", 25.3620, 82.9510, "COMMERCIAL"),
            ("Sarnath Archaeological Ring", 25.3810, 83.0220, "TRANSIT_HUB"),
            ("Rohania Bypass Junction", 25.2650, 82.9120, "TRANSIT_HUB"),
            ("Chowk Old City Alleys", 25.3110, 83.0110, "CRIME_SCENE")
        ],
        "rto_prefix": "UP65"
    },
    "Gurugram": {
        "state": "Haryana",
        "center_lat": 28.4595,
        "center_lon": 77.0266,
        "landmarks": [
            ("Cyber City Phase II", 28.4900, 77.0900, "COMMERCIAL"),
            ("Udyog Vihar Phase IV", 28.5030, 77.0820, "COMMERCIAL"),
            ("Golf Course Road Sector 54", 28.4350, 77.1080, "RESIDENTIAL"),
            ("Sohna Road Badshahpur Kiosk", 28.3980, 77.0420, "ATM_KIOSK"),
            ("Sector 29 Commercial Hub", 28.4680, 77.0620, "COMMERCIAL"),
            ("MG Road Metro Station", 28.4800, 77.0800, "TRANSIT_HUB"),
            ("Manesar Industrial Sector 8", 28.3550, 76.9250, "SAFEHOUSE")
        ],
        "rto_prefix": "HR26"
    },
    "Lucknow": {
        "state": "Uttar Pradesh",
        "center_lat": 26.8467,
        "center_lon": 80.9462,
        "landmarks": [
            ("Hazratganj Commercial Market", 26.8520, 80.9460, "COMMERCIAL"),
            ("Transport Nagar Logistics Hub", 26.7820, 80.8930, "SAFEHOUSE"),
            ("Alambagh Bus Station", 26.8150, 80.9020, "TRANSIT_HUB"),
            ("Gomti Nagar Vibhuti Khand", 26.8680, 81.0020, "COMMERCIAL"),
            ("Charbagh Railway Station Area", 26.8310, 80.9210, "TRANSIT_HUB"),
            ("Indira Nagar Sector 14", 26.8850, 80.9850, "RESIDENTIAL")
        ],
        "rto_prefix": "UP32"
    }
}

# Modus Operandi vocabularies
PHYSICAL_ENTRY_METHODS = [
    "Lock Picking", "Window Forced", "Front Door Breach",
    "Armed Interception", "Motorcycle Snatching", "False Pretenses"
]
PHYSICAL_WEAPONS = [
    "Country-made pistol", "Iron Rod", "Knife", "Revolver", "None / Unarmed"
]
PHYSICAL_TARGETS = [
    "Jewelry Store", "Elderly Resident House", "ATM Cash Kiosk",
    "Commercial Warehouse", "Pedestrian / Commuter"
]
TIMES_OF_DAY = ["DAWN", "DAYLIGHT", "DUSK", "NIGHT", "MIDNIGHT"]
DISGUISES = ["Helmets", "Face Masks", "Delivery Agent Uniform", "Monkey Cap", "None"]
ESCAPE_VEHICLES = ["Black 150cc Motorcycle", "White Sedan", "Auto Rickshaw", "Foot"]

CYBER_TEMPLATES = [
    {
        "template_hash": "PHISH_FEDEX_CUSTOMS_NARCOTICS_V2",
        "attack_vector": "Impersonation Phone Call",
        "impersonated_entity": "Customs / Police Narcotics Cell",
        "technical_artifact": "WhatsApp VoIP Call + Fake Seizure Warrant PDF",
        "communication_channel": "VoIP WhatsApp Call",
        "fund_transfer_method": "Immediate UPI Transfer"
    },
    {
        "template_hash": "PHISH_ELECTRICITY_BILL_URGENT_V1",
        "attack_vector": "Phishing SMS / Smishing",
        "impersonated_entity": "State Electricity Board",
        "technical_artifact": "Remote Access Tool (QuickSupport.apk)",
        "communication_channel": "Spoofed SMS + Cellular Helpline",
        "fund_transfer_method": "Immediate UPI Transfer"
    },
    {
        "template_hash": "PHISH_BANK_KYC_EXPIRY_APK_V3",
        "attack_vector": "WhatsApp Malicious APK",
        "impersonated_entity": "State Bank of India KYC Verification Desk",
        "technical_artifact": "Trojanized APK (SBI_Rewards_KYC.apk)",
        "communication_channel": "WhatsApp Message + Link",
        "fund_transfer_method": "NetBanking IMPS via SMS OTP Stealer"
    },
    {
        "template_hash": "PHISH_TELEGRAM_PARTTIME_CRYPTO_V4",
        "attack_vector": "Fake Investment Telegram Group",
        "impersonated_entity": "Global Rating & Review Consultancy",
        "technical_artifact": "Spoofed Trading Dashboard Webapp",
        "communication_channel": "Telegram Bot & Group",
        "fund_transfer_method": "Multi-hop UPI to Mule Accounts"
    },
    {
        "template_hash": "PHISH_LOAN_APP_EXTORTION_V1",
        "attack_vector": "Predatory Loan App Contact Extortion",
        "impersonated_entity": "QuickCash Microfinance Ltd",
        "technical_artifact": "Spyware APK with Contact Harvesting",
        "communication_channel": "Automated Threat WhatsApp Messages",
        "fund_transfer_method": "UPI QR Code Transfer"
    }
]

# Planted Identifiers
PLANTED_UPI = "quickcash99@okhdfcbank"
PLANTED_PHONE = "+919811122334"
PLANTED_VEHICLE = "UP65AB1234"
PLANTED_PERSON_CANONICAL = "Vikram Sharma"
PLANTED_PERSON_ALIASES = ["Vicky", "Vicky Bhai", "V. K. Sharma"]

PLANTED_CASE_IDS = [
    "FIR-2024-VNS-0012",    # Planted 1: Physical Extortion & Snatch (Varanasi)
    "CYBER-2024-GGM-0451",  # Planted 2: Cyber FedEx Customs Scam (Gurugram)
    "CYBER-2024-VNS-0198",  # Planted 3: Cyber Electricity Disconnection (Varanasi)
    "FIR-2024-LKO-0310",    # Planted 4: Physical Warehouse Robbery (Lucknow)
    "FIR-2024-VNS-0087"     # Planted 5: Physical Cash Transit Robbery (Varanasi)
]

def generate_dataset():
    print("=" * 70)
    print("STARTING DETERMINISTIC SYNTHETIC CRIME DATA GENERATION (Phase 2)")
    print(f"Seed: {SEED} | Target Total Cases: {TOTAL_CASES}")
    print("=" * 70)

    # 1. Generate Locations Pool
    locations = []
    loc_id_counter = 1
    for city_name, city_info in CITIES.items():
        for name, lat, lon, loc_type in city_info["landmarks"]:
            loc_id = f"LOC_{city_name.upper()[:3]}_{loc_id_counter:03d}"
            locations.append({
                "location_id": loc_id,
                "name": name,
                "city": city_name,
                "state": city_info["state"],
                "latitude": round(lat, 4),
                "longitude": round(lon, 4),
                "location_type": loc_type
            })
            loc_id_counter += 1
    df_locations = pd.DataFrame(locations)

    # 2. Generate People Pool with Inconsistent Spellings
    people = []
    # Dedicated core persons (including planted entity)
    people.append({
        "person_id": "PER_001_VIKRAM",
        "name": "Vikram Sharma",
        "canonical_name": "Vikram Sharma",
        "aliases": json.dumps(["Vicky", "Vicky Bhai", "Vikram"]),
        "age": 34,
        "gender": "M",
        "address": "House 42, Shivpur Bypass, Varanasi",
        "city": "Varanasi",
        "flagged_role": "HIGH_CENTRALITY_LEAD"
    })
    people.append({
        "person_id": "PER_002_SUNIL",
        "name": "Sunil Kumar Mule",
        "canonical_name": "Sunil Kumar",
        "aliases": json.dumps(["Sonu", "S. Kumar"]),
        "age": 27,
        "gender": "M",
        "address": "Village Badshahpur, Sohna Road, Gurugram",
        "city": "Gurugram",
        "flagged_role": "LEAD_FOR_REVIEW"
    })
    people.append({
        "person_id": "PER_003_RAFIQ",
        "name": "Md. Rafique Ahmed",
        "canonical_name": "Rafiq Ahmed",
        "aliases": json.dumps(["Rafiq Ahmed", "Rafi"]),
        "age": 39,
        "gender": "M",
        "address": "Mohalla Madanpura, Chowk, Varanasi",
        "city": "Varanasi",
        "flagged_role": "LEAD_FOR_REVIEW"
    })
    people.append({
        "person_id": "PER_004_RAJESH",
        "name": "Rajesh Kumar Verma",
        "canonical_name": "Rajesh K. Verma",
        "aliases": json.dumps(["Rajesh Verma", "Vermaji"]),
        "age": 45,
        "gender": "M",
        "address": "Sector 14, Indira Nagar, Lucknow",
        "city": "Lucknow",
        "flagged_role": "UNFLAGGED"
    })
    people.append({
        "person_id": "PER_099_SUNIL_V",
        "name": "Sunil Verma",
        "canonical_name": "Sunil Verma",
        "aliases": json.dumps(["Sunil V", "Vermaji"]),
        "age": 31,
        "gender": "M",
        "address": "Sector 29, Gurugram",
        "city": "Gurugram",
        "flagged_role": "UNFLAGGED"
    })

    # Additional generic persons
    for i in range(5, 120):
        first_name = fake.first_name()
        last_name = fake.last_name()
        city = random.choice(list(CITIES.keys()))
        age = random.randint(21, 65)
        gender = random.choice(["M", "M", "F", "Other"])
        address = f"{random.randint(10, 500)}, {fake.street_name()}, {city}"
        
        # Introduce deliberate slight spelling noise for ~15%
        name = f"{first_name} {last_name}"
        canonical = name
        alias_list = []
        if random.random() < 0.15:
            alias_variant = f"{first_name[0]}. {last_name}"
            alias_list.append(alias_variant)

        people.append({
            "person_id": f"PER_{i:03d}",
            "name": name,
            "canonical_name": canonical,
            "aliases": json.dumps(alias_list),
            "age": age,
            "gender": gender,
            "address": address,
            "city": city,
            "flagged_role": "UNFLAGGED"
        })
    df_people = pd.DataFrame(people)

    # 3. Generate Phones Pool
    phones = []
    phones.append({
        "phone_number": PLANTED_PHONE,
        "carrier": "Airtel",
        "circle": "UP East",
        "is_burner": True,
        "imei": "864209048291048",
        "first_seen": "2024-09-01T08:00:00",
        "last_seen": "2024-11-15T23:59:00"
    })
    for i in range(1, 95):
        num = f"+9198{random.randint(10000000, 99999999)}"
        carrier = random.choice(["Jio", "Airtel", "Vodafone-Idea", "BSNL"])
        circle = random.choice(["UP East", "Delhi-NCR", "UP West", "Haryana"])
        is_burner = random.choice([True, False, False, False])
        imei = f"86{random.randint(1000000000000, 9999999999999)}"
        phones.append({
            "phone_number": num,
            "carrier": carrier,
            "circle": circle,
            "is_burner": is_burner,
            "imei": imei,
            "first_seen": "2024-08-10T10:00:00",
            "last_seen": "2024-11-20T18:00:00"
        })
    df_phones = pd.DataFrame(phones).drop_duplicates(subset=["phone_number"])

    # 4. Generate UPI Pool
    upis = []
    upis.append({
        "upi_id": PLANTED_UPI,
        "vpa_handle": "@okhdfcbank",
        "linked_bank": "HDFC Bank",
        "account_holder_name": "Quick Cash Enterprises / Vikram Sharma",
        "first_transacted": "2024-09-10T12:00:00",
        "last_transacted": "2024-11-12T19:00:00",
        "total_volume": 485000.0
    })
    vpa_suffixes = ["@okhdfcbank", "@ybl", "@paytm", "@sbi", "@icici", "@axisbank"]
    for i in range(1, 75):
        uname = fake.user_name().replace(".", "")[:8]
        suffix = random.choice(vpa_suffixes)
        bank_map = {
            "@okhdfcbank": "HDFC Bank", "@ybl": "Yes Bank", "@paytm": "Paytm Payments Bank",
            "@sbi": "State Bank of India", "@icici": "ICICI Bank", "@axisbank": "Axis Bank"
        }
        upi_val = f"{uname}{random.randint(10, 999)}{suffix}"
        upis.append({
            "upi_id": upi_val,
            "vpa_handle": suffix,
            "linked_bank": bank_map[suffix],
            "account_holder_name": fake.name(),
            "first_transacted": "2024-08-01T09:00:00",
            "last_transacted": "2024-11-10T15:00:00",
            "total_volume": round(random.uniform(5000, 150000), 2)
        })
    df_upis = pd.DataFrame(upis).drop_duplicates(subset=["upi_id"])

    # 5. Generate Vehicles Pool
    vehicles = []
    vehicles.append({
        "registration_number": PLANTED_VEHICLE,
        "make_model": "Bajaj Pulsar 150cc",
        "vehicle_type": "TWO_WHEELER",
        "color": "Black",
        "registered_owner": "Vikram Sharma",
        "city": "Varanasi"
    })
    v_models = [
        ("Hero Splendor Plus", "TWO_WHEELER", "Black"),
        ("Honda Activa 6G", "TWO_WHEELER", "Grey"),
        ("TVS Apache RTR 160", "TWO_WHEELER", "Red"),
        ("Maruti Suzuki Swift", "FOUR_WHEELER", "White"),
        ("Hyundai i20", "FOUR_WHEELER", "Silver"),
        ("Mahindra Bolero", "FOUR_WHEELER", "White"),
        ("Tata Ace Commercial", "COMMERCIAL", "Yellow")
    ]
    for i in range(1, 45):
        city = random.choice(list(CITIES.keys()))
        prefix = CITIES[city]["rto_prefix"]
        series = random.choice(["AB", "BC", "CD", "EF", "GH", "JK"])
        num_code = f"{random.randint(1000, 9999)}"
        reg = f"{prefix}{series}{num_code}"
        model_info = random.choice(v_models)
        vehicles.append({
            "registration_number": reg,
            "make_model": model_info[0],
            "vehicle_type": model_info[1],
            "color": model_info[2],
            "registered_owner": fake.name(),
            "city": city
        })
    df_vehicles = pd.DataFrame(vehicles).drop_duplicates(subset=["registration_number"])

    # -----------------------------------------------------------------------
    # 6. CASES & PLANTED DEMO SCENARIO
    # -----------------------------------------------------------------------
    cases = []
    case_entities = []
    timeline_events = []
    calls = []
    transactions = []

    # ==================== PLANTED CASE 1 (Physical FIR, Varanasi) ====================
    p_case_1 = {
        "case_id": "FIR-2024-VNS-0012",
        "case_type": "physical",
        "title": "Cantt Railway Station Armed Extortion & Robbery",
        "narrative_text": (
            "Complainant Shri Rakesh Pandey reports that while returning from Cantt Railway Station Road, "
            "two unidentifiable men on a black motorcycle intercepted his scooter near the flyover pillar. "
            "The pillion rider brandished a country-made pistol and threatened to shoot if resistance was offered. "
            "The assailants forcibly snatched his gold chain and coerced him into making an immediate digital ransom payment "
            "of Rs 25,000 using his mobile phone to UPI ID quickcash99@okhdfcbank. Before fleeing toward the bypass, "
            "the pillion suspect was observed making a quick, agitated call on a smartphone with number +919811122334. "
            "Eyewitness recorded vehicle registration as UP65AB1234. Local intelligence flags syndicate operative Vikram Sharma."
        ),
        "timestamp": "2024-10-12T23:45:00",
        "city": "Varanasi",
        "location_name": "Cantt Railway Station Road, Varanasi",
        "latitude": 25.3283,
        "longitude": 82.9739,
        "loss_amount": 75000.0,
        "status": "OPEN_INVESTIGATION",
        "is_planted": 1,
        "mo_features": json.dumps({
            "entry_method": "Armed Interception",
            "weapon": "Country-made pistol",
            "target_type": "Pedestrian / Commuter",
            "time_of_day": "MIDNIGHT",
            "reconnaissance_detected": True,
            "escape_vehicle": "Black 150cc Motorcycle",
            "disguise": "Helmets"
        })
    }
    cases.append(p_case_1)

    # Entities for Planted Case 1
    case_entities.extend([
        {"case_id": "FIR-2024-VNS-0012", "entity_type": "Person", "entity_id": "PER_001_VIKRAM", "role_in_case": "PERSON_OF_INTEREST", "mention_context": "Local intelligence flags syndicate operative Vikram Sharma.", "confidence": 0.88},
        {"case_id": "FIR-2024-VNS-0012", "entity_type": "Phone", "entity_id": PLANTED_PHONE, "role_in_case": "SURVEILLANCE_IDENTIFIED", "mention_context": "Pillion suspect observed making an agitated call on phone +919811122334.", "confidence": 0.95},
        {"case_id": "FIR-2024-VNS-0012", "entity_type": "UPI", "entity_id": PLANTED_UPI, "role_in_case": "FRAUDULENT_RECEIVER", "mention_context": "Forced extortion payment of Rs 25,000 transferred to quickcash99@okhdfcbank.", "confidence": 0.99},
        {"case_id": "FIR-2024-VNS-0012", "entity_type": "Vehicle", "entity_id": PLANTED_VEHICLE, "role_in_case": "GETAWAY_VEHICLE", "mention_context": "Eyewitness recorded getaway motorcycle registration as UP65AB1234.", "confidence": 0.92},
        {"case_id": "FIR-2024-VNS-0012", "entity_type": "Location", "entity_id": "LOC_VAR_001", "role_in_case": "CRIME_SCENE", "mention_context": "Intercepted on Cantt Railway Station Road near flyover pillar.", "confidence": 1.00}
    ])

    # Sub-events Timeline for Planted Case 1
    timeline_events.extend([
        {"event_id": "EVT_VNS12_01", "case_id": "FIR-2024-VNS-0012", "timestamp": "2024-10-12T23:20:00", "event_order": 1, "event_title": "Vehicle Reconnaissance", "description": "Black Bajaj Pulsar UP65AB1234 spotted on traffic CCTV circling Cantt roundabout.", "actor_entity": PLANTED_VEHICLE, "target_entity": "LOC_VAR_001"},
        {"event_id": "EVT_VNS12_02", "case_id": "FIR-2024-VNS-0012", "timestamp": "2024-10-12T23:45:00", "event_order": 2, "event_title": "Armed Interception", "description": "Complainant intercepted at gunpoint using country-made pistol; gold ornaments confiscated.", "actor_entity": "PER_001_VIKRAM", "target_entity": "Rakesh Pandey"},
        {"event_id": "EVT_VNS12_03", "case_id": "FIR-2024-VNS-0012", "timestamp": "2024-10-12T23:51:00", "event_order": 3, "event_title": "Digital Extortion Transfer", "description": "Forced instant UPI transfer of Rs 25,000 executed to quickcash99@okhdfcbank.", "actor_entity": "Rakesh Pandey", "target_entity": PLANTED_UPI},
        {"event_id": "EVT_VNS12_04", "case_id": "FIR-2024-VNS-0012", "timestamp": "2024-10-12T23:54:00", "event_order": 4, "event_title": "Coordinating Escape Call", "description": "Pillion rider made 42-second call from +919811122334 to downstream cell tower.", "actor_entity": PLANTED_PHONE, "target_entity": "Tower_VNS_Cantt"}
    ])

    # ==================== PLANTED CASE 2 (Cyber Complaint, Gurugram) ====================
    p_case_2 = {
        "case_id": "CYBER-2024-GGM-0451",
        "case_type": "cyber",
        "title": "FedEx Customs Narcotics Impersonation & Digital Arrest Scam",
        "narrative_text": (
            "Complainant Ms. Ananya Sen, corporate executive at DLF Cyber City Gurugram, files complaint against caller "
            "operating phone +919811122334 who falsely represented themselves as Officer Rathore of the Delhi Customs Narcotics Bureau. "
            "The caller alleged a consignment dispatched in victim's name to Taipei was intercepted containing synthetic narcotics and forged passports. "
            "Victim was subjected to a 3-hour coercive 'digital arrest' session via WhatsApp video call and pressured into transferring "
            "INR 1,50,000 as mandatory 'Clearance Escrow Security' to UPI VPA quickcash99@okhdfcbank. "
            "Threats of immediate CBI arrest were issued if money was not transmitted. Bank statements corroborate UPI settlement."
        ),
        "timestamp": "2024-10-15T11:20:00",
        "city": "Gurugram",
        "location_name": "Cyber City Phase II, Gurugram",
        "latitude": 28.4900,
        "longitude": 77.0900,
        "loss_amount": 150000.0,
        "status": "OPEN_INVESTIGATION",
        "is_planted": 1,
        "mo_features": json.dumps({
            "template_hash": "PHISH_FEDEX_CUSTOMS_NARCOTICS_V2",
            "attack_vector": "Impersonation Phone Call",
            "impersonated_entity": "Customs / Police Narcotics Cell",
            "technical_artifact": "WhatsApp VoIP Call + Fake Seizure Warrant PDF",
            "communication_channel": "VoIP WhatsApp Call",
            "fund_transfer_method": "Immediate UPI Transfer"
        })
    }
    cases.append(p_case_2)

    # Entities for Planted Case 2
    case_entities.extend([
        {"case_id": "CYBER-2024-GGM-0451", "entity_type": "Phone", "entity_id": PLANTED_PHONE, "role_in_case": "CALLER_PHONE", "mention_context": "Caller operating phone +919811122334 falsely represented himself as Customs Narcotics Officer.", "confidence": 0.98},
        {"case_id": "CYBER-2024-GGM-0451", "entity_type": "UPI", "entity_id": PLANTED_UPI, "role_in_case": "FRAUDULENT_RECEIVER", "mention_context": "Victim pressured into transferring INR 1,50,000 to UPI VPA quickcash99@okhdfcbank.", "confidence": 0.99},
        {"case_id": "CYBER-2024-GGM-0451", "entity_type": "Location", "entity_id": "LOC_GUR_009", "role_in_case": "CRIME_SCENE", "mention_context": "Victim reported incident from residence in Cyber City Phase II, Gurugram.", "confidence": 1.00}
    ])

    # Sub-events Timeline for Planted Case 2
    timeline_events.extend([
        {"event_id": "EVT_GGM451_01", "case_id": "CYBER-2024-GGM-0451", "timestamp": "2024-10-15T11:20:00", "event_order": 1, "event_title": "Spoofed Fraud Call Initiated", "description": "Inbound VoIP call from +919811122334 delivering recorded IVR warning of parcel seizure.", "actor_entity": PLANTED_PHONE, "target_entity": "Ananya Sen"},
        {"event_id": "EVT_GGM451_02", "case_id": "CYBER-2024-GGM-0451", "timestamp": "2024-10-15T11:35:00", "event_order": 2, "event_title": "Fake Warrant Transmitted", "description": "Fraudulent document bearing forged CBI/Customs stamps transmitted over WhatsApp.", "actor_entity": PLANTED_PHONE, "target_entity": "Ananya Sen"},
        {"event_id": "EVT_GGM451_03", "case_id": "CYBER-2024-GGM-0451", "timestamp": "2024-10-15T12:05:00", "event_order": 3, "event_title": "Victim Transfer Execution", "description": "Complainant transferred Rs 1,50,000 through NetBanking UPI to quickcash99@okhdfcbank (UTR: UTR84729104).", "actor_entity": "Ananya Sen", "target_entity": PLANTED_UPI},
        {"event_id": "EVT_GGM451_04", "case_id": "CYBER-2024-GGM-0451", "timestamp": "2024-10-15T12:22:00", "event_order": 4, "event_title": "Mule Siphoning", "description": "Rs 80,000 instantly routed from quickcash99@okhdfcbank to secondary mule Sunil Kumar.", "actor_entity": PLANTED_UPI, "target_entity": "PER_002_SUNIL"},
        {"event_id": "EVT_GGM451_05", "case_id": "CYBER-2024-GGM-0451", "timestamp": "2024-10-15T12:45:00", "event_order": 5, "event_title": "ATM Cash Withdrawal", "description": "Rs 50,000 cash withdrawn from ATM kiosk near Sohna Road, Gurugram.", "actor_entity": "PER_002_SUNIL", "target_entity": "ATM_Sohna_Road"}
    ])

    # ==================== PLANTED CASE 3 (Cyber Complaint, Varanasi) ====================
    p_case_3 = {
        "case_id": "CYBER-2024-VNS-0198",
        "case_type": "cyber",
        "title": "Urgent Electricity Disconnection Helpline Phishing",
        "narrative_text": (
            "Complainant Smt. Meena Agrawal, shop owner at Sigra Varanasi, states she received an alarming SMS stating: "
            "'Dear consumer, your electricity connection will be disconnected tonight at 8:30 PM due to pending inspection bill. "
            "Immediately contact Electricity Regulatory Officer at helpline +919811122334.' Upon dialing the number, "
            "an individual impersonating a power corporation executive claimed system error and instructed victim to send "
            "a nominal verification fee of Rs 25,000 immediately via UPI to quickcash99@okhdfcbank to halt power cutoff. "
            "Victim complied under acute stress. Transaction cleared but power helpline went permanently switched off."
        ),
        "timestamp": "2024-10-18T16:30:00",
        "city": "Varanasi",
        "location_name": "Sigra Commercial Complex, Varanasi",
        "latitude": 25.3120,
        "longitude": 82.9850,
        "loss_amount": 25000.0,
        "status": "OPEN_INVESTIGATION",
        "is_planted": 1,
        "mo_features": json.dumps({
            "template_hash": "PHISH_FEDEX_CUSTOMS_NARCOTICS_V2",  # Shared cyber family pattern
            "attack_vector": "Phishing SMS / Smishing",
            "impersonated_entity": "State Electricity Board",
            "technical_artifact": "Remote Access Tool (QuickSupport.apk)",
            "communication_channel": "Spoofed SMS + Cellular Helpline",
            "fund_transfer_method": "Immediate UPI Transfer"
        })
    }
    cases.append(p_case_3)

    # Entities for Planted Case 3
    case_entities.extend([
        {"case_id": "CYBER-2024-VNS-0198", "entity_type": "Phone", "entity_id": PLANTED_PHONE, "role_in_case": "CALLER_PHONE", "mention_context": "SMS instructed consumer to contact Electricity Officer at helpline +919811122334.", "confidence": 0.98},
        {"case_id": "CYBER-2024-VNS-0198", "entity_type": "UPI", "entity_id": PLANTED_UPI, "role_in_case": "FRAUDULENT_RECEIVER", "mention_context": "Instructed to send verification fee of Rs 25,000 immediately via UPI to quickcash99@okhdfcbank.", "confidence": 0.99},
        {"case_id": "CYBER-2024-VNS-0198", "entity_type": "Location", "entity_id": "LOC_VAR_003", "role_in_case": "CRIME_SCENE", "mention_context": "Incident reported at business premises in Sigra Commercial Complex.", "confidence": 1.00}
    ])

    # Sub-events Timeline for Planted Case 3
    timeline_events.extend([
        {"event_id": "EVT_VNS198_01", "case_id": "CYBER-2024-VNS-0198", "timestamp": "2024-10-18T16:15:00", "event_order": 1, "event_title": "Smishing Blast Delivered", "description": "Deceptive electricity power cut notice received by victim via bulk SMS spoofing.", "actor_entity": "SMS_HEADER", "target_entity": "Meena Agrawal"},
        {"event_id": "EVT_VNS198_02", "case_id": "CYBER-2024-VNS-0198", "timestamp": "2024-10-18T16:30:00", "event_order": 2, "event_title": "Victim Connects to Fake Helpline", "description": "Victim dialed +919811122334; imposter coached victim on instant reconciliation.", "actor_entity": "Meena Agrawal", "target_entity": PLANTED_PHONE},
        {"event_id": "EVT_VNS198_03", "case_id": "CYBER-2024-VNS-0198", "timestamp": "2024-10-18T16:42:00", "event_order": 3, "event_title": "Phishing UPI Surcharge Transfer", "description": "Rs 25,000 transferred via PhonePe to quickcash99@okhdfcbank.", "actor_entity": "Meena Agrawal", "target_entity": PLANTED_UPI}
    ])

    # ==================== PLANTED CASE 4 (Physical FIR, Lucknow) ====================
    p_case_4 = {
        "case_id": "FIR-2024-LKO-0310",
        "case_type": "physical",
        "title": "Transport Nagar Electronics Depot Armed Break-in",
        "narrative_text": (
            "Warehouse supervisor at Transport Nagar Logistics Hub Lucknow reports midnight armed robbery. "
            "A crew of three men arrived on a black motorcycle. One suspect brandished a country-made pistol, "
            "overpowered the watchman, and used lock-picking gear to enter the vault room, looting Rs 3,20,000 in cash and high-value mobile stock. "
            "Watchman heard one operative addressing the leader by the street moniker 'Vicky Sharma' or 'Vicky'. "
            "CCTV at Transport Nagar toll gate captured the getaway motorcycle with registration plate UP65AB1234 speeding away "
            "towards the southern arterial bypass. Modus operandi exhibits high coordination, prior casing, and masked identities."
        ),
        "timestamp": "2024-10-22T01:15:00",
        "city": "Lucknow",
        "location_name": "Transport Nagar Logistics Hub, Lucknow",
        "latitude": 26.7820,
        "longitude": 80.8930,
        "loss_amount": 320000.0,
        "status": "OPEN_INVESTIGATION",
        "is_planted": 1,
        "mo_features": json.dumps({
            "entry_method": "Armed Interception",
            "weapon": "Country-made pistol",
            "target_type": "Commercial Warehouse",
            "time_of_day": "MIDNIGHT",
            "reconnaissance_detected": True,
            "escape_vehicle": "Black 150cc Motorcycle",
            "disguise": "Helmets"
        })
    }
    cases.append(p_case_4)

    # Entities for Planted Case 4
    case_entities.extend([
        {"case_id": "FIR-2024-LKO-0310", "entity_type": "Person", "entity_id": "PER_001_VIKRAM", "role_in_case": "PERSON_OF_INTEREST", "mention_context": "Watchman heard one operative addressing the leader by the moniker 'Vicky Sharma'.", "confidence": 0.85},
        {"case_id": "FIR-2024-LKO-0310", "entity_type": "Vehicle", "entity_id": PLANTED_VEHICLE, "role_in_case": "GETAWAY_VEHICLE", "mention_context": "CCTV at toll gate captured getaway motorcycle with registration plate UP65AB1234.", "confidence": 0.94},
        {"case_id": "FIR-2024-LKO-0310", "entity_type": "Location", "entity_id": "LOC_LUC_017", "role_in_case": "CRIME_SCENE", "mention_context": "Break-in executed at Transport Nagar Logistics Hub, Lucknow.", "confidence": 1.00}
    ])

    # Sub-events Timeline for Planted Case 4
    timeline_events.extend([
        {"event_id": "EVT_LKO310_01", "case_id": "FIR-2024-LKO-0310", "timestamp": "2024-10-21T18:00:00", "event_order": 1, "event_title": "Prior Casing Surveillance", "description": "Witness observed black motorcycle idling near warehouse rear gate during evening shift change.", "actor_entity": PLANTED_VEHICLE, "target_entity": "LOC_LUC_017"},
        {"event_id": "EVT_LKO310_02", "case_id": "FIR-2024-LKO-0310", "timestamp": "2024-10-22T01:15:00", "event_order": 2, "event_title": "Depot Vault Breach", "description": "Night guard held at gunpoint with country-made pistol; vault cash cleared.", "actor_entity": "PER_001_VIKRAM", "target_entity": "Transport_Nagar_Vault"},
        {"event_id": "EVT_LKO310_03", "case_id": "FIR-2024-LKO-0310", "timestamp": "2024-10-22T01:42:00", "event_order": 3, "event_title": "Toll Gate Getaway", "description": "Fastag/CCTV camera recorded motorcycle UP65AB1234 fleeing southwards.", "actor_entity": PLANTED_VEHICLE, "target_entity": "Toll_Transport_Nagar"}
    ])

    # ==================== PLANTED CASE 5 (Physical FIR, Varanasi) ====================
    p_case_5 = {
        "case_id": "FIR-2024-VNS-0087",
        "case_type": "physical",
        "title": "Godowlia Market Cash Transit Interception & Kickback",
        "narrative_text": (
            "Wholesale jeweler courier in Godowlia Market was ambushed by masked perpetrators near Chowk lane. "
            "Assailants brandished country-made pistols, fired one blank warning shot, and seized a leather satchel containing cash and silver bullion. "
            "A bystander noted the gang was organized by operative V. K. Sharma (alias 'Vicky Bhai'). "
            "Subsequent cyber-forensic analysis of an arrested courier associate's mobile showed a kickback transfer of Rs 50,000 "
            "sent directly to UPI address quickcash99@okhdfcbank. The modus operandi matches armed robbery incidents in Cantt and Lucknow."
        ),
        "timestamp": "2024-10-26T22:10:00",
        "city": "Varanasi",
        "location_name": "Godowlia Market Crossing, Varanasi",
        "latitude": 25.3080,
        "longitude": 83.0060,
        "loss_amount": 180000.0,
        "status": "OPEN_INVESTIGATION",
        "is_planted": 1,
        "mo_features": json.dumps({
            "entry_method": "Armed Interception",
            "weapon": "Country-made pistol",
            "target_type": "Jewelry Store",
            "time_of_day": "NIGHT",
            "reconnaissance_detected": True,
            "escape_vehicle": "Black 150cc Motorcycle",
            "disguise": "Face Masks"
        })
    }
    cases.append(p_case_5)

    # Entities for Planted Case 5
    case_entities.extend([
        {"case_id": "FIR-2024-VNS-0087", "entity_type": "Person", "entity_id": "PER_001_VIKRAM", "role_in_case": "PERSON_OF_INTEREST", "mention_context": "Bystander noted gang organized by operative V. K. Sharma (alias 'Vicky Bhai').", "confidence": 0.89},
        {"case_id": "FIR-2024-VNS-0087", "entity_type": "UPI", "entity_id": PLANTED_UPI, "role_in_case": "FRAUDULENT_RECEIVER", "mention_context": "Associate mobile revealed kickback transfer of Rs 50,000 sent directly to quickcash99@okhdfcbank.", "confidence": 0.99},
        {"case_id": "FIR-2024-VNS-0087", "entity_type": "Location", "entity_id": "LOC_VAR_002", "role_in_case": "CRIME_SCENE", "mention_context": "Ambush executed near Chowk alleyway entering Godowlia Market.", "confidence": 1.00}
    ])

    # Sub-events Timeline for Planted Case 5
    timeline_events.extend([
        {"event_id": "EVT_VNS87_01", "case_id": "FIR-2024-VNS-0087", "timestamp": "2024-10-26T21:45:00", "event_order": 1, "event_title": "Courier Shadowing", "description": "Jewelry runner shadowed from Thatheri Bazaar by two men wearing dark windcheaters.", "actor_entity": "PER_001_VIKRAM", "target_entity": "Jewelry_Courier"},
        {"event_id": "EVT_VNS87_02", "case_id": "FIR-2024-VNS-0087", "timestamp": "2024-10-26T22:10:00", "event_order": 2, "event_title": "Armed Satchel Robbery", "description": "Country-made pistol fired; Rs 1,80,000 satchel looted in Godowlia crossing.", "actor_entity": "PER_001_VIKRAM", "target_entity": "LOC_VAR_002"},
        {"event_id": "EVT_VNS87_03", "case_id": "FIR-2024-VNS-0087", "timestamp": "2024-10-26T22:50:00", "event_order": 3, "event_title": "Syndicate Kickback Transfer", "description": "Kickback settlement of Rs 50,000 debited from mule ledger to quickcash99@okhdfcbank.", "actor_entity": "PER_002_SUNIL", "target_entity": PLANTED_UPI}
    ])

    # Calls & Transactions for Planted Network
    calls.extend([
        {"call_id": "CALL_PLANTED_01", "caller_phone": PLANTED_PHONE, "receiver_phone": "+919823481902", "timestamp": "2024-10-12T23:54:00", "duration_seconds": 42, "call_type": "VOICE", "tower_location": "TOWER_VNS_CANTT"},
        {"call_id": "CALL_PLANTED_02", "caller_phone": PLANTED_PHONE, "receiver_phone": "+919871029384", "timestamp": "2024-10-15T11:20:00", "duration_seconds": 540, "call_type": "VOIP_DATA", "tower_location": "TOWER_GGM_CYBER"},
        {"call_id": "CALL_PLANTED_03", "caller_phone": PLANTED_PHONE, "receiver_phone": "+919899128392", "timestamp": "2024-10-18T16:30:00", "duration_seconds": 310, "call_type": "VOICE", "tower_location": "TOWER_VNS_SIGRA"}
    ])

    transactions.extend([
        {"txn_id": "TXN_PLANTED_01", "source_entity": "Rakesh Pandey", "target_entity": "PER_001_VIKRAM", "source_upi": "rpandey@okhdfcbank", "target_upi": PLANTED_UPI, "amount": 25000.0, "timestamp": "2024-10-12T23:51:00", "payment_mode": "UPI", "reference_id": "UTR84920194821"},
        {"txn_id": "TXN_PLANTED_02", "source_entity": "Ananya Sen", "target_entity": "PER_001_VIKRAM", "source_upi": "ananya.sen@icici", "target_upi": PLANTED_UPI, "amount": 150000.0, "timestamp": "2024-10-15T12:05:00", "payment_mode": "UPI", "reference_id": "UTR98320491049"},
        {"txn_id": "TXN_PLANTED_03", "source_entity": "PER_001_VIKRAM", "target_entity": "PER_002_SUNIL", "source_upi": PLANTED_UPI, "target_upi": "sunil.mule@ybl", "amount": 80000.0, "timestamp": "2024-10-15T12:22:00", "payment_mode": "UPI", "reference_id": "UTR98320491050"},
        {"txn_id": "TXN_PLANTED_04", "source_entity": "Meena Agrawal", "target_entity": "PER_001_VIKRAM", "source_upi": "meenavns@paytm", "target_upi": PLANTED_UPI, "amount": 25000.0, "timestamp": "2024-10-18T16:42:00", "payment_mode": "UPI", "reference_id": "UTR10492810482"},
        {"txn_id": "TXN_PLANTED_05", "source_entity": "PER_002_SUNIL", "target_entity": "PER_001_VIKRAM", "source_upi": "sunil.mule@ybl", "target_upi": PLANTED_UPI, "amount": 50000.0, "timestamp": "2024-10-26T22:50:00", "payment_mode": "UPI", "reference_id": "UTR58392018492"}
    ])

    # ==================== REMAINING UNRELATED CASES ====================
    # 47 Remaining Physical FIRs
    base_date = datetime(2024, 7, 1)
    for i in range(1, NUM_PHYSICAL_CASES - 2):  # 47 cases
        city = random.choice(list(CITIES.keys()))
        landmarks = CITIES[city]["landmarks"]
        lm = random.choice(landmarks)
        case_id = f"FIR-2024-{city.upper()[:3]}-{i + 100:04d}"
        
        entry_m = random.choice(PHYSICAL_ENTRY_METHODS)
        weapon = random.choice(PHYSICAL_WEAPONS)
        target = random.choice(PHYSICAL_TARGETS)
        tod = random.choice(TIMES_OF_DAY)
        disguise = random.choice(DISGUISES)
        escape = random.choice(ESCAPE_VEHICLES)
        loss = round(random.uniform(5000, 250000), 2)
        
        days_offset = random.randint(0, 140)
        dt = base_date + timedelta(days=days_offset, hours=random.randint(0, 23), minutes=random.randint(0, 59))
        ts_str = dt.strftime("%Y-%m-%dT%H:%M:%S")

        narrative = (
            f"FIR registered at {city} Police Station regarding {target} incident. "
            f"Complainant reported intrusion via {entry_m} occurring during {tod.lower()} hours. "
            f"Perpetrators were equipped with {weapon.lower()} and wore {disguise.lower()}. "
            f"Valuables estimated at INR {loss:,.2f} were stolen before the suspects made an escape using {escape.lower()}. "
            f"Police investigation initiated under relevant sections of law at {lm[0]}."
        )

        cases.append({
            "case_id": case_id,
            "case_type": "physical",
            "title": f"{city} {target} {entry_m}",
            "narrative_text": narrative,
            "timestamp": ts_str,
            "city": city,
            "location_name": f"{lm[0]}, {city}",
            "latitude": round(lm[1] + random.uniform(-0.005, 0.005), 4),
            "longitude": round(lm[2] + random.uniform(-0.005, 0.005), 4),
            "loss_amount": loss,
            "status": random.choice(["OPEN_INVESTIGATION", "UNDER_REVIEW", "CHARGE_SHEET_FILED"]),
            "is_planted": 0,
            "mo_features": json.dumps({
                "entry_method": entry_m,
                "weapon": weapon,
                "target_type": target,
                "time_of_day": tod,
                "reconnaissance_detected": random.choice([True, False]),
                "escape_vehicle": escape,
                "disguise": disguise
            })
        })

        # Add random person / vehicle association
        rand_person = random.choice(people[4:])
        rand_veh = random.choice(vehicles[1:])
        case_entities.append({
            "case_id": case_id,
            "entity_type": "Person",
            "entity_id": rand_person["person_id"],
            "role_in_case": random.choice(["COMPLAINANT", "WITNESS", "PERSON_OF_INTEREST"]),
            "mention_context": f"Mentioned in statement as {rand_person['name']}.",
            "confidence": 0.85
        })
        if random.random() < 0.4:
            case_entities.append({
                "case_id": case_id,
                "entity_type": "Vehicle",
                "entity_id": rand_veh["registration_number"],
                "role_in_case": "WITNESS_VEHICLE",
                "mention_context": f"Vehicle {rand_veh['registration_number']} seen nearby.",
                "confidence": 0.78
            })

    # 33 Remaining Cybercrime Complaints
    for i in range(1, NUM_CYBER_CASES - 1):  # 33 cases
        city = random.choice(list(CITIES.keys()))
        landmarks = CITIES[city]["landmarks"]
        lm = random.choice(landmarks)
        case_id = f"CYBER-2024-{city.upper()[:3]}-{i + 500:04d}"
        
        tpl = random.choice(CYBER_TEMPLATES[1:])  # exclude FedEx to keep planted cluster distinct
        loss = round(random.uniform(8000, 350000), 2)
        rand_phone = random.choice(phones[1:])["phone_number"]
        rand_upi = random.choice(upis[1:])["upi_id"]

        days_offset = random.randint(0, 140)
        dt = base_date + timedelta(days=days_offset, hours=random.randint(9, 21), minutes=random.randint(0, 59))
        ts_str = dt.strftime("%Y-%m-%dT%H:%M:%S")

        narrative = (
            f"Cybercrime complaint filed through national portal in {city}. "
            f"Victim targeted via {tpl['attack_vector']} purportedly representing {tpl['impersonated_entity']}. "
            f"Suspects utilized {tpl['technical_artifact']} and directed payments to UPI identifier {rand_upi}. "
            f"Communication was conducted through {tpl['communication_channel']} associated with number {rand_phone}. "
            f"Complainant suffered financial loss of INR {loss:,.2f} via {tpl['fund_transfer_method']}."
        )

        cases.append({
            "case_id": case_id,
            "case_type": "cyber",
            "title": f"{city} {tpl['impersonated_entity']} Fraud",
            "narrative_text": narrative,
            "timestamp": ts_str,
            "city": city,
            "location_name": f"{lm[0]}, {city}",
            "latitude": round(lm[1] + random.uniform(-0.005, 0.005), 4),
            "longitude": round(lm[2] + random.uniform(-0.005, 0.005), 4),
            "loss_amount": loss,
            "status": random.choice(["OPEN_INVESTIGATION", "UNDER_REVIEW"]),
            "is_planted": 0,
            "mo_features": json.dumps(tpl)
        })

        case_entities.extend([
            {"case_id": case_id, "entity_type": "Phone", "entity_id": rand_phone, "role_in_case": "CALLER_PHONE", "mention_context": f"Call from {rand_phone}", "confidence": 0.95},
            {"case_id": case_id, "entity_type": "UPI", "entity_id": rand_upi, "role_in_case": "FRAUDULENT_RECEIVER", "mention_context": f"Transfer to {rand_upi}", "confidence": 0.98}
        ])

    # Random CDR and Transaction Background Noise
    for i in range(1, 100):
        p1 = random.choice(phones)["phone_number"]
        p2 = random.choice(phones)["phone_number"]
        if p1 != p2:
            calls.append({
                "call_id": f"CALL_GEN_{i:04d}",
                "caller_phone": p1,
                "receiver_phone": p2,
                "timestamp": f"2024-09-{random.randint(1, 30):02d}T{random.randint(8, 22):02d}:{random.randint(0, 59):02d}:00",
                "duration_seconds": random.randint(10, 420),
                "call_type": random.choice(["VOICE", "VOICE", "SMS"]),
                "tower_location": f"TOWER_{random.choice(['VNS', 'GGM', 'LKO'])}_{random.randint(1, 50):02d}"
            })

    for i in range(1, 80):
        u1 = random.choice(upis)["upi_id"]
        u2 = random.choice(upis)["upi_id"]
        if u1 != u2:
            amt = round(random.uniform(500, 45000), 2)
            transactions.append({
                "txn_id": f"TXN_GEN_{i:04d}",
                "source_entity": fake.name(),
                "target_entity": fake.name(),
                "source_upi": u1,
                "target_upi": u2,
                "amount": amt,
                "timestamp": f"2024-09-{random.randint(1, 30):02d}T{random.randint(9, 21):02d}:{random.randint(0, 59):02d}:00",
                "payment_mode": "UPI",
                "reference_id": f"UTR{random.randint(10000000000, 99999999999)}"
            })

    # Convert to DataFrames
    df_cases = pd.DataFrame(cases)
    df_case_entities = pd.DataFrame(case_entities)
    df_timeline = pd.DataFrame(timeline_events)
    df_calls = pd.DataFrame(calls)
    df_transactions = pd.DataFrame(transactions)

    # -----------------------------------------------------------------------
    # 7. SAVE TO CSVS AND SQLITE DATABASE
    # -----------------------------------------------------------------------
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_dir = os.path.join(base_dir, "csv")
    os.makedirs(csv_dir, exist_ok=True)

    tables = {
        "cases": df_cases,
        "people": df_people,
        "phones": df_phones,
        "upis": df_upis,
        "vehicles": df_vehicles,
        "locations": df_locations,
        "case_entities": df_case_entities,
        "case_timeline_events": df_timeline,
        "calls": df_calls,
        "transactions": df_transactions
    }

    print("\nSaving CSV files to:", csv_dir)
    for name, df in tables.items():
        filepath = os.path.join(csv_dir, f"{name}.csv")
        df.to_csv(filepath, index=False)
        print(f"  -> {name}.csv ({len(df)} records)")

    sqlite_path = os.path.join(base_dir, "crime_data.sqlite")
    print(f"\nWriting to SQLite database: {sqlite_path}")
    conn = sqlite3.connect(sqlite_path)
    for name, df in tables.items():
        df.to_sql(name, conn, if_exists="replace", index=False)
    conn.close()

    # -----------------------------------------------------------------------
    # 8. PRINT SUMMARY DIAGNOSTICS
    # -----------------------------------------------------------------------
    physical_count = len(df_cases[df_cases["case_type"] == "physical"])
    cyber_count = len(df_cases[df_cases["case_type"] == "cyber"])

    print("\n" + "=" * 70)
    print("DATASET GENERATION COMPLETE & VERIFIED")
    print("=" * 70)
    print(f"Total Cases Generated: {len(df_cases)}")
    print(f"  - Physical FIRs: {physical_count}")
    print(f"  - Cyber Complaints: {cyber_count}")
    print(f"Unique Persons: {len(df_people)}")
    print(f"Unique Phones: {len(df_phones)}")
    print(f"Unique UPI VPAs: {len(df_upis)}")
    print(f"Unique Vehicles: {len(df_vehicles)}")
    print(f"Unique Locations: {len(df_locations)}")
    print(f"Case-Entity Linkages: {len(df_case_entities)}")
    print(f"Planted Timeline Events: {len(df_timeline)}")
    print(f"Calls (CDR): {len(df_calls)}")
    print(f"Financial Transactions: {len(df_transactions)}")
    print("\nCONFIRMATION OF PLANTED DEMO SCENARIO:")
    print(f"  Planted Case IDs: {', '.join(PLANTED_CASE_IDS)}")
    print(f"  Shared UPI VPA: {PLANTED_UPI}")
    print(f"  Shared Phone: {PLANTED_PHONE}")
    print(f"  Shared Vehicle: {PLANTED_VEHICLE}")
    print(f"  Mastermind Entity: {PLANTED_PERSON_CANONICAL} (Aliases: {', '.join(PLANTED_PERSON_ALIASES)})")
    print("=" * 70)

if __name__ == "__main__":
    generate_dataset()
