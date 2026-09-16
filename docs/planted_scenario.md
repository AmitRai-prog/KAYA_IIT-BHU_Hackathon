# Planted Demo Scenario Specification & Human Audit Guide

## 1. Overview of the Planted Multi-Jurisdictional Scenario

To demonstrate that the system detects hidden criminal networks operating across physical and cyber domains and across state boundaries, a 5-case syndicate network has been embedded into the canonical dataset.

The scenario threads together:
- **3 Physical FIRs** (Varanasi Cantt Extortion, Lucknow Warehouse Heist, Varanasi Godowlia Merchant Robbery)
- **2 Cybercrime Complaints** (Gurugram FedEx Customs Extortion, Varanasi Electricity Disconnection Phishing)

### Core Hidden Connectors
1. **Shared UPI VPA**: `quickcash99@okhdfcbank`
2. **Shared Mobile Phone**: `+919811122334`
3. **Shared Getaway Vehicle**: `UP65AB1234` (Black Bajaj Pulsar 150cc)
4. **Shared Kingpin / Mastermind Entity**: `Vikram Sharma` (aliases: `"Vicky"`, `"Vicky Bhai"`, `"V. K. Sharma"`, `PER_001_VIKRAM`)
5. **Shared Physical MO Signature**: Midnight/night armed interception, country-made pistol, black 150cc motorcycle, prior reconnaissance.
6. **Shared Cyber MO Signature**: Regulatory impersonation under duress (Customs/Electricity Board), immediate UPI routing to escrow/verification account.

---

## 2. Planted Cases Reference Matrix

| Case ID | Case Type | City | Location | Date & Time | Loss (INR) | Primary Identifiers Present | MO Signature |
|---|---|---|---|---|---|---|---|
| `FIR-2024-VNS-0012` | **Physical** | Varanasi | Cantt Railway Station Road | 2024-10-12 23:45 | ₹75,000 | • Phone: `+919811122334`<br>• UPI: `quickcash99@okhdfcbank`<br>• Vehicle: `UP65AB1234`<br>• Person: `Vikram Sharma` | Country-made pistol, black motorcycle, midnight street ambush, forced digital transfer. |
| `CYBER-2024-GGM-0451` | **Cyber** | Gurugram | Cyber City Phase II | 2024-10-15 11:20 | ₹1,50,000 | • Phone: `+919811122334`<br>• UPI: `quickcash99@okhdfcbank` | FedEx customs narcotics threat, fake seizure PDF, WhatsApp VoIP duress call. |
| `CYBER-2024-VNS-0198` | **Cyber** | Varanasi | Sigra Commercial Complex | 2024-10-18 16:30 | ₹25,000 | • Phone: `+919811122334`<br>• UPI: `quickcash99@okhdfcbank` | Electricity power disconnection alert, fake helpline callback, instant UPI fee. |
| `FIR-2024-LKO-0310` | **Physical** | Lucknow | Transport Nagar Logistics Hub | 2024-10-22 01:15 | ₹3,20,000 | • Vehicle: `UP65AB1234`<br>• Person: `Vicky Sharma` | Midnight warehouse vault breach, security guard held at gunpoint, toll CCTV plate match. |
| `FIR-2024-VNS-0087` | **Physical** | Varanasi | Godowlia Market Crossing | 2024-10-26 22:10 | ₹1,80,000 | • UPI: `quickcash99@okhdfcbank`<br>• Person: `V. K. Sharma` ("Vicky Bhai") | Armed courier satchel snatch, warning gunshot, recovered phone reveals kickback transfer. |

---

## 3. How a Human Investigator Verifies Linkages by Eye in the CSVs

An investigator or judge can manually open the CSV files in `backend/data/csv/` and verify the exact evidentiary breadcrumbs without running code:

### Step 1: Check `cases.csv`
Open `backend/data/csv/cases.csv` and filter rows where `is_planted == 1`.
- Notice all 5 rows: `FIR-2024-VNS-0012`, `CYBER-2024-GGM-0451`, `CYBER-2024-VNS-0198`, `FIR-2024-LKO-0310`, `FIR-2024-VNS-0087`.
- Read `narrative_text` column: see the explicit references to the phone numbers, UPI VPAs, and vehicle plates in the actual report narratives.

### Step 2: Check `case_entities.csv`
Open `backend/data/csv/case_entities.csv` and filter by `entity_id`:
1. **Filter by `quickcash99@okhdfcbank`**:
   - Matches `FIR-2024-VNS-0012` (forced extortion)
   - Matches `CYBER-2024-GGM-0451` (escrow payment)
   - Matches `CYBER-2024-VNS-0198` (verification payment)
   - Matches `FIR-2024-VNS-0087` (syndicate kickback deposit)
2. **Filter by `+919811122334`**:
   - Matches `FIR-2024-VNS-0012` (pillion getaway call)
   - Matches `CYBER-2024-GGM-0451` (caller phone)
   - Matches `CYBER-2024-VNS-0198` (helpline number)
3. **Filter by `UP65AB1234`**:
   - Matches `FIR-2024-VNS-0012` (getaway bike in Cantt, Varanasi)
   - Matches `FIR-2024-LKO-0310` (getaway bike in Transport Nagar, Lucknow)
4. **Filter by `PER_001_VIKRAM`**:
   - Matches `FIR-2024-VNS-0012` as `"Vikram Sharma"`
   - Matches `FIR-2024-LKO-0310` as `"Vicky Sharma"`
   - Matches `FIR-2024-VNS-0087` as `"V. K. Sharma (alias Vicky Bhai)"`

### Step 3: Check `case_timeline_events.csv`
Open `backend/data/csv/case_timeline_events.csv`:
- Filter by `case_id = CYBER-2024-GGM-0451`:
  - `11:20` - Inbound fraud call initiated from `+919811122334`
  - `11:35` - Fake warrant transmitted via WhatsApp
  - `12:05` - Victim transfers ₹1,50,000 to `quickcash99@okhdfcbank`
  - `12:22` - ₹80,000 instantly routed to mule `Sunil Kumar` (`PER_002_SUNIL`)
  - `12:45` - ₹50,000 cash withdrawn at ATM kiosk on Sohna Road, Gurugram
- Filter by `case_id = FIR-2024-VNS-0012`:
  - `23:20` - Vehicle `UP65AB1234` circles Cantt roundabout on CCTV
  - `23:45` - Armed interception at gunpoint
  - `23:51` - Forced instant UPI transfer to `quickcash99@okhdfcbank`
  - `23:54` - Pillion caller dials `+919811122334` during escape

### Step 4: Check `transactions.csv` and `calls.csv`
- In `transactions.csv`, check transfers involving `quickcash99@okhdfcbank`. Notice money flowing from victims (`Rakesh Pandey`, `Ananya Sen`, `Meena Agrawal`) into `quickcash99@okhdfcbank`, and then siphoned to mule `PER_002_SUNIL` (`sunil.mule@ybl`).
- In `calls.csv`, verify that `+919811122334` logs outgoing calls directly during the incidents across Varanasi Cantt, Gurugram Cyber City, and Sigra towers.

---

## 4. Expected Graph Linkages in Later Phases

When ingested into Neo4j in Phase 3 & 4:
1. `(:Case {case_id: 'FIR-2024-VNS-0012'})` and `(:Case {case_id: 'CYBER-2024-GGM-0451'})` will share 2 hops through `(:UPI {upi_id: 'quickcash99@okhdfcbank'})` and `(:Phone {phone_number: '+919811122334'})`.
2. `(:Case {case_id: 'FIR-2024-VNS-0012'})` and `(:Case {case_id: 'FIR-2024-LKO-0310'})` will share 1 hop through `(:Vehicle {registration_number: 'UP65AB1234'})` and will have a strong `[:SIMILAR_MO]` edge (`similarity_score > 0.85`).
3. `(:Case {case_id: 'CYBER-2024-GGM-0451'})` and `(:Case {case_id: 'CYBER-2024-VNS-0198'})` will have a strong `[:SIMILAR_MO]` edge (`similarity_score > 0.80`) due to shared extortion narrative templates.
4. `(:Person {name: 'Vikram Sharma'})` will emerge with the highest betweenness centrality and degree in the subgraph, linking the vehicle, the primary phone, the primary UPI account, and the mule accounts.
