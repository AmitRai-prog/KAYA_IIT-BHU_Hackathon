# Knowledge Graph Data Schema

## 1. System Overview & Core Ethical Mandate

The AI-Powered Criminal Network Analysis System organizes multimodal, synthetic investigative data into a directed property graph in Neo4j. The graph links physical First Information Reports (FIRs), cybercrime complaints, telecommunication records (CDRs), banking transactions (UPI/IMPS), vehicle registries, and physical location visits.

> [!IMPORTANT]
> **Core Ethical Constraint (Non-Negotiable):**
> 1. The graph and all downstream algorithms **FLAG and SCORE leads for human investigator review**.
> 2. The graph **never states or implies guilt**, and **never auto-labels any entity as a "criminal"**.
> 3. Every node and relationship is strictly evidentiary: every score, centrality rank, and link must carry metadata tracing back to the specific raw record (FIR text, CDR log, bank transaction slip, or CCTV dump).
> 4. Graph queries must only traverse verified and evidence-backed paths. Speculation is prohibited.

---

## 2. Node Types & Property Specifications

The graph schema defines 7 primary node labels: `Person`, `Phone`, `UPI`, `Vehicle`, `Location`, `Case`, and `Organization`.

### 2.1. `Person`
Represents an individual referenced across FIRs, complaint filings, bank accounts, or telecom registries.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `person_id` | String | Yes (Unique) | Canonical UUID or deterministic hash (`PER_...`). |
| `name` | String | Yes | Extracted or reported name. |
| `aliases` | List[String] | No | Known aliases, street names, or digital handles (e.g., `["Vicky", "Boss"]`). |
| `age` | Integer | No | Reported age (nullable if unknown). |
| `gender` | String | No | Reported gender (`M`, `F`, `Other`, `UNKNOWN`). |
| `address` | String | No | Primary residential or registered address on record. |
| `risk_score` | Float | No | Computed composite risk index `[0.0, 100.0]`, defaults to `0.0`. |
| `betweenness_centrality` | Float | No | Network bridge score computed via graph algorithms, defaults to `0.0`. |
| `pagerank` | Float | No | Node influence score computed via graph algorithms, defaults to `0.0`. |
| `degree` | Integer | No | Total connected graph degree (in + out), defaults to `0`. |
| `flagged_role` | String | Yes | Lead triage status: `"UNFLAGGED"`, `"LEAD_FOR_REVIEW"`, `"HIGH_CENTRALITY_LEAD"`, `"CROSS_JURISDICTION_LEAD"`. *(Never "criminal" or "guilty")*. |
| `created_at` | String (ISO 8601) | Yes | Ingestion timestamp. |

---

### 2.2. `Phone`
Represents a mobile phone number identified in Call Detail Records (CDRs), subscriber KYC records, or incident reports.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `phone_number` | String | Yes (Unique) | Standardized E.164 format (e.g., `"+919811122334"`). |
| `carrier` | String | No | Telecom service provider (e.g., `"Airtel"`, `"Jio"`, `"Vodafone-Idea"`, `"BSNL"`). |
| `circle` | String | No | Licensed telecom service area / circle (e.g., `"UP East"`, `"Delhi-NCR"`). |
| `is_burner` | Boolean | Yes | Flag indicating burner phone characteristics (short lifespan, zero KYC history, disposable SIM). |
| `imei` | String | No | 15-digit International Mobile Equipment Identity linked in CDR. |
| `first_seen` | String (ISO 8601) | No | Earliest record timestamp associated with this number. |
| `last_seen` | String (ISO 8601) | No | Most recent record timestamp associated with this number. |

---

### 2.3. `UPI`
Represents a Unified Payments Interface Virtual Payment Address (VPA) utilized for financial settlements, extortion payouts, or fraudulent fund diversions.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `upi_id` | String | Yes (Unique) | Normalized UPI address (e.g., `"quickcash99@okhdfcbank"`). |
| `vpa_handle` | String | Yes | Bank provider suffix (e.g., `"@okhdfcbank"`, `"@ybl"`, `"@paytm"`, `"@sbi"`). |
| `linked_bank` | String | No | Underlying financial institution identified from VPA suffix or NPCI routing. |
| `account_holder_name` | String | No | Account name recorded at receiving PSP (often a mule entity). |
| `first_transacted` | String (ISO 8601) | No | Timestamp of first detected transaction. |
| `last_transacted` | String (ISO 8601) | No | Timestamp of latest detected transaction. |
| `total_volume` | Float | No | Cumulative INR transaction sum detected across cases, defaults to `0.0`. |

---

### 2.4. `Vehicle`
Represents an automobile, motorcycle, or commercial vehicle observed near physical crime scenes, toll plazas, or registered to persons of interest.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `registration_number` | String | Yes (Unique) | Normalized Indian RTO registration plate (e.g., `"UP65AB1234"`). |
| `make_model` | String | No | Vehicle brand and model (e.g., `"Hero Splendor"`, `"Maruti Swift"`). |
| `vehicle_type` | String | Yes | Classification: `"TWO_WHEELER"`, `"FOUR_WHEELER"`, `"COMMERCIAL"`. |
| `color` | String | No | Visual vehicle color recorded in eyewitness statements or CCTV. |
| `registered_owner` | String | No | Name on vehicle registration record (RTO VAHAN registry). |

---

### 2.5. `Location`
Represents physical venues, cell tower sites, incident scenes, or residence clusters.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `location_id` | String | Yes (Unique) | Deterministic ID (e.g., `"LOC_VARANASI_CANTT"`). |
| `name` | String | Yes | Landmark or street name (e.g., `"Cantt Railway Station, Varanasi"`). |
| `city` | String | Yes | Administrative city (e.g., `"Varanasi"`, `"Gurugram"`, `"Lucknow"`). |
| `state` | String | Yes | Administrative state (e.g., `"Uttar Pradesh"`, `"Haryana"`). |
| `latitude` | Float | Yes | WGS84 decimal latitude (e.g., `25.3283`). |
| `longitude` | Float | Yes | WGS84 decimal longitude (e.g., `82.9739`). |
| `location_type` | String | Yes | `"CRIME_SCENE"`, `"TRANSIT_HUB"`, `"ATM_KIOSK"`, `"SAFEHOUSE"`, `"COMMERCIAL"`, `"RESIDENTIAL"`. |

---

### 2.6. `Case`
Represents an ingested First Information Report (FIR) or National Cyber Crime Reporting Portal (NCRP) complaint report.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `case_id` | String | Yes (Unique) | Official reference number (e.g., `"FIR-2024-VNS-0042"` or `"CYBER-2024-GGM-1089"`). |
| `case_type` | String | Yes | Incident domain: `"physical"` or `"cyber"`. |
| `narrative_text` | String | Yes | Complete verbatim complaint narrative or FIR incident text. |
| `timestamp` | String (ISO 8601) | Yes | Date and time the incident occurred or was formally registered. |
| `location_name` | String | Yes | Human-readable location description. |
| `latitude` | Float | Yes | Geo-coordinate latitude of the incident or victim reporting point. |
| `longitude` | Float | Yes | Geo-coordinate longitude of the incident or victim reporting point. |
| `loss_amount` | Float | No | Financial loss in INR (defaults to `0.0`). |
| `status` | String | Yes | `"OPEN_INVESTIGATION"`, `"UNDER_REVIEW"`, `"CHARGE_SHEET_FILED"`. |
| `mo_features` | String (JSON) | Yes | Serialized JSON object containing structured Modus Operandi (MO) features. |

#### Detailed `mo_features` Schema by `case_type`:

##### A. For `case_type = "physical"`:
```json
{
  "entry_method": "Lock Picking | Window Forced | Front Door Breach | Snatching on Motorcycle | Armed Interception | False Pretenses",
  "weapon": "Country-made pistol | Revolver | Knife | Iron Rod | None / Unarmed | Pepper Spray",
  "target_type": "Jewelry Store | Residential House | Commercial Bank | Pedestrian | ATM Cash Van",
  "time_of_day": "DAWN | DAYLIGHT | DUSK | NIGHT | MIDNIGHT",
  "reconnaissance_detected": true,
  "escape_vehicle": "Black Motorcycle | White Sedan | Auto Rickshaw | Foot",
  "disguise": "Helmets | Face Masks | Delivery Agent Uniform | None"
}
```

##### B. For `case_type = "cyber"`:
```json
{
  "template_hash": "Deterministic hash or cluster identifier of phishing text / scam narrative (e.g. 'PHISH_FEDEX_NARCOTICS_V2', 'ELECTRICITY_BILL_URGENT_V1')",
  "attack_vector": "Phishing SMS / Smishing | WhatsApp Malicious APK | Impersonation Phone Call | Fake Investment Telegram Group | Remote Access Tool",
  "impersonated_entity": "Customs / Police Narcotics Cell | State Electricity Board | State Bank KYC Unit | Courier Service (FedEx/DHL)",
  "technical_artifact": "Remote Access Tool (AnyDesk/TeamViewer) | Malicious APK (QuickSupport.apk) | Spoofed Domain | Spoofed SMS Header",
  "communication_channel": "VoIP WhatsApp Call | Spoofed SMS | Telegram | Virtual Number (+1 / +44)",
  "fund_transfer_method": "Immediate UPI Transfer | NetBanking IMPS | ATM Withdrawal via Mule Card | Crypto Exchange P2P"
}
```

---

### 2.7. `Organization`
Represents corporate entities, shell companies, fictitious courier services, or mule bank account holders.

| Property Name | Data Type | Required | Description |
|---|---|---|---|
| `org_id` | String | Yes (Unique) | Canonical identifier (e.g., `"ORG_FAST_LOGISTICS_LLP"`). |
| `name` | String | Yes | Registered or advertised company name. |
| `org_type` | String | Yes | `"SHELL_COMPANY"`, `"MULE_FIRM"`, `"COURIER_AGENCY"`, `"FINTECH_INTERMEDIARY"`, `"COMMERCIAL"`. |
| `registration_number` | String | No | Corporate CIN, GSTIN, or fictitious registration number. |
| `registered_address` | String | No | Stated address of corporate headquarters or office. |
| `city` | String | No | City of corporate registration. |

---

## 3. Relationship Types & Property Specifications

All relationships are directed edges with precise evidentiary properties justifying why two nodes are connected.

```mermaid
graph LR
    Person -->|OWNS| Phone
    Person -->|OWNS| UPI
    Person -->|OWNS| Vehicle
    Person -->|APPEARS_IN| Case
    Person -->|VISITED| Location
    Person -->|TRANSACTED_WITH| Person
    Phone -->|CALLED| Phone
    Case -->|SIMILAR_MO| Case
    Person -->|OPERATES| Organization
    UPI -->|ASSOCIATED_WITH| Organization
    Vehicle -->|ASSOCIATED_WITH| Organization
```

### 3.1. `(:Person)-[:OWNS]->(:Phone | :UPI | :Vehicle)`
Connects a human entity to their registered or utilized physical/digital assets.

| Property | Data Type | Description & Rationale |
|---|---|---|
| `source_evidence` | String | Evidentiary source: `"KYC_RECORD"`, `"RTO_VAHAN_DATABASE"`, `"SIM_REGISTRATION"`, `"CONFESSION"`. Proves basis of attribution. |
| `verified` | Boolean | `true` if officially verified by telecom/banking authority; `false` if unverified hearsay or synthetic lead. |
| `valid_from` | String (ISO 8601) | Date ownership began or asset was registered. |
| `valid_to` | String (ISO 8601) | Date ownership terminated (nullable if currently active). |

---

### 3.2. `(:Person)-[:APPEARS_IN]->(:Case)`
Connects an individual to an incident record.

| Property | Data Type | Description & Rationale |
|---|---|---|
| `role_in_case` | String | Evidentiary role: `"COMPLAINANT"`, `"WITNESS"`, `"PERSON_OF_INTEREST"`, `"ACCUSED_NAMED_IN_FIR"`, `"SURVEILLANCE_IDENTIFIED"`. **Strictly descriptive, never asserting conviction or guilt.** |
| `mention_context` | String | Textual excerpt from the FIR or complaint showing exact context of mention. |
| `confidence` | Float | NLP entity extraction and resolution confidence score `[0.0, 1.0]`. |

---

### 3.3. `(:Person)-[:VISITED]->(:Location)`
Captures spatiotemporal presence of an individual at a specific physical venue.

| Property | Data Type | Description & Rationale |
|---|---|---|
| `timestamp` | String (ISO 8601) | Exact date and time presence was recorded. |
| `duration_minutes` | Integer | Estimated dwell time in minutes (nullable if instantaneous point). |
| `detection_method` | String | Surveillance mechanism: `"CELL_TOWER_DUMP"`, `"FASTAG_TOLL_CROSSING"`, `"ATM_CCTV"`, `"HOTEL_GUEST_REGISTRY"`, `"WITNESS_STATEMENT"`. |
| `confidence` | Float | Sensor or witness identification reliability score `[0.0, 1.0]`. |

---

### 3.4. `(:Person)-[:TRANSACTED_WITH]->(:Person)`
Direct peer-to-peer financial transfer derived from bank statements or payment gateway audit logs.

| Property | Data Type | Description & Rationale |
|---|---|---|
| `amount` | Float | Transacted amount in Indian Rupees (INR). |
| `timestamp` | String (ISO 8601) | Exact banking timestamp of the transaction. |
| `payment_mode` | String | Channel: `"UPI"`, `"IMPS"`, `"NEFT"`, `"RTGS"`, `"CASH_DEPOSIT"`. |
| `reference_id` | String | Unique Bank Transaction Reference Number (UTR) or NPCI Txn ID. |
| `source_upi` | String | Originating UPI VPA (nullable if direct account-to-account). |
| `dest_upi` | String | Receiving UPI VPA (nullable if direct account-to-account). |

---

### 3.5. `(:Phone)-[:CALLED]->(:Phone)`
Telecommunication interaction recorded in Call Detail Records (CDRs).

| Property | Data Type | Description & Rationale |
|---|---|---|
| `timestamp` | String (ISO 8601) | Time call was initiated. |
| `duration_seconds` | Integer | Call duration in seconds (`0` denotes missed, rejected, or unanswered call). |
| `call_type` | String | Modality: `"VOICE"`, `"SMS"`, `"VOIP_DATA"`. |
| `cell_tower_loc` | String | Cell Tower ID / location identifier at call initiation. |

---

### 3.6. `(:Case)-[:SIMILAR_MO]->(:Case)`
Machine-learning generated linkage between two cases whose Modus Operandi (MO) signatures exhibit high correlation, even across cyber and physical domains.

| Property | Data Type | Description & Rationale |
|---|---|---|
| `similarity_score` | Float | Quantitative cosine similarity `[0.0, 1.0]` produced by `sentence-transformers` embedding comparison and MO feature vector similarity. |
| `matching_dimensions` | List[String] | Explanatory feature list: e.g., `["entry_method", "escape_vehicle", "template_hash", "phishing_impersonation"]`. |
| `shared_artifacts` | List[String] | Specific common tokens surfaced across narratives (e.g., `["UPI:quickcash99@okhdfcbank", "Phone:+919811122334"]`). |
| `cross_boundary` | Boolean | `true` if the edge bridges a physical FIR with a cyber complaint, or links across separate police commissionerates/cities. |

---

### 3.7. Additional Organizational Relationships

- `(:Person)-[:OPERATES {role: String, since: String}]->(:Organization)`: Connects beneficial owners, dummy directors, or authorized signatories to shell firms.
- `(:UPI | :Phone | :Vehicle)-[:ASSOCIATED_WITH {relationship_type: String}]->(:Organization)`: Connects corporate accounts, fleet vehicles, or helpline numbers to companies.

---

## 4. Cypher Schema Constraints & Indexes

The following constraints and indexes will be applied upon graph initialization:

```cypher
// Uniqueness constraints
CREATE CONSTRAINT unique_person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.person_id IS UNIQUE;
CREATE CONSTRAINT unique_phone_number IF NOT EXISTS FOR (ph:Phone) REQUIRE ph.phone_number IS UNIQUE;
CREATE CONSTRAINT unique_upi_id IF NOT EXISTS FOR (u:UPI) REQUIRE u.upi_id IS UNIQUE;
CREATE CONSTRAINT unique_vehicle_reg IF NOT EXISTS FOR (v:Vehicle) REQUIRE v.registration_number IS UNIQUE;
CREATE CONSTRAINT unique_location_id IF NOT EXISTS FOR (l:Location) REQUIRE l.location_id IS UNIQUE;
CREATE CONSTRAINT unique_case_id IF NOT EXISTS FOR (c:Case) REQUIRE c.case_id IS UNIQUE;
CREATE CONSTRAINT unique_org_id IF NOT EXISTS FOR (o:Organization) REQUIRE o.org_id IS UNIQUE;

// Performance indexes for lookup and graph algorithms
CREATE INDEX case_type_idx IF NOT EXISTS FOR (c:Case) ON (c.case_type);
CREATE INDEX case_timestamp_idx IF NOT EXISTS FOR (c:Case) ON (c.timestamp);
CREATE INDEX person_risk_idx IF NOT EXISTS FOR (p:Person) ON (p.risk_score);
CREATE INDEX location_coords_idx IF NOT EXISTS FOR (l:Location) ON (l.latitude, l.longitude);
```

---

## 5. Planted Scenario Subgraph Model

The planted scenario demonstrates the system's ability to cross-link seemingly unrelated physical crimes and cyber scams operating across state lines through shared digital infrastructure and MO matching.

### 5.1. The 4 Planted Cases

1. **Case A (`FIR-2024-VNS-0012` - Physical Armed Extortion, Varanasi)**:
   - **Narrative**: Complainant intercepted outside Cantt Railway Station by two men on a black motorcycle (`UP65AB1234`) brandishing a country-made pistol. Suspects demanded on-the-spot extortion payment to UPI ID `quickcash99@okhdfcbank`. Suspect on pillion was seen making a brief phone call on `+919811122334`.
2. **Case B (`CYBER-2024-GGM-0451` - Cyber Courier Phishing, Gurugram)**:
   - **Narrative**: Victim received an urgent call from `+919811122334` claiming a FedEx parcel containing contraband had been seized in their name by customs. Under duress of arrest, victim transferred INR 1,50,000 to "Customs Clearance Escrow" at UPI ID `quickcash99@okhdfcbank`.
3. **Case C (`CYBER-2024-VNS-0198` - Cyber Electricity Disconnection Scam, Varanasi)**:
   - **Narrative**: Victim received a smishing message warning of electricity disconnection within 2 hours. Victim called helpline `+919811122334` and was guided to pay a verification surcharge of INR 25,000 to UPI ID `quickcash99@okhdfcbank`.
4. **Case D (`FIR-2024-LKO-0310` - Physical Commercial Heist, Lucknow)**:
   - **Narrative**: Armed robbery at an electronics warehouse. Suspects arrived on a black motorcycle (`UP65AB1234`), brandished country-made pistols, conducted prior reconnaissance, and disabled local alarms.

### 5.2. ASCII Subgraph Visualization

```text
       [Case A: FIR-2024-VNS-0012] <======(SIMILAR_MO)======> [Case D: FIR-2024-LKO-0310]
        (Physical Extortion, VNS)   score: 0.88               (Physical Heist, LKO)
             |                 \                               /
      (APPEARS_IN)              \                             / (APPEARS_IN)
             |                   \                           /        |
             v                    v                         v         v
      (:Person: Target/Victim)   (:Vehicle: "UP65AB1234") <--- (:Person: Field Operative)
                                        ^
                                        | (OWNS)
                                        |
       [Case B: CYBER-2024-GGM-0451]   (:Person: "Vikram 'Vicky' Sharma")
        (Cyber FedEx Scam, GGM)       /           |           \
             |                       / (OWNS)     | (OWNS)     \ (TRANSACTED_WITH)
             |                      /             |             \
             |                     v              v              v
             +-------------> (:Phone)           (:UPI)       (:Person: "Sunil Mule")
             |         "+919811122334"    "quickcash99@okhdfcbank"
             |                     ^              ^
             |                      \            /
             |                       \          /
       [Case C: CYBER-2024-VNS-0198]  +--------+
        (Cyber Electricity, VNS)
          ||
          || (SIMILAR_MO) score: 0.84
          vv
       [Case B: CYBER-2024-GGM-0451]
```

### 5.3. Step-by-Step Graph Entity & Edge Breakdown

| Source Node | Edge Type | Target Node | Key Edge Properties | Evidentiary Significance |
|---|---|---|---|---|
| `Person ("Vikram Sharma")` | `OWNS` | `Phone ("+919811122334")` | `source_evidence: "KYC_RECORD"`, `verified: true` | Links syndicate controller to operational SIM. |
| `Person ("Vikram Sharma")` | `OWNS` | `UPI ("quickcash99@okhdfcbank")` | `source_evidence: "BANK_KYC"`, `verified: true` | Connects bank beneficiary to the controller. |
| `Person ("Vikram Sharma")` | `OWNS` | `Vehicle ("UP65AB1234")` | `source_evidence: "RTO_VAHAN"`, `verified: true` | Connects physical getaway vehicle to the controller. |
| `Person ("Vikram Sharma")` | `TRANSACTED_WITH` | `Person ("Sunil Mule")` | `amount: 45000.0`, `payment_mode: "UPI"` | Captures internal laundering flow to mule account. |
| `Case A (Varanasi FIR)` | `APPEARS_IN` | `Vehicle ("UP65AB1234")` | `role: "GETAWAY_VEHICLE"` | Eyewitness confirmed plate at Cantt crime scene. |
| `Case B (Gurugram Cyber)` | `APPEARS_IN` | `Phone ("+919811122334")` | `role: "CALLER_PHONE"` | Complainant CDR shows call origin from this number. |
| `Case B (Gurugram Cyber)` | `APPEARS_IN` | `UPI ("quickcash99@okhdfcbank")` | `role: "FRAUDULENT_RECEIVER"` | Bank statement confirms fund transfer destination. |
| `Case C (Varanasi Cyber)` | `APPEARS_IN` | `Phone ("+919811122334")` | `role: "SMISHING_HELPLINE"` | Phishing SMS directed victim to call this number. |
| `Case C (Varanasi Cyber)` | `APPEARS_IN` | `UPI ("quickcash99@okhdfcbank")` | `role: "FRAUDULENT_RECEIVER"` | Payment gateway records prove transfer. |
| `Case D (Lucknow FIR)` | `APPEARS_IN` | `Vehicle ("UP65AB1234")` | `role: "GETAWAY_VEHICLE"` | CCTV footage at warehouse confirmed getaway bike. |
| `Case A (Varanasi FIR)` | `SIMILAR_MO` | `Case D (Lucknow FIR)` | `similarity_score: 0.88`, `matching_dimensions: ["entry_method", "weapon", "escape_vehicle"]` | NLP & ML MO engine flags shared physical modus operandi across cities. |
| `Case B (Gurugram Cyber)` | `SIMILAR_MO` | `Case C (Varanasi Cyber)` | `similarity_score: 0.84`, `matching_dimensions: ["impersonation", "social_engineering"]` | NLP & ML MO engine flags shared cyber extortion patterns. |
| `Case A (Physical)` | `SIMILAR_MO` (Cross-Domain) | `Case B (Cyber)` | `similarity_score: 0.76`, `shared_artifacts: ["UPI:quickcash99@okhdfcbank"]`, `cross_boundary: true` | Graph engine flags unified syndicate bridging physical extortion and cyber fraud. |
