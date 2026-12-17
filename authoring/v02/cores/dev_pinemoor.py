"""v0.2 public development core: F4 (contracts and commitments), about 200 visible records.

Pinemoor Hotels Group plc owns Pinemoor Resorts and, from 2026-03-01, Pinemoor Dining (acquired with an order form
signed before the deal closed). The Hotels Platform order form is replaced by an amendment from 2026-09-01; an
incremental amendment stays in effect; a later amendment is still a draft. The Resorts order form expires on the
reporting date and its renewal order form starts that day. A Dining amendment was cancelled. A franchised inn uses
the Pinemoor name but is independently owned; Pinemoor Leisure Centres is unrelated.
"""

from revenuescope.datagen.core import (Agreement, Amendment, Company, Core, Franchise, Note, OrderForm, Owns, Renewal,
                                       Task)

C = [
    Company("phg", "Pinemoor Hotels Group plc", industry="hospitality", city="York", country="UK"),
    Company("prl", "Pinemoor Resorts Ltd", industry="hospitality", city="Harrogate", country="UK"),
    Company("pdl", "Pinemoor Dining Ltd", industry="hospitality", city="Leeds", country="UK"),
    Company("pik", "Pinemoor Inn Keswick Ltd", industry="hospitality", city="Keswick", country="UK"),
    Company("plc", "Pinemoor Leisure Centres Ltd", industry="hospitality", city="Sheffield", country="UK"),
]
A = [
    Agreement("a1", "phg", "MSA-4410", "MSA-4410 Hotels Platform", "2025-06-10"),
    Agreement("a2", "prl", "MSA-4472", "MSA-4472 Resorts Analytics", "2025-09-01"),
    Agreement("a3", "pdl", "MSA-4501", "MSA-4501 Dining Operations", "2025-11-01"),
    Agreement("a4", "pik", "MSA-4533", "MSA-4533 Inn Bookings", "2025-12-01"),
    Agreement("a5", "plc", "MSA-4560", "MSA-4560 Leisure Memberships", "2026-01-15"),
]
R = [
    OrderForm("of1", "a1", 300000, "2025-07-01", "2027-07-01", "2025-06-15"),
    Amendment("am1", "a1", 45000, "2026-02-01", "2027-07-01", "2026-01-20"),
    Amendment("am2", "a1", 340000, "2026-09-01", "2027-07-01", "2026-08-20", kind="replacement", replaces="of1"),
    Amendment("am3", "a1", 25000, "2026-11-01", "2027-07-01", "2026-09-22", status="draft"),
    Renewal("ren1", "a1", 360000, "2026-09-05", "2027-07-01", "2028-07-01"),
    OrderForm("of2", "a2", 120000, "2025-10-01", "2026-10-01", "2025-09-12"),
    Renewal("ren4", "a2", 132000, "2026-06-01", "2026-10-01", "2027-10-01", status="closed_won"),
    OrderForm("of3", "a2", 132000, "2026-10-01", "2027-10-01", "2026-09-10"),
    OrderForm("of4", "a3", 64000, "2025-12-01", "2026-12-01", "2025-11-10"),
    Amendment("am5", "a3", 22000, "2026-06-01", "2026-12-01", "2026-05-10"),
    Amendment("am4", "a3", 18000, "2026-07-01", "2026-12-01", "2026-06-20", status="cancelled"),
    Renewal("ren2", "a3", 70000, "2026-09-15", "2026-12-01", "2027-12-01"),
    OrderForm("of5", "a4", 38000, "2026-01-01", "2027-01-01", "2025-12-05"),
    Renewal("ren3", "a4", 95000, "2026-08-28", "2027-01-01", "2028-01-01"),
    OrderForm("of6", "a5", 56000, "2026-02-01", "2027-02-01", "2026-01-20"),
]

GROUP = (
    "'Pinemoor group' means Pinemoor Hotels Group plc and every company it controls (owns more than 50% of) directly "
    "or indirectly; the finance ownership registers and corporate transactions are the system of record for "
    "ownership, and an acquisition counts from and including its completion date. Franchisees that use the Pinemoor "
    "brand are independently owned and are not group companies. A document or renewal belongs to the company named "
    "as the customer of its agreement. Reporting date 2026-10-01."
)
COMMITTED = (
    "Committed ACV is the annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date: a "
    "document is in effect when effective_from is on or before the reporting date and effective_to is after it "
    "(effective_to is exclusive). A replacement amendment replaces the document it names from the amendment's "
    "effective_from, and the replaced document no longer counts from that date; incremental amendments add to the "
    "agreement. Draft and cancelled documents do not count, and renewal opportunities are pipeline, not committed "
    "ACV. Metric: committed ACV in USD cents."
)
DOCS = {"record_types": ["contract_version", "amendment"], "status_in": ["signed"]}
IN_FORCE = [{"active_on": "reporting_date"}, {"not": {"superseded_on": "reporting_date"}}]

CORE = Core(
    name="pinemoor", family="F4", reporting_date="2026-10-01",
    title="Pinemoor Hotels Group (v0.2 development, contracts)",
    description="Replacement and incremental amendments, an expiry on the reporting date, drafts, a cancellation, "
                "renewals, an acquisition with a pre-acquisition order form and a franchise decoy.",
    companies=tuple(C), agreements=tuple(A), records=tuple(R),
    owns=(Owns("phg", "prl"), Owns("phg", "pdl", start="2026-03-01")),
    franchises=(Franchise("phg", "pik", "Pinemoor", "2024-05-01"),),
    notes=(
        Note("#renewals", "Grace Clarke", "2026-08-21",
             "{am2:id} restates the whole Hotels Platform order form at the new price from 1 September. The original "
             "order form {of1:id} stops counting from that date; the analytics add-on amendment {am1:id} carries on."),
        Note("#deal-desk", "Omar Haddad", "2026-03-04",
             "{pdl} joined Pinemoor on 1 March. Their existing order form {of4:id} was signed before the deal closed.",
             states=(("owns", "phg", "pdl"),)),
        Note("#partners", "Grace Clarke", "2026-02-11",
             "Reminder: {pik} is a franchised inn using the Pinemoor name. It is independently owned."),
        Note("#renewals", "Omar Haddad", "2026-06-24", "Dining cancelled amendment {am4:id}; please ignore it."),
    ),
    tasks=(
        Task("t01", 2,
             "Report the Pinemoor group's open RENEWAL pipeline: the ACV of renewal opportunities with status open "
             "whose agreement's customer is a Pinemoor group company on the reporting date. Order forms and "
             "amendments are not pipeline. Metric: open pipeline ACV in USD cents. " + GROUP,
             {"record_types": ["renewal"], "status_in": ["open"],
              "predicate": {"in_scope": {"anchor": "phg", "role": "end_customer", "as_of": "reporting_date"}}},
             ("ren1", "ren2"),
             "Open renewals for the Hotels Platform and Dining agreements. The Resorts renewal is closed won and the "
             "franchised inn is not a group company."),
        Task("t02", 3,
             "Report the Pinemoor group's committed ACV on the reporting date: signed order forms and signed "
             "amendments in effect on the reporting date, under agreements whose customer is a Pinemoor group "
             "company on the reporting date. " + COMMITTED + " " + GROUP,
             {**DOCS, "predicate": {"all": [{"in_scope": {"anchor": "phg", "role": "end_customer",
                                                          "as_of": "reporting_date"}}, *IN_FORCE]}},
             ("am1", "am2", "of3", "of4", "am5"),
             "Hotels: of1 is replaced by am2 from 2026-09-01; am1 stays; am3 is a draft. Resorts: of2 expires on "
             "2026-10-01 (exclusive) and of3 starts that day. Dining: of4 and am5 count; am4 is cancelled. The "
             "franchise and Leisure Centres are outside the group."),
        Task("t03", 4,
             "Report the committed ACV the Pinemoor group BOOKED AS A GROUP: signed order forms and signed amendments "
             "in effect on the reporting date, counting a document only if its agreement's customer was a Pinemoor "
             "group company on the document's creation date. " + COMMITTED + " " + GROUP,
             {**DOCS, "predicate": {"all": [{"in_scope": {"anchor": "phg", "role": "end_customer",
                                                          "as_of": "created_date"}}, *IN_FORCE]}},
             ("am1", "am2", "of3", "am5"),
             "Same documents as the committed view except the Dining order form of4, created on 2025-11-10 before "
             "the 2026-03-01 acquisition."),
    ),
    allowed_record_types=("contract_version", "amendment", "renewal"),
    industry="hospitality", background_records=150, brand_tokens=("Pinemoor",), lookalike_rate=0.06,
    extras={"country": "UK"},
)
