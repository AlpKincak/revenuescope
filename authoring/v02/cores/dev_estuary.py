"""v0.2 public development core: F3 (temporal ownership and control), about 950 visible records.

Estuary Logistics Holdings Inc. owns Estuary Freight and Estuary Warehousing. Freight acquires Tidemark Cold Chain on
2026-04-15. Lakehead Haulage moves from Warehousing to Freight on 2026-05-01. Granger Port Terminals is sold on
2026-06-30. Marrow Express merges into the group on 2026-08-01. Estuary holds 40% of Bluecrest Shipping (no control).
Estuary Marine Insurance is unrelated. Boundary deals sit exactly on the effective dates.
"""

from revenuescope.datagen.core import Company, Core, Note, Opp, Owns, Stake, Task

C = [
    Company("elh", "Estuary Logistics Holdings Inc.", industry="logistics", city="Charlotte"),
    Company("efr", "Estuary Freight LLC", industry="logistics", city="Charlotte"),
    Company("ewh", "Estuary Warehousing LLC", industry="logistics", city="Greensboro"),
    Company("tcl", "Tidemark Cold Chain LLC", industry="logistics", city="Savannah"),
    Company("gpt", "Granger Port Terminals Inc.", industry="logistics", city="Norfolk"),
    Company("lhh", "Lakehead Haulage Co.", industry="logistics", city="Knoxville"),
    Company("mrx", "Marrow Express LLC", industry="logistics", city="Richmond"),
    Company("bcs", "Bluecrest Shipping Inc.", industry="logistics", city="Wilmington"),
    Company("emi", "Estuary Marine Insurance Co.", industry="financial", city="Baltimore"),
]
R = [
    Opp("p1", "efr", 72000, "2026-02-03", product="Route Optimizer"),
    Opp("p2", "tcl", 95000, "2026-03-20", product="Fleet Telematics"),
    Opp("p3", "tcl", 41500, "2026-04-15", product="Quality Monitor"),
    Opp("p4", "gpt", 88000, "2026-03-10", product="Capacity Planner"),
    Opp("p5", "gpt", 36000, "2026-07-02", product="Asset Tracker"),
    Opp("p6", "lhh", 54500, "2026-03-05", product="Route Optimizer"),
    Opp("p7", "lhh", 29000, "2026-06-12", product="Shift Planner"),
    Opp("p8", "mrx", 63000, "2026-07-20", product="Demand Forecasting"),
    Opp("p9", "mrx", 47500, "2026-08-01", product="Fleet Telematics"),
    Opp("p10", "bcs", 110000, "2026-05-25", product="Supplier Risk"),
    Opp("p11", "ewh", 58000, "2026-01-14", product="Inventory Insights"),
    Opp("p12", "elh", 125000, "2026-09-02", product="Executive Dashboards"),
    Opp("p13", "emi", 39500, "2026-04-08", product="Claims Triage"),
    Opp("p14", "efr", 66000, "2026-02-20", status="closed_lost", product="Pricing Engine"),
    Opp("p15", "tcl", 52000, "2026-05-15", status="closed_won", product="Predictive Maintenance"),
]

COMMON = (
    "Reporting date 2026-10-01. Include only opportunities with status open. Metric: ACV of open pipeline in USD "
    "cents. A company's deals are attributed by the opportunity's account (its end customer). Control means owning "
    "more than 50%; a minority stake does not give control. The finance ownership registers and corporate "
    "transactions are the system of record for ownership. An ownership change takes effect on the effective or "
    "completion date in the transaction record: the new owner owns the company from and including that date, and the "
    "previous owner no longer does from that date. A merger into the group counts as an acquisition from its "
    "completion date."
)
OPEN = {"record_types": ["opportunity"], "status_in": ["open"]}

CORE = Core(
    name="estuary", family="F3", reporting_date="2026-10-01",
    title="Estuary Logistics Holdings (v0.2 development, temporal ownership)",
    description="Acquisition, intra-group transfer, divestiture and merger with boundary-dated deals, a minority "
                "stake and a look-alike, in a world of about 950 records.",
    companies=tuple(C), records=tuple(R),
    owns=(Owns("elh", "efr"), Owns("elh", "ewh"), Owns("efr", "tcl", start="2026-04-15"),
          Owns("elh", "gpt", end="2026-06-30"), Owns("ewh", "lhh", end="2026-05-01"),
          Owns("efr", "lhh", start="2026-05-01"), Owns("elh", "mrx", start="2026-08-01", how="merger")),
    stakes=(Stake("elh", "bcs", 40),),
    notes=(
        Note("#sales-na", "Daniel Brennan", "2026-04-16",
             "Tidemark is officially part of Estuary Freight as of yesterday, April 15.",
             states=(("owns", "efr", "tcl"),)),
        Note("#rev-ops", "Mei Chen", "2026-04-28",
             "Reorg note: Lakehead Haulage moves from Warehousing to Freight on May 1. Same group, new division."),
        Note("#sales-na", "Daniel Brennan", "2026-07-01",
             "Granger Port Terminals was sold yesterday. {p5:id} is now a deal with an outside company."),
        Note("#sales-na", "Mei Chen", "2026-05-27",
             "{bcs} is not ours to roll up: Estuary has a 40% stake, nothing more."),
        Note("#rev-ops", "Mei Chen", "2026-04-09",
             "{emi} is an insurer that happens to share the name. Unrelated to the logistics group."),
    ),
    tasks=(
        Task("t01", 1,
             "Report the open pipeline of Estuary Warehousing LLC itself: include an open opportunity only if its "
             "account is Estuary Warehousing LLC, not any company it owns or used to own. " + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "ewh", "role": "end_customer", "as_of": "reporting_date",
                                                 "traverse_ownership": False}}},
             ("p11",),
             "Only the warehousing inventory deal is booked on Estuary Warehousing itself; Lakehead's deals belong to "
             "Lakehead."),
        Task("t02", 3,
             "Report the Estuary group's open pipeline under CURRENT ownership: include an open opportunity if its "
             "account is Estuary Logistics Holdings Inc. or a company it controls directly or indirectly on the "
             "reporting date (2026-10-01). " + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "elh", "role": "end_customer", "as_of": "reporting_date"}}},
             ("p1", "p2", "p3", "p6", "p7", "p8", "p9", "p11", "p12"),
             "On 2026-10-01 the group is Holdings, Freight, Warehousing, Tidemark, Lakehead and Marrow. Granger was "
             "sold on 2026-06-30, Bluecrest is a 40% stake and Estuary Marine is unrelated."),
        Task("t03", 4,
             "Report the Estuary group's open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its "
             "account was Estuary Logistics Holdings Inc. or a company it controlled directly or indirectly on the "
             "opportunity's creation date. " + COMMON,
             {**OPEN, "predicate": {"in_scope": {"anchor": "elh", "role": "end_customer", "as_of": "created_date"}}},
             ("p1", "p3", "p4", "p6", "p7", "p9", "p11", "p12"),
             "p2 (Tidemark, 2026-03-20) and p8 (Marrow, 2026-07-20) predate their acquisitions; p3 and p9 fall on the "
             "completion dates and count. p4 (Granger, 2026-03-10) was created while Granger was owned; p5 was "
             "created after the sale."),
    ),
    industry="logistics", background_records=900, brand_tokens=("Estuary",), lookalike_rate=0.05,
)
