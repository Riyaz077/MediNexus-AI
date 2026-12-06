import numpy as np
import pandas as pd
from datetime import datetime, timedelta

DEPARTMENTS = [
    "Emergency Medicine", "Cardiology", "Orthopedics", "General Surgery",
    "Internal Medicine", "Oncology", "Neurology", "Pediatrics"
]

WARDS = ["Ward A - Critical", "Ward B - Surgical", "Ward C - Medical", "Ward D - Telemetry", "Ward E - Pediatric"]

DIAGNOSIS_CATEGORIES = [
    "Cardiovascular", "Musculoskeletal", "Respiratory", "Gastrointestinal",
    "Neurological", "Oncological", "Infectious Disease", "Trauma & Acute"
]

PROCEDURES = [
    "Diagnostic Imaging", "Cardiac Catheterization", "Laparoscopic Surgery",
    "Joint Arthroplasty", "Endoscopy", "Infusion Therapy", "Emergency Stabilization", "Neuro Monitoring"
]

INSURANCE_PROVIDERS = [
    "Aegis Health Plan", "BlueHorizon Mutual", "MediShield National",
    "ApexCare Insurance", "United Trust Health"
]

MEDICINES = [
    ("MED-101", "Ceftriaxone 1g IV", "Antibiotics", 18.5),
    ("MED-102", "Enoxaparin 40mg", "Anticoagulants", 24.0),
    ("MED-103", "Pantoprazole 40mg IV", "Gastrointestinal", 11.2),
    ("MED-104", "Atorvastatin 20mg", "Cardiovascular", 4.5),
    ("MED-105", "Meropenem 1g Vial", "Antibiotics", 42.0),
    ("MED-106", "Insulin Glargine Pen", "Endocrinology", 36.0),
    ("MED-107", "Morphine Sulfate 10mg", "Analgesics", 15.8),
    ("MED-108", "Ondansetron 4mg", "Antiemetics", 6.4),
    ("MED-109", "Norepinephrine 4mg", "Critical Care", 29.5),
    ("MED-110", "Propofol 200mg/20mL", "Anesthetics", 19.0),
    ("MED-111", "Albuterol Inhaler", "Respiratory", 14.2),
    ("MED-112", "Metoprolol Tartrate 50mg", "Cardiovascular", 3.8),
]

LAB_TESTS = [
    "Complete Blood Count (CBC)", "Comprehensive Metabolic Panel", "Troponin-I High Sensitivity",
    "Arterial Blood Gas (ABG)", "Lipid Panel", "Blood Culture Aerobic/Anaerobic",
    "D-Dimer Quantitative", "HbA1c Glycated Hemoglobin", "Coagulation Profile (PT/INR)"
]

FEEDBACK_TEMPLATES = [
    (5, "Nursing staff and doctors were exceptionally attentive and explained every step clearly."),
    (5, "Smooth admission process and clean facilities throughout my stay."),
    (4, "Good medical care overall, though discharge paperwork took slightly longer than expected."),
    (4, "Very professional surgical team and supportive recovery staff."),
    (3, "Care quality was solid, but waiting time in emergency triage was over an hour."),
    (3, "Billing desk queue was busy, though clinical staff were helpful."),
    (2, "Long waiting time before diagnostic imaging and delayed room assignment."),
    (1, "Excessive waiting time in reception and poor communication regarding test delays."),
]


def generate_all_demo_datasets(seed: int = 42) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    base_end = datetime(2026, 11, 30)
    base_start = base_end - timedelta(days=179)  # 180 days window

    n_patients = 650
    n_admissions = 920

    # 1. Hospital Departments
    dept_rows = []
    for idx, dept in enumerate(DEPARTMENTS, start=1):
        beds = int(rng.integers(24, 58))
        dept_rows.append({
            "hospital_id": "HOSP-001",
            "department_id": f"DEPT-{idx:02d}",
            "department": dept,
            "total_beds": beds,
            "target_occupancy_pct": 82.0,
            "monthly_budget": float(rng.integers(320000, 780000)),
            "head_count_target": int(beds * 1.4),
        })
    df_departments = pd.DataFrame(dept_rows)

    # 2. Patient Records
    patient_ids = [f"PAT-{10000 + i}" for i in range(n_patients)]
    ages = np.clip(rng.normal(51, 19, n_patients).astype(int), 1, 94)
    genders = rng.choice(["Female", "Male", "Other"], size=n_patients, p=[0.51, 0.48, 0.01])
    categories = rng.choice(["Insured", "Self-Pay", "Corporate", "Government Scheme"], size=n_patients, p=[0.58, 0.16, 0.14, 0.12])
    df_patients = pd.DataFrame({
        "patient_id": patient_ids,
        "patient_age": ages,
        "gender": genders,
        "patient_category": categories,
        "primary_department": rng.choice(DEPARTMENTS, size=n_patients),
        "chronic_flag": rng.choice(["Yes", "No"], size=n_patients, p=[0.34, 0.66]),
        "synthetic_record": True,
    })

    # 3. Hospital Admissions & 4. Discharge Records
    admit_patient_ids = rng.choice(patient_ids, size=n_admissions, replace=True)
    admit_offsets = rng.integers(0, 180, size=n_admissions)
    admit_dates = [base_start + timedelta(days=int(d), hours=int(rng.integers(0, 24))) for d in admit_offsets]
    admit_depts = rng.choice(DEPARTMENTS, size=n_admissions, p=[0.22, 0.14, 0.12, 0.13, 0.14, 0.08, 0.08, 0.09])
    admit_types = rng.choice(["Emergency", "Scheduled", "Urgent", "Transfer"], size=n_admissions, p=[0.42, 0.36, 0.15, 0.07])
    los_days = np.clip(np.round(rng.lognormal(mean=1.25, sigma=0.65, size=n_admissions), 1), 0.5, 24.0)
    wait_mins = np.where(
        admit_types == "Emergency",
        np.clip(rng.normal(46, 22, n_admissions), 8, 165),
        np.clip(rng.normal(24, 12, n_admissions), 5, 90)
    ).round(1)

    statuses = []
    discharge_dates = []
    discharge_types = []
    for adt, los in zip(admit_dates, los_days):
        ddt = adt + timedelta(days=float(los))
        if ddt <= base_end:
            statuses.append("Discharged")
            discharge_dates.append(ddt)
            discharge_types.append(rng.choice(["Routine Home", "Home Health", "Rehab Facility", "AMA"], p=[0.78, 0.12, 0.08, 0.02]))
        else:
            statuses.append("Admitted")
            discharge_dates.append(pd.NaT)
            discharge_types.append("In-Progress")

    admission_ids = [f"ADM-{20000 + i}" for i in range(n_admissions)]
    readmitted = rng.choice([0, 1], size=n_admissions, p=[0.89, 0.11])

    df_admissions = pd.DataFrame({
        "admission_id": admission_ids,
        "patient_id": admit_patient_ids,
        "hospital_id": "HOSP-001",
        "department": admit_depts,
        "ward": rng.choice(WARDS, size=n_admissions),
        "admission_type": admit_types,
        "admission_date": pd.to_datetime(admit_dates),
        "discharge_date": pd.to_datetime(discharge_dates),
        "length_of_stay": los_days,
        "waiting_time": wait_mins,
        "patient_status": statuses,
        "discharge_type": discharge_types,
        "readmission_indicator": readmitted,
        "synthetic_record": True,
    })

    df_discharges = df_admissions[df_admissions["patient_status"] == "Discharged"][[
        "admission_id", "patient_id", "department", "ward", "admission_date",
        "discharge_date", "length_of_stay", "discharge_type", "readmission_indicator"
    ]].copy()
    df_discharges["discharge_delay_mins"] = np.clip(rng.normal(38, 25, len(df_discharges)), 0, 180).round(0)

    # 5. Bed Occupancy (Daily snapshots over last 60 days by department)
    occ_rows = []
    for day_offset in range(60):
        snap_date = (base_end - timedelta(days=59 - day_offset)).date()
        weekday_factor = 0.92 if snap_date.weekday() >= 5 else 1.03
        for _, drow in df_departments.iterrows():
            cap = int(drow["total_beds"])
            base_rate = rng.uniform(0.70, 0.94) * weekday_factor
            occ = int(np.clip(round(cap * base_rate), 1, cap))
            reserved = int(min(cap - occ, rng.integers(0, 4)))
            avail = max(0, cap - occ - reserved)
            occ_rows.append({
                "date": pd.to_datetime(snap_date),
                "hospital_id": "HOSP-001",
                "department": drow["department"],
                "total_beds": cap,
                "occupied_beds": occ,
                "reserved_beds": reserved,
                "available_beds": avail,
                "occupancy_rate_pct": round((occ / cap) * 100, 1),
            })
    df_bed_occupancy = pd.DataFrame(occ_rows)

    # 6. Clinical Encounters
    n_encounters = 1250
    enc_adms = rng.choice(admission_ids, size=n_encounters, replace=True)
    adm_lookup = df_admissions.set_index("admission_id")[["patient_id", "department", "admission_date"]].to_dict("index")
    enc_rows = []
    for i in range(n_encounters):
        aid = enc_adms[i]
        info = adm_lookup[aid]
        enc_dt = info["admission_date"] + timedelta(hours=int(rng.integers(0, 48)))
        enc_rows.append({
            "encounter_id": f"ENC-{30000 + i}",
            "admission_id": aid,
            "patient_id": info["patient_id"],
            "department": info["department"],
            "encounter_date": enc_dt,
            "diagnosis_code": f"ICD-{rng.choice(['I25', 'M17', 'J18', 'K35', 'G43', 'C50', 'A41', 'S72'])}.{rng.integers(0, 9)}",
            "diagnosis_category": rng.choice(DIAGNOSIS_CATEGORIES),
            "procedure_code": f"CPT-{rng.integers(10010, 99499)}",
            "procedure_type": rng.choice(PROCEDURES),
            "encounter_duration_mins": int(np.clip(rng.normal(42, 18), 12, 180)),
        })
    df_encounters = pd.DataFrame(enc_rows)

    # 7. Medical Billing
    bill_rows = []
    for idx, row in df_admissions.iterrows():
        base_charge = float(rng.uniform(1800, 14500) + row["length_of_stay"] * rng.uniform(650, 1350))
        discount = round(base_charge * rng.uniform(0.0, 0.12), 2)
        net_bill = round(base_charge - discount, 2)
        direct_cost = round(net_bill * rng.uniform(0.54, 0.78), 2)
        pay_ratio = rng.choice([1.0, 0.85, 0.65, 0.30, 0.0], p=[0.52, 0.20, 0.13, 0.08, 0.07])
        collected = round(net_bill * pay_ratio, 2)
        outstanding = round(max(0.0, net_bill - collected), 2)
        status = "Paid" if outstanding == 0 else ("Partially Paid" if collected > 0 else "Unpaid")
        pay_delay = int(rng.integers(3, 58)) if collected > 0 else int(rng.integers(30, 95))
        bill_rows.append({
            "bill_id": f"BILL-{40000 + idx}",
            "admission_id": row["admission_id"],
            "patient_id": row["patient_id"],
            "department": row["department"],
            "bill_date": row["admission_date"] + timedelta(days=int(np.ceil(row["length_of_stay"]))),
            "total_bill": round(base_charge, 2),
            "discount": discount,
            "net_billed_amount": net_bill,
            "treatment_cost": direct_cost,
            "payment_amount": collected,
            "outstanding_balance": outstanding,
            "billing_status": status,
            "payment_delay_days": pay_delay,
        })
    df_billing = pd.DataFrame(bill_rows)

    # 8. Insurance Claims
    insured_bills = df_billing.sample(frac=0.68, random_state=seed).reset_index(drop=True)
    claim_rows = []
    for idx, brow in insured_bills.iterrows():
        c_amt = brow["net_billed_amount"]
        c_status = rng.choice(["Approved", "Partially Approved", "Rejected", "Pending"], p=[0.64, 0.16, 0.11, 0.09])
        if c_status == "Approved":
            app_amt = round(c_amt * rng.uniform(0.92, 1.0), 2)
        elif c_status == "Partially Approved":
            app_amt = round(c_amt * rng.uniform(0.60, 0.85), 2)
        elif c_status == "Rejected":
            app_amt = 0.0
        else:
            app_amt = 0.0
        rej_amt = round(max(0.0, c_amt - app_amt), 2) if c_status != "Pending" else 0.0
        settle_days = int(rng.integers(7, 48))
        rej_reason = (
            rng.choice(["Coding Mismatch", "Pre-Auth Missing", "Policy Exclusion", "Incomplete Documentation"])
            if c_status in ["Rejected", "Partially Approved"] else "None"
        )
        # Inject subtle anomalies for ML anomaly detection
        if idx in [12, 47, 118]:
            c_amt = round(c_amt * 3.4, 2)
            settle_days = 88
        claim_rows.append({
            "claim_id": f"CLM-{50000 + idx}",
            "bill_id": brow["bill_id"],
            "patient_id": brow["patient_id"],
            "department": brow["department"],
            "provider_id": rng.choice(INSURANCE_PROVIDERS),
            "submission_date": brow["bill_date"] + timedelta(days=2),
            "settlement_date": brow["bill_date"] + timedelta(days=2 + settle_days) if c_status != "Pending" else pd.NaT,
            "settlement_days": settle_days,
            "claim_amount": c_amt,
            "approved_amount": app_amt,
            "rejected_amount": rej_amt,
            "claim_status": c_status,
            "rejection_reason": rej_reason,
        })
    df_claims = pd.DataFrame(claim_rows)

    # 9. Pharmacy Inventory
    pharm_rows = []
    for idx, (med_id, med_name, cat, unit_price) in enumerate(MEDICINES):
        for dept in DEPARTMENTS[:5]:
            stock = int(rng.integers(15, 420))
            reorder_lvl = int(rng.integers(60, 120))
            daily_use = round(float(rng.uniform(4.0, 26.0)), 1)
            exp_days = int(rng.integers(12, 340))
            pharm_rows.append({
                "medicine_id": f"{med_id}-{dept[:3].upper()}",
                "sku_code": med_id,
                "medicine_name": med_name,
                "drug_category": cat,
                "department": dept,
                "stock_level": stock,
                "reorder_threshold": reorder_lvl,
                "daily_consumption": daily_use,
                "lead_time_days": int(rng.integers(2, 9)),
                "unit_price": unit_price,
                "inventory_value": round(stock * unit_price, 2),
                "expiry_date": pd.to_datetime(base_end + timedelta(days=exp_days)),
                "days_to_expiry": exp_days,
                "supplier": rng.choice(["MedSupply Global", "PharmaCore Logistics", "BioDirect Distributors"]),
            })
    df_pharmacy = pd.DataFrame(pharm_rows)

    # 10. Laboratory Tests
    n_labs = 1100
    lab_rows = []
    for i in range(n_labs):
        dept = rng.choice(DEPARTMENTS)
        test_name = rng.choice(LAB_TESTS)
        coll_dt = base_start + timedelta(days=int(rng.integers(0, 180)), hours=int(rng.integers(0, 24)))
        tat_mins = int(np.clip(rng.lognormal(3.85, 0.55), 18, 360))
        status = rng.choice(["Completed", "Pending", "Cancelled"], p=[0.88, 0.09, 0.03])
        lab_rows.append({
            "lab_test_id": f"LAB-{60000 + i}",
            "patient_id": rng.choice(patient_ids),
            "department": dept,
            "test_type": test_name,
            "sample_collection_time": coll_dt,
            "turnaround_time_mins": tat_mins if status == "Completed" else np.nan,
            "result_time": coll_dt + timedelta(minutes=tat_mins) if status == "Completed" else pd.NaT,
            "test_status": status,
            "priority": rng.choice(["STAT", "Urgent", "Routine"], p=[0.22, 0.31, 0.47]),
        })
    df_lab = pd.DataFrame(lab_rows)

    # 11. Hospital Employees & 12. Staff Scheduling
    emp_rows = []
    roles = [("Physician", 145.0), ("Registered Nurse", 52.0), ("Lab Technician", 38.0), ("Pharmacist", 64.0), ("Admin & Operations", 34.0)]
    for i in range(180):
        role, hourly = roles[int(rng.choice(len(roles), p=[0.22, 0.45, 0.11, 0.08, 0.14]))]
        emp_rows.append({
            "employee_id": f"EMP-{7000 + i}",
            "department": rng.choice(DEPARTMENTS),
            "staff_category": role,
            "hourly_rate": hourly,
            "shift_preference": rng.choice(["Day", "Evening", "Night"]),
            "active_status": "Active",
        })
    df_employees = pd.DataFrame(emp_rows)

    sched_rows = []
    for day_off in range(30):
        s_date = (base_end - timedelta(days=29 - day_off)).date()
        sampled_emps = df_employees.sample(frac=0.72, random_state=seed + day_off)
        for _, erow in sampled_emps.iterrows():
            hrs = float(rng.choice([8.0, 10.0, 12.0], p=[0.55, 0.25, 0.20]))
            ot = max(0.0, hrs - 8.0)
            cost = round(8.0 * erow["hourly_rate"] + ot * erow["hourly_rate"] * 1.5, 2)
            sched_rows.append({
                "schedule_date": pd.to_datetime(s_date),
                "employee_id": erow["employee_id"],
                "department": erow["department"],
                "staff_category": erow["staff_category"],
                "shift": rng.choice(["Day", "Evening", "Night"], p=[0.50, 0.30, 0.20]),
                "hours_worked": hrs,
                "overtime_hours": ot,
                "staff_cost": cost,
            })
    df_scheduling = pd.DataFrame(sched_rows)

    # 13. Patient Feedback
    fb_rows = []
    for i in range(460):
        score, text = FEEDBACK_TEMPLATES[int(rng.choice(len(FEEDBACK_TEMPLATES), p=[0.26, 0.22, 0.16, 0.12, 0.09, 0.06, 0.05, 0.04]))]
        fb_date = base_start + timedelta(days=int(rng.integers(0, 180)))
        fb_rows.append({
            "feedback_id": f"FB-{80000 + i}",
            "patient_id": rng.choice(patient_ids),
            "department": rng.choice(DEPARTMENTS),
            "feedback_date": pd.to_datetime(fb_date),
            "satisfaction_score": score,
            "wait_time_rating": int(np.clip(score + rng.integers(-1, 2), 1, 5)),
            "service_quality_rating": int(np.clip(score + rng.integers(0, 2), 1, 5)),
            "feedback_text": text,
        })
    df_feedback = pd.DataFrame(fb_rows)

    # 14. Hospital Expenses (Monthly departmental P&L breakdown)
    exp_rows = []
    months = pd.date_range(end=base_end, periods=6, freq="MS")
    for m in months:
        for _, drow in df_departments.iterrows():
            budget = drow["monthly_budget"]
            clinical_sup = round(budget * rng.uniform(0.24, 0.33), 2)
            payroll = round(budget * rng.uniform(0.42, 0.54), 2)
            utilities_ops = round(budget * rng.uniform(0.12, 0.20), 2)
            total_exp = round(clinical_sup + payroll + utilities_ops, 2)
            exp_rows.append({
                "month": m,
                "department": drow["department"],
                "budgeted_expense": budget,
                "payroll_expense": payroll,
                "clinical_supplies_expense": clinical_sup,
                "facility_ops_expense": utilities_ops,
                "total_expense": total_exp,
                "variance": round(budget - total_exp, 2),
            })
    df_expenses = pd.DataFrame(exp_rows)

    # Combine unified operational table as default primary view
    df_master = df_admissions.merge(
        df_patients[["patient_id", "patient_age", "gender", "patient_category"]],
        on="patient_id",
        how="left"
    ).merge(
        df_billing[["admission_id", "total_bill", "net_billed_amount", "treatment_cost", "payment_amount", "outstanding_balance", "billing_status", "payment_delay_days"]],
        on="admission_id",
        how="left"
    )

    return {
        "Unified Hospital Operations (Master)": df_master,
        "Hospital Admissions": df_admissions,
        "Discharge Records": df_discharges,
        "Patient Records": df_patients,
        "Bed Occupancy": df_bed_occupancy,
        "Hospital Departments": df_departments,
        "Clinical Encounters": df_encounters,
        "Medical Billing": df_billing,
        "Insurance Claims": df_claims,
        "Pharmacy Inventory": df_pharmacy,
        "Laboratory Tests": df_lab,
        "Hospital Employees": df_employees,
        "Staff Scheduling": df_scheduling,
        "Patient Feedback": df_feedback,
        "Hospital Expenses": df_expenses,
    }
