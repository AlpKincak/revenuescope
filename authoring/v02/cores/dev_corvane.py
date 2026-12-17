"""v0.2 public development core: F5 (identity and records) with a channel feature, about 950 visible records.

Corvane Retail Group plc owns Corvane Home Stores (which owns Corvane Grocers) and Corvane Fashion Outlets, renamed
from Brindle Fashion Outlets on 2026-03-01 (CRM still uses the old name). Corvane Grocers has two CRM accounts and one
deal entered twice. Halden Markets is acquired on 2026-06-01 and Penrose Pet Supplies sold on 2026-02-01, but the CRM
hierarchy was last reviewed on 2026-01-20 and is stale. Northway Retail Systems resold to Corvane Grocers from
2026-02-01 until 2026-09-01. A franchisee and a look-alike use the Corvane name.
"""

from revenuescope.datagen.core import Company, Core, Franchise, Note, Opp, Owns, Resells, Task

C = [
    Company("crg", "Corvane Retail Group plc", industry="retail", city="Leeds", country="UK"),
    Company("chs", "Corvane Home Stores Ltd", industry="retail", city="Leeds", country="UK"),
    Company("cfo", "Corvane Fashion Outlets Ltd", crm=("Brindle Fashion Outlets",), industry="retail", city="Bradford",
            country="UK", former_names=(("Brindle Fashion Outlets Ltd", "2026-03-01"),)),
    Company("cgo", "Corvane Grocers Ltd", crm=("Corvane Grocers", "Corvane Grocers (Leeds)"), industry="retail",
            city="Leeds", country="UK"),
    Company("hlm", "Halden Markets Ltd", industry="retail", city="Huddersfield", country="UK"),
    Company("ppt", "Penrose Pet Supplies Ltd", industry="retail", city="Wakefield", country="UK"),
    Company("cek", "Corvane Express Kendal Ltd", industry="retail", city="Kendal", country="UK"),
    Company("cme", "Corvane Marine Engineering Ltd", industry="manufacturing", city="Hull", country="UK"),
    Company("nrs", "Northway Retail Systems Ltd", industry="technology", city="Manchester", country="UK",
            account_type="partner"),
]
R = [
    Opp("q1", "crg", 140000, "2026-04-02", product="Executive Dashboards"),
    Opp("q2", "chs", 76000, "2026-05-19", product="Store Ops Suite"),
    Opp("q3", "cfo", 58500, "2026-02-11", product="Demand Forecasting"),
    Opp("q4", "cfo", 33000, "2026-07-08", product="Loyalty Insights"),
    Opp("q5", "cgo", 91000, "2026-03-14", product="Inventory Insights", duplicate=True),
    Opp("q6", "cgo", 45500, "2026-06-30", product="Shift Planner", account=1),
    Opp("q7", "cgo", 67000, "2026-04-22", bill_to="nrs", product="Pricing Engine"),
    Opp("q8", "hlm", 82500, "2026-06-18", product="Store Ops Suite"),
    Opp("q9", "hlm", 39000, "2026-03-03", product="Margin Explorer"),
    Opp("q10", "ppt", 72000, "2026-05-06", product="Demand Forecasting"),
    Opp("q11", "cek", 27500, "2026-05-21", product="Store Ops Suite"),
    Opp("q12", "cme", 49000, "2026-06-09", product="Predictive Maintenance"),
    Opp("q13", "chs", 45500, "2026-03-28", status="closed_won", product="Workforce Scheduler"),
]

COMMON = (
    "Reporting date 2026-10-01. Include only opportunities with status open. Metric: ACV of open pipeline in USD "
    "cents. Count each underlying opportunity once, even if it is recorded more than once or under more than one "
    "account. A renamed company is the same company under its new name. 'Corvane group' means Corvane Retail Group "
    "plc and every company it controls (owns more than 50% of) directly or indirectly. The finance ownership "
    "registers and corporate transactions are the system of record for ownership; the CRM account hierarchy may be "
    "out of date. An acquisition or sale takes effect on its completion or effective date, from and including that "
    "date. Franchisees that use the Corvane name are independently owned and are not group companies. The end "
    "customer is the company where the product is deployed; the contracting party is the company that signs and is "
    "billed."
)
OPEN = {"record_types": ["opportunity"], "status_in": ["open"]}

CORE = Core(
    name="corvane", family="F5", reporting_date="2026-10-01",
    title="Corvane Retail Group (v0.2 development, identity and records)",
    description="Rename with a stale CRM name, duplicate accounts and deals, a stale CRM hierarchy against the finance "
                "system of record, a time-bounded reseller, a franchisee and a look-alike.",
    companies=tuple(C), records=tuple(R),
    owns=(Owns("crg", "chs"), Owns("crg", "cfo"), Owns("chs", "cgo"), Owns("crg", "hlm", start="2026-06-01"),
          Owns("crg", "ppt", end="2026-02-01")),
    resells=(Resells("nrs", "cgo", start="2026-02-01", end="2026-09-01"),),
    franchises=(Franchise("crg", "cek", "Corvane Express", "2025-04-01"),),
    notes=(
        Note("#sales-emea", "Laura Hughes", "2026-03-02",
             "FYI Brindle Fashion Outlets is now Corvane Fashion Outlets. CRM still has the old name; same company.",
             states=(("identity", "cfo"),)),
        Note("#rev-ops", "Kofi Mensah", "2026-07-03",
             "{cgo} has two CRM accounts ({cgo:id} and the Leeds one). Merge pending; same legal entity."),
        Note("#partners", "Laura Hughes", "2026-04-23",
             "{q7:id} is placed by {nrs} under its reseller agreement for Corvane Grocers.", states=(("role", "q7"),)),
        Note("#sales-emea", "Kofi Mensah", "2026-06-02", "Halden Markets joined Corvane yesterday.",
             states=(("owns", "crg", "hlm"),)),
        Note("#sales-emea", "Laura Hughes", "2026-05-22",
             "{cek} is a Corvane Express franchise. Independently owned, not a Corvane company."),
    ),
    tasks=(
        Task("t01", 2,
             "Report the open pipeline of the Corvane Home Stores division: Corvane Home Stores Ltd and every company "
             "it controls directly or indirectly on the reporting date, by end customer, whoever the contracting "
             "party is. " + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "chs", "role": "end_customer", "as_of": "reporting_date"}}},
             ("q2", "q5", "q6", "q7"),
             "Home Stores and Corvane Grocers. Grocers deals sit under two CRM accounts and q5 is entered twice (count "
             "once); q7 is billed to Northway but deployed at Grocers."),
        Task("t02", 3,
             "Report the Corvane group's END-CUSTOMER open pipeline under CURRENT ownership: include an open "
             "opportunity if its end customer is a Corvane group company on the reporting date, whoever the "
             "contracting party is. " + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "crg", "role": "end_customer", "as_of": "reporting_date"}}},
             ("q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9"),
             "Group on 2026-10-01: Retail Group, Home Stores, Fashion Outlets (formerly Brindle), Grocers and Halden "
             "(acquired 2026-06-01, missing from the stale CRM hierarchy). Penrose was sold on 2026-02-01 although "
             "CRM still shows it under Corvane."),
        Task("t03", 4,
             "Report the Corvane group's DIRECT open pipeline under OWNERSHIP AT CREATION: include an open opportunity "
             "only if, on the opportunity's creation date, its end customer was a Corvane group company AND its "
             "contracting party was a Corvane group company (deals placed through a reseller are excluded). "
             + COMMON,
             {**OPEN, "predicate": {"all": [
                 {"in_scope": {"anchor": "crg", "role": "end_customer", "as_of": "created_date"}},
                 {"channel": {"kind": "direct", "anchor": "crg", "as_of": "created_date"}}]}},
             ("q1", "q2", "q3", "q4", "q5", "q6", "q8"),
             "q7 is placed by Northway (indirect); q9 (Halden, 2026-03-03) predates the acquisition; Penrose q10 was "
             "created after the sale."),
    ),
    crm_hierarchy_date="2026-01-20",
    industry="retail", background_records=900, brand_tokens=("Corvane",), lookalike_rate=0.05,
    extras={"country": "UK"},
)
