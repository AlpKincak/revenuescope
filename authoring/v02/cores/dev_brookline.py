"""v0.2 public development core: F1 (hierarchy and roles), about 150 visible records.

Brookline Health Partners Inc. controls a shared-services company that signs and pays for deals deployed at its
clinics, a clinics holding company with two clinics, and an imaging center bought through an authorised reseller.
Brookline Shared Services also purchases for an independently owned practice it manages (not a group company).
Brookline holds a 25% minority stake in Brookline Dental Group; Brookline Veterinary Hospital is unrelated.
"""

from revenuescope.datagen.core import Company, Core, Note, Opp, Owns, Resells, Stake, Task

C = [
    Company("bhp", "Brookline Health Partners Inc.", industry="healthcare", city="Columbus"),
    Company("bss", "Brookline Shared Services LLC", industry="healthcare", city="Columbus"),
    Company("bcl", "Brookline Clinics LLC", industry="healthcare", city="Columbus"),
    Company("bnc", "Brookline North Clinic LLC", industry="healthcare", city="Dublin, OH"),
    Company("bsc", "Brookline South Clinic LLC", industry="healthcare", city="Grove City"),
    Company("bim", "Brookline Imaging Center LLC", industry="healthcare", city="Westerville"),
    Company("bdg", "Brookline Dental Group Inc.", industry="healthcare", city="Cincinnati"),
    Company("bvt", "Brookline Veterinary Hospital Inc.", industry="healthcare", city="Toledo"),
    Company("rfp", "Ridgefield Family Practice PC", industry="healthcare", city="Hilliard"),
    Company("cws", "Carrow Health Supply Inc.", industry="healthcare", city="Dayton", account_type="partner"),
]

R = [
    Opp("o1", "bnc", 84000, "2026-05-12", bill_to="bss", product="Patient Flow"),
    Opp("o2", "bsc", 46500, "2026-06-03", product="Shift Planner"),
    Opp("o3", "bim", 62000, "2026-04-20", bill_to="cws", product="Asset Tracker"),
    Opp("o4", "bss", 38000, "2026-07-15", product="Spend Analytics"),
    Opp("o5", "bcl", 55000, "2026-03-02", status="closed_won", product="Executive Dashboards"),
    Opp("o6", "bdg", 71000, "2026-05-28", product="Patient Flow"),
    Opp("o7", "bvt", 29500, "2026-06-18", product="Shift Planner"),
    Opp("o8", "bhp", 120000, "2026-08-04", product="Data Platform Seats"),
    Opp("o9", "bnc", 33500, "2026-08-21", product="Claims Triage"),
    Opp("o10", "bsc", 41000, "2026-02-10", status="closed_lost", bill_to="bss", product="Workforce Scheduler"),
    Opp("o11", "rfp", 57500, "2026-06-25", bill_to="bss", product="Patient Flow"),
]

COMMON = (
    "Reporting date 2026-10-01. Include only opportunities with status open. Metric: ACV of open pipeline in USD "
    "cents. Count each underlying opportunity once, even if it is recorded more than once. 'Brookline group' means "
    "Brookline Health Partners Inc. and every company it controls directly or indirectly on the reporting date; "
    "control means owning more than 50%, as recorded in the finance ownership registers and corporate transactions, "
    "which are the system of record for ownership. A minority stake (50% or less) does not give control, and a "
    "company that Brookline only manages or supplies is not a group company. The end customer is the company where "
    "the product is deployed; the contracting party is the company that signs and is billed, which can differ from "
    "the end customer."
)
GROUP_EC = {"in_scope": {"anchor": "bhp", "role": "end_customer", "as_of": "reporting_date"}}
GROUP_CP = {"in_scope": {"anchor": "bhp", "role": "contracting_party", "as_of": "reporting_date"}}
OPEN = {"record_types": ["opportunity"], "status_in": ["open"]}

CORE = Core(
    name="brookline", family="F1", reporting_date="2026-10-01",
    title="Brookline Health Partners (v0.2 development, hierarchy and roles)",
    description="Three-level healthcare group with a shared-services purchasing company, a reseller-billed deal, a "
                "managed but independent practice and a minority-stake look-alike.",
    companies=tuple(C), records=tuple(R),
    owns=(Owns("bhp", "bss"), Owns("bhp", "bcl"), Owns("bcl", "bnc"), Owns("bcl", "bsc"), Owns("bhp", "bim")),
    stakes=(Stake("bhp", "bdg", 25),),
    resells=(Resells("cws", "bim"),),
    notes=(
        Note("#deal-desk", "Priya Patel", "2026-05-14",
             "{o1:id}: {bss} signs and pays for the {bnc} rollout. Shared Services is Brookline's central purchasing "
             "company.", states=(("role", "o1"),)),
        Note("#partners", "Tom Novak", "2026-04-22",
             "{cws} places the order for {bim} on {o3:id} under its reseller agreement.", states=(("role", "o3"),)),
        Note("#sales-na", "Priya Patel", "2026-06-27",
             "{rfp} is not part of Brookline. Brookline Shared Services runs their purchasing under a management "
             "services agreement and signs {o11:id}, but the practice is independently owned.",
             states=(("role", "o11"),)),
        Note("#sales-na", "Tom Novak", "2026-06-01",
             "{bdg} is its own dental group; Brookline only holds a minority stake in it."),
        Note("#sales-na", "Priya Patel", "2026-06-19",
             "{bvt} is a veterinary hospital with a similar name. No relation to Brookline Health Partners."),
    ),
    tasks=(
        Task("t01", 1,
             "Report the open pipeline of Brookline North Clinic LLC itself as end customer: include an open "
             "opportunity only if the product is deployed at Brookline North Clinic LLC, not at any other company. "
             + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "bnc", "role": "end_customer", "as_of": "reporting_date",
                                                 "traverse_ownership": False}}},
             ("o1", "o9"),
             "Brookline North Clinic is the end customer of o1 (billed to Shared Services) and o9; no other open deal "
             "is deployed there."),
        Task("t02", 3,
             "Report the Brookline group's END-CUSTOMER open pipeline: include an open opportunity if its end customer "
             "is a Brookline group company on the reporting date, whoever the contracting party is. " + COMMON,
             {**OPEN, "predicate": GROUP_EC},
             ("o1", "o2", "o3", "o4", "o8", "o9"),
             "Group: Brookline Health Partners, Shared Services, Clinics, North and South clinics, Imaging Center. The "
             "dental group (25% stake), the veterinary hospital and the managed Ridgefield practice are outside. "
             "o5 is closed won and o10 closed lost."),
        Task("t03", 4,
             "Report the Brookline group's CONTRACTING-PARTY open pipeline: include an open opportunity if the "
             "company that signs and is billed is a Brookline group company on the reporting date, wherever the "
             "product is deployed. " + COMMON,
             {**OPEN, "predicate": GROUP_CP},
             ("o1", "o2", "o4", "o8", "o9", "o11"),
             "Shared Services signs o1 and the Ridgefield deal o11, so both count; the Imaging Center deal o3 is "
             "signed by the reseller Carrow and drops out."),
    ),
    industry="healthcare", background_records=150, brand_tokens=("Brookline",), lookalike_rate=0.08,
)
