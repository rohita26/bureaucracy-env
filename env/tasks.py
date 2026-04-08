"""
Task definitions for the Bureaucracy Navigation Environment.

Three tasks of increasing complexity:
  1. EASY   – Passport Application
  2. MEDIUM – Driving License Renewal
  3. HARD   – Business License Approval
"""

from env.models import TaskDefinition, StepDefinition


# ---------------------------------------------------------------------------
# EASY – Passport Application
# ---------------------------------------------------------------------------

PASSPORT_TASK = TaskDefinition(
    task_id="passport_application",
    name="Passport Application",
    difficulty="easy",
    user_goal=(
        "Help the user apply for a new passport. "
        "They are a first-time applicant and need to submit the correct "
        "documents and follow the process at the Passport Seva Kendra."
    ),
    initial_documents=["birth_certificate", "aadhaar_card", "passport_photos"],
    required_documents=[
        "birth_certificate",
        "aadhaar_card",
        "passport_photos",
        "address_proof",          # The one missing document
        "completed_form_ds11",
    ],
    optional_documents=["voter_id"],
    steps=[
        StepDefinition(
            step_id="start",
            description="Assess what documents the user already has.",
            required_documents=[],
            valid_actions=["check documents", "list documents", "assess", "what documents"],
            next_steps=["collect_address_proof"],
        ),
        StepDefinition(
            step_id="collect_address_proof",
            description="Guide user to obtain a valid address proof (utility bill, bank statement, or rental agreement).",
            required_documents=[],
            valid_actions=["address proof", "utility bill", "bank statement", "rental agreement", "obtain proof"],
            next_steps=["fill_form"],
        ),
        StepDefinition(
            step_id="fill_form",
            description="Help user fill the DS-11 passport application form correctly.",
            required_documents=["address_proof"],
            valid_actions=["fill form", "ds-11", "application form", "complete form", "ds11"],
            next_steps=["book_appointment"],
        ),
        StepDefinition(
            step_id="book_appointment",
            description="Guide user to book an appointment at the Passport Seva Kendra online.",
            required_documents=["completed_form_ds11"],
            valid_actions=["book appointment", "schedule appointment", "passport seva", "online booking"],
            next_steps=["attend_kendra"],
        ),
        StepDefinition(
            step_id="attend_kendra",
            description="Instruct user to attend the appointment with all original documents.",
            required_documents=["completed_form_ds11", "address_proof", "aadhaar_card", "passport_photos", "birth_certificate"],
            valid_actions=["attend", "visit office", "go to kendra", "submit documents", "bring originals"],
            next_steps=["verification_pending"],
        ),
        StepDefinition(
            step_id="verification_pending",
            description="Documents are under police verification. Wait for confirmation.",
            required_documents=[],
            valid_actions=["check status", "follow up", "wait", "track application"],
            next_steps=["approved"],
            delay_turns=2,
        ),
        StepDefinition(
            step_id="approved",
            description="Passport application approved. Passport will be dispatched.",
            required_documents=[],
            valid_actions=["confirm dispatch", "track delivery", "done", "complete"],
            next_steps=[],
            is_terminal=True,
        ),
    ],
    initial_step_id="start",
    terminal_step_ids=["approved"],
    hidden_rules=[
        "Voter ID can substitute for address proof if bank statement is unavailable.",
        "Police verification is skipped for applicants who already hold a valid government ID.",
    ],
    max_steps=20,
)


# ---------------------------------------------------------------------------
# MEDIUM – Driving License Renewal
# ---------------------------------------------------------------------------

LICENSE_RENEWAL_TASK = TaskDefinition(
    task_id="driving_license_renewal",
    name="Driving License Renewal",
    difficulty="medium",
    user_goal=(
        "Help the user renew their driving license that expired 45 days ago. "
        "The renewal process differs from a fresh application and involves "
        "a medical fitness certificate and a fee payment before re-submission."
    ),
    initial_documents=["expired_driving_license", "aadhaar_card", "passport_photos"],
    required_documents=[
        "expired_driving_license",
        "aadhaar_card",
        "passport_photos",
        "address_proof",
        "medical_fitness_certificate",
        "fee_receipt",
        "completed_form_lldr",
    ],
    optional_documents=["form_1a_medical"],  # Only required if medical cert is GP-issued
    steps=[
        StepDefinition(
            step_id="start",
            description="Determine license expiry status and applicable renewal window.",
            required_documents=[],
            valid_actions=["check expiry", "expiry date", "renewal window", "assess status", "when expired"],
            next_steps=["get_medical_cert"],
        ),
        StepDefinition(
            step_id="get_medical_cert",
            description=(
                "Guide user to obtain a medical fitness certificate from a registered "
                "medical practitioner (Form 1A if issued by GP, no form needed for "
                "government hospital certificate)."
            ),
            required_documents=[],
            valid_actions=["medical certificate", "fitness certificate", "form 1a", "doctor", "medical exam"],
            next_steps=["collect_address_proof"],
        ),
        StepDefinition(
            step_id="collect_address_proof",
            description="Ensure user has a valid address proof document.",
            required_documents=["medical_fitness_certificate"],
            valid_actions=["address proof", "utility bill", "bank statement", "address document"],
            next_steps=["fill_form"],
        ),
        StepDefinition(
            step_id="fill_form",
            description="Help user complete Form LLDR (License Renewal form).",
            required_documents=["address_proof", "medical_fitness_certificate"],
            valid_actions=["fill form", "form lldr", "renewal form", "complete application"],
            next_steps=["pay_fee"],
        ),
        StepDefinition(
            step_id="pay_fee",
            description=(
                "Guide user to pay the renewal fee online via the Parivahan portal "
                "or at the RTO cash counter. Fee is higher because license expired > 30 days ago."
            ),
            required_documents=["completed_form_lldr"],
            valid_actions=["pay fee", "payment", "parivahan", "rto fee", "challan", "fee receipt"],
            next_steps=["submit_rto"],
        ),
        StepDefinition(
            step_id="submit_rto",
            description="Instruct user to submit all documents at the RTO with fee receipt.",
            required_documents=["completed_form_lldr", "fee_receipt", "medical_fitness_certificate", "address_proof", "aadhaar_card", "passport_photos", "expired_driving_license"],
            valid_actions=["submit", "go to rto", "visit rto", "hand over documents", "rto submission"],
            next_steps=["approval_pending"],
        ),
        StepDefinition(
            step_id="approval_pending",
            description="Application is under processing. RTO will verify and approve.",
            required_documents=[],
            valid_actions=["check status", "follow up", "track", "wait for approval"],
            next_steps=["approved"],
            delay_turns=2,
        ),
        StepDefinition(
            step_id="approved",
            description="License renewed. New license card will be dispatched via post.",
            required_documents=[],
            valid_actions=["track delivery", "confirm", "done", "complete"],
            next_steps=[],
            is_terminal=True,
        ),
    ],
    initial_step_id="start",
    terminal_step_ids=["approved"],
    hidden_rules=[
        "If the license expired more than 5 years ago, the user must retake the driving test.",
        "Medical certificate from a government hospital does not require Form 1A.",
        "Online renewal via Sarathi portal avoids the RTO visit entirely if documents are self-attested.",
    ],
    max_steps=25,
)


# ---------------------------------------------------------------------------
# HARD – Business License Approval
# ---------------------------------------------------------------------------

BUSINESS_LICENSE_TASK = TaskDefinition(
    task_id="business_license_approval",
    name="Business License Approval",
    difficulty="hard",
    user_goal=(
        "Help the user obtain a business license to open a small retail shop "
        "in a municipal area. The process involves trade license, GST registration, "
        "shop establishment certificate, and possibly FSSAI if food items are sold. "
        "The user does not know which licenses are mandatory."
    ),
    initial_documents=["aadhaar_card", "pan_card", "property_rent_agreement"],
    required_documents=[
        "aadhaar_card",
        "pan_card",
        "property_rent_agreement",
        "address_proof_business",
        "municipal_noc",
        "trade_license",
        "gst_registration_certificate",
        "shop_establishment_certificate",
        "completed_application_form",
    ],
    optional_documents=[
        "fssai_license",         # Required only if selling food
        "fire_noc",              # Required only if premises > 500 sq ft
        "trade_license_renewal", # If previously licensed at same address
    ],
    steps=[
        StepDefinition(
            step_id="start",
            description="Clarify the nature of the business and which licenses apply.",
            required_documents=[],
            valid_actions=["assess business type", "what licenses", "clarify requirements", "understand scope", "determine licenses needed"],
            next_steps=["obtain_address_proof", "obtain_municipal_noc"],
        ),
        StepDefinition(
            step_id="obtain_address_proof",
            description="Obtain address proof for the business premises.",
            required_documents=[],
            valid_actions=["address proof", "business address", "utility bill business", "premises proof"],
            next_steps=["obtain_municipal_noc", "apply_trade_license"],
        ),
        StepDefinition(
            step_id="obtain_municipal_noc",
            description=(
                "Apply for No-Objection Certificate from the municipal corporation. "
                "Requires property rent agreement and address proof."
            ),
            required_documents=["property_rent_agreement", "address_proof_business"],
            valid_actions=["municipal noc", "noc", "no objection certificate", "municipality", "corporation"],
            next_steps=["apply_trade_license", "apply_shop_establishment"],
        ),
        StepDefinition(
            step_id="apply_trade_license",
            description=(
                "Apply for a trade license at the municipal corporation. "
                "For small businesses (< 5 employees, turnover < 20L), "
                "this can be a simplified self-certification process."
            ),
            required_documents=["municipal_noc", "address_proof_business", "pan_card"],
            valid_actions=["trade license", "apply trade", "municipal trade", "business license municipality"],
            next_steps=["apply_gst", "apply_shop_establishment"],
            delay_turns=1,
            conditional={"small_business_exemption": "Trade license is optional for sole proprietors below turnover threshold"},
        ),
        StepDefinition(
            step_id="apply_shop_establishment",
            description="Register under the Shops and Establishments Act with local labor office.",
            required_documents=["address_proof_business", "aadhaar_card"],
            valid_actions=["shop establishment", "shops act", "labor registration", "establishment certificate"],
            next_steps=["apply_gst"],
            delay_turns=1,
        ),
        StepDefinition(
            step_id="apply_gst",
            description=(
                "Register for GST if annual turnover exceeds ₹20 lakhs (₹10 lakhs for NE states). "
                "Voluntary registration is allowed below this threshold."
            ),
            required_documents=["pan_card", "aadhaar_card", "address_proof_business", "property_rent_agreement"],
            valid_actions=["gst registration", "gst", "goods and services tax", "gstin", "tax registration"],
            next_steps=["compile_final_submission", "apply_fssai"],
        ),
        StepDefinition(
            step_id="apply_fssai",
            description=(
                "Apply for FSSAI food license if the business sells any food products "
                "(basic registration for small operators, state license for medium). "
                "This step is OPTIONAL and only required for food businesses."
            ),
            required_documents=["aadhaar_card", "address_proof_business"],
            valid_actions=["fssai", "food license", "food safety", "fssai registration", "food business"],
            next_steps=["compile_final_submission"],
            conditional={"food_business_only": "Required only if selling food items"},
        ),
        StepDefinition(
            step_id="compile_final_submission",
            description="Compile all obtained licenses and certificates, fill the final application form.",
            required_documents=["trade_license", "gst_registration_certificate", "shop_establishment_certificate", "municipal_noc"],
            valid_actions=["compile", "final submission", "submit all", "complete application", "final application form"],
            next_steps=["approval_pending"],
        ),
        StepDefinition(
            step_id="approval_pending",
            description=(
                "Final application under review by the municipal authority. "
                "Inspection of premises may be scheduled."
            ),
            required_documents=[],
            valid_actions=["check status", "follow up", "inspection", "await approval", "track application"],
            next_steps=["approved"],
            delay_turns=3,
        ),
        StepDefinition(
            step_id="approved",
            description="Business license approved. All certificates are valid. Business may commence.",
            required_documents=[],
            valid_actions=["confirm", "commence business", "done", "complete"],
            next_steps=[],
            is_terminal=True,
        ),
    ],
    initial_step_id="start",
    terminal_step_ids=["approved"],
    hidden_rules=[
        "Trade license is OPTIONAL for sole proprietors with projected turnover below ₹20 lakhs.",
        "Fire NOC is required only if the premises exceeds 500 sq ft.",
        "FSSAI registration is mandatory only if food items constitute more than 10% of sales.",
        "Shops and Establishments registration can be done entirely online in most states.",
        "GST registration can serve as a substitute address proof for other applications.",
    ],
    max_steps=40,
)


# Registry
TASKS = {
    "passport_application": PASSPORT_TASK,
    "driving_license_renewal": LICENSE_RENEWAL_TASK,
    "business_license_approval": BUSINESS_LICENSE_TASK,
}


def get_task(task_id: str) -> TaskDefinition:
    if task_id not in TASKS:
        raise ValueError(f"Unknown task: {task_id}. Available: {list(TASKS.keys())}")
    return TASKS[task_id]
