# SAP SD – Order-to-Cash (O2C) Simulation
### Course: SAP DATA / Analytics Engineering (C_BCBDC) | KIIT University

---

## 📋 Project Overview

A **pure-Python simulation** of the complete SAP SD **Order-to-Cash (O2C)** business process cycle. This project replicates all 7 major O2C steps — from Customer Master creation to final payment posting — without requiring a live SAP system.

Every step maps directly to real SAP transactions, tables, and field names, making this a faithful academic demonstration of how SAP SD and FI modules integrate.

---

## 🔄 O2C Process Flow

```
┌──────────────────────────────────────────────────────────────┐
│              ORDER-TO-CASH PROCESS FLOW (SAP SD)             │
├──────┬────────────────────────────────────┬──────────────────┤
│ Step │ Business Activity                  │ SAP T-Code       │
├──────┼────────────────────────────────────┼──────────────────┤
│  1   │ Customer Master Data Creation      │ XD01             │
│  2   │ Sales Order Creation               │ VA01             │
│  3   │ Availability Check & Scheduling    │ V_V2 / ATP       │
│  4   │ Outbound Delivery Creation         │ VL01N            │
│  5   │ Post Goods Issue (PGI)             │ VL09             │
│  6   │ Billing Document (Invoice)         │ VF01             │
│  7   │ Incoming Payment / AR Clearing     │ F-28             │
└──────┴────────────────────────────────────┴──────────────────┘
```

---

## 🗂️ Project Structure

```
sap_o2c_simulation/
│
├── main.py          ← Entry point; orchestrates all 7 O2C steps
├── customer.py      ← Customer Master (XD01) – Tables: KNA1, KNB1, KNVV
├── sales_order.py   ← Sales Order (VA01) + ATP – Tables: VBAK, VBAP, VBEP
├── delivery.py      ← Delivery (VL01N) + PGI (VL09) – Tables: LIKP, LIPS
├── billing.py       ← Billing (VF01) + FI (F-28) – Tables: VBRK, VBRP, BKPF
├── utils.py         ← Document number generators, print helpers, SAP reference data
├── README.md        ← This file
└── .gitignore       ← Python gitignore
```

---

## ⚙️ How to Run

### Prerequisites
- Python **3.8 or higher**
- No external packages required (pure standard library)

### Run the Simulation
```bash
# Clone the repository
git clone https://github.com/<your-username>/sap-o2c-simulation.git
cd sap-o2c-simulation

# Run the simulation
python main.py
```

### Expected Output
The simulation prints a detailed, step-by-step log showing:
- All SAP field names (VBELN, KUNNR, MATNR, etc.)
- Document numbers in SAP format (10XXXXXX, 80XXXXXX, 90XXXXXX)
- Pricing conditions (PR00, K007, MWST)
- ATP check results and delivery scheduling dates
- FI accounting entries (debit/credit, GL accounts)
- Final O2C Document Flow summary table

---

## 🗃️ SAP Tables Simulated

| SAP Table | Description                   | Module |
|-----------|-------------------------------|--------|
| KNA1      | Customer Master – General     | SD/FI  |
| KNB1      | Customer – Company Code       | FI     |
| KNVV      | Customer – Sales Area         | SD     |
| VBAK      | Sales Order Header            | SD     |
| VBAP      | Sales Order Items             | SD     |
| VBEP      | Sales Order Schedule Lines    | SD     |
| VBPA      | Sales Document Partners       | SD     |
| KONV      | Pricing Conditions            | SD     |
| LIKP      | Delivery Header               | SD     |
| LIPS      | Delivery Items                | SD     |
| MKPF      | Material Document Header      | MM     |
| MSEG      | Material Document Segments    | MM     |
| VBRK      | Billing Document Header       | SD     |
| VBRP      | Billing Document Items        | SD     |
| BKPF      | FI Document Header            | FI     |
| BSEG      | FI Document Segments          | FI     |
| BSID      | Customer Open Items           | FI     |
| BSAD      | Customer Cleared Items        | FI     |

---

## 💰 SAP Document Number Ranges

| Document Type | Range        | SAP Example |
|---------------|--------------|-------------|
| Sales Order   | 10XXXXXXXX   | 1000000001  |
| Delivery      | 80XXXXXXXX   | 8000000001  |
| Billing       | 90XXXXXXXX   | 9000000001  |
| FI Document   | 50XXXXXXXX   | 5000000001  |

---

## 🧾 SAP Condition Types (Pricing)

| Condition | Description              | Type   |
|-----------|--------------------------|--------|
| PR00      | Base / List Price        | Price  |
| K007      | Customer Discount (5%)   | Disc.  |
| MWST      | Output Tax / GST 18%     | Tax    |
| NETWR     | Net Value (after disc.)  | Result |

---

## 🏭 Business Scenario

**Vendor:** Industrial Equipment Manufacturer (Sales Org 2000 – India)  
**Customer:** Tata Automation & Drives Ltd. (Mumbai)  
**Order:** 3 line items — Servo Motors, PLC Units, Cable Harnesses  
**Currency:** INR  
**Payment Terms:** Net 30 Days  

---

## 🔧 Tech Stack

| Component       | Technology       |
|-----------------|------------------|
| Language        | Python 3.8+      |
| Paradigm        | OOP (Classes)    |
| SAP Integration | Simulated (no GUI)|
| Output          | Console / Terminal|
| Data Storage    | In-memory objects |

---

## 📚 Academic Context

This project was developed for the **SAP DATA/Analytics Engineering (C_BCBDC)** course at **KIIT University** as a demonstration of:

1. Understanding of SAP SD module and O2C business process
2. Ability to map SAP transactions/tables to code structures
3. Integration between SD (Sales & Distribution) and FI (Financial Accounting)
4. Python object-oriented programming applied to enterprise systems

---

## 📬 Contact

**Student:** [Your Name]  
**Roll No:** [Your Roll Number]  
**Course:** C_BCBDC – SAP DATA/Analytics Engineering  
**Institution:** KIIT University, Bhubaneswar  

---

*This is an academic simulation project. No real SAP system or data is used.*
