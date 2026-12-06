APP_TITLE = "MediNexus AI"
APP_SUBTITLE = "Intelligent Hospital Operations & Healthcare Business Analytics Platform"
APP_TAGLINE = "Transform Healthcare Data Into Intelligent Decisions."
APP_VERSION = "v2.4.0 Enterprise"
FOOTER_CREDIT = "Designed and Developed by Mohamed Riyaz S."

PALETTE = {
    "bg_primary": "#080D19",
    "bg_secondary": "#0D1424",
    "bg_sidebar": "#0A1020",
    "bg_card": "#111B2E",
    "bg_elevated": "#152137",
    "border": "#243249",
    "primary_accent": "#38BDF8",
    "secondary_accent": "#22D3EE",
    "healthcare_accent": "#14B8A6",
    "positive": "#22C55E",
    "warning": "#F59E0B",
    "critical": "#EF4444",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
}

CHART_COLORWAY = [
    "#38BDF8", "#14B8A6", "#22D3EE", "#22C55E",
    "#F59E0B", "#818CF8", "#F472B6", "#EF4444"
]

WORKSPACE_GROUPS = {
    "HOSPITAL INTELLIGENCE": [
        "Hospital Command Center",
        "Patient Flow Intelligence",
        "Bed & Capacity Management",
        "Clinical Operations Analytics",
    ],
    "BUSINESS & RESOURCE INTELLIGENCE": [
        "Healthcare Financial Intelligence",
        "Medical Billing & Revenue Analytics",
        "Insurance Claims Intelligence",
        "Pharmacy & Inventory Intelligence",
        "Laboratory Operations Intelligence",
        "Healthcare Workforce Analytics",
        "Patient Experience Intelligence",
    ],
    "PREDICTIVE & STRATEGIC INTELLIGENCE": [
        "Predictive Healthcare Analytics",
        "Hospital Digital Twin & Scenario Studio",
        "Data & Model Intelligence",
    ],
}

ALL_WORKSPACES = [
    ws for group in WORKSPACE_GROUPS.values() for ws in group
]

STANDARD_SCHEMA_KEYWORDS = {
    "patient_id": ["patient_id", "pat_id", "mrn", "patientid", "patient_code"],
    "patient_age": ["age", "patient_age", "years"],
    "gender": ["gender", "sex", "patient_gender"],
    "patient_category": ["patient_category", "category", "patient_type", "payer_type"],
    "admission_date": ["admission_date", "admit_date", "admitted_at", "arrival_date", "date"],
    "discharge_date": ["discharge_date", "discharged_at", "exit_date"],
    "length_of_stay": ["length_of_stay", "los", "stay_days", "days_stayed"],
    "patient_status": ["patient_status", "status", "disposition"],
    "readmission_indicator": ["readmission", "readmitted", "readmission_indicator", "is_readmitted"],
    "hospital_id": ["hospital_id", "facility_id", "site_id"],
    "department": ["department", "dept", "clinical_department", "unit_name", "specialty"],
    "ward": ["ward", "unit", "floor", "wing"],
    "bed_id": ["bed_id", "bed_number", "bed_code"],
    "bed_status": ["bed_status", "occupancy_status"],
    "admission_type": ["admission_type", "admit_type", "entry_mode"],
    "discharge_type": ["discharge_type", "discharge_disposition"],
    "waiting_time": ["waiting_time", "wait_time", "wait_minutes", "er_wait"],
    "encounter_id": ["encounter_id", "visit_id", "case_id"],
    "diagnosis_code": ["diagnosis_code", "icd10", "icd_code", "dx_code"],
    "diagnosis_category": ["diagnosis_category", "dx_category", "condition_group"],
    "procedure_code": ["procedure_code", "cpt_code", "proc_code"],
    "procedure_type": ["procedure_type", "procedure", "service_name"],
    "bill_id": ["bill_id", "invoice_id", "statement_id"],
    "total_bill": ["total_bill", "billed_amount", "gross_charges", "charge_amount", "amount"],
    "treatment_cost": ["treatment_cost", "direct_cost", "cost", "expense_amount"],
    "payment_amount": ["payment_amount", "collected_amount", "paid_amount", "revenue"],
    "insurance_amount": ["insurance_amount", "insurer_paid", "approved_amount"],
    "outstanding_balance": ["outstanding_balance", "balance_due", "unpaid_amount"],
    "claim_id": ["claim_id", "insurance_claim_id"],
    "claim_amount": ["claim_amount", "claimed_amount"],
    "approved_amount": ["approved_amount", "reimbursed_amount"],
    "rejected_amount": ["rejected_amount", "denied_amount"],
    "claim_status": ["claim_status", "reimbursement_status"],
    "medicine_id": ["medicine_id", "drug_id", "sku", "item_id"],
    "medicine_name": ["medicine_name", "drug_name", "medication", "item_name"],
    "stock_level": ["stock_level", "quantity_on_hand", "current_stock", "quantity"],
    "expiry_date": ["expiry_date", "expiration_date", "exp_date"],
    "lab_test_id": ["lab_test_id", "test_id", "order_id"],
    "test_type": ["test_type", "lab_test", "panel_name"],
    "turnaround_time": ["turnaround_time", "tat_minutes", "processing_time"],
    "employee_id": ["employee_id", "staff_id", "provider_id"],
    "staff_category": ["staff_category", "role", "designation"],
    "hours_worked": ["hours_worked", "shift_hours", "total_hours"],
    "staff_cost": ["staff_cost", "payroll_cost", "salary_cost"],
    "satisfaction_score": ["satisfaction_score", "rating", "nps_score", "csat"],
    "feedback_text": ["feedback_text", "comment", "review", "patient_comment"],
}
