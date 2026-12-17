"""Authoring DSL for v0.2 world cores (ADR-0007; semantics limited by docs/v02/SEMANTICS.md).

A core module defines ``CORE = Core(...)``. Keys are short author-chosen names; canonical and visible IDs are assigned
by the generator. Money is written in whole US dollars and stored in cents. Dates are ``YYYY-MM-DD``; validity is
half-open ``[start, end)`` with ``None`` meaning unbounded, as everywhere in RevenueScope.

What a core may express (and nothing else):
* ``Owns``: majority control (percent > 50) with dates; ``Stake``: a minority stake (<= 50), visible-only decoy;
* ``Resells``: a single-hop authorised-reseller relation with dates;
* ``Franchise``: an independently owned brand licensee, visible-only decoy;
* companies with former names (renames), duplicate CRM accounts, a stale CRM hierarchy (``Core.crm_hierarchy_date``);
* opportunities (optionally billed to another company, optionally entered twice in CRM), renewals, order forms and
  amendments (incremental or replacement) under agreements;
* Slack notes with ``{key}`` (display name) and ``{key:id}`` (primary visible ID) placeholders that may state facts;
* three tasks per world with ``rule_spec`` over company/agreement keys and a hand-written expected answer.
"""

import re
from dataclasses import dataclass, field

AUTO = "auto"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FAMILIES = {"F1": "commercial", "F2": "commercial", "F3": "temporal", "F4": "contracts", "F5": "commercial"}
LEGAL_SUFFIXES = (" Pty Ltd", " Ltd.", " Ltd", " plc", " PLC", " GmbH", " AG", " Inc.", " Inc", " LLC", " L.L.C.",
                  " Corp.", " Corporation", " Co.", " S.A.", " SAS", " B.V.", " N.V.", " LLP", " LP", " PC")


def short_name(legal_name: str) -> str:
    name = legal_name
    for suffix in LEGAL_SUFFIXES:
        if name.endswith(suffix):
            name = name[: -len(suffix)].rstrip(",")
            break
    return name


@dataclass(frozen=True)
class Company:
    key: str
    legal_name: str
    crm: tuple | str = AUTO          # AUTO: one account named short_name(legal_name); (): none; names: first is primary
    industry: str = ""
    city: str = ""
    country: str = "US"
    account_type: str = "customer"   # customer | partner | prospect
    crm_parent: str | None = AUTO    # AUTO: owner on Core.crm_hierarchy_date (or the reporting date)
    former_names: tuple = ()         # ((former legal name, effective date of the change), ...)
    crm_note: str = ""

    def crm_names(self) -> tuple:
        if self.crm == AUTO:
            return (short_name(self.legal_name),)
        return (self.crm,) if isinstance(self.crm, str) else tuple(self.crm)


@dataclass(frozen=True)
class Owns:
    parent: str
    child: str
    start: str | None = None
    end: str | None = None
    percent: int = 100
    how: str = "acquisition"          # how a dated start happened: acquisition | merger | incorporation


@dataclass(frozen=True)
class Stake:
    holder: str
    company: str
    percent: int                      # <= 50: a minority, non-controlling stake (no owns fact)


@dataclass(frozen=True)
class Resells:
    reseller: str
    customer: str
    start: str | None = None
    end: str | None = None


@dataclass(frozen=True)
class Franchise:
    franchisor: str
    franchisee: str
    brand: str
    start: str


@dataclass(frozen=True)
class Agreement:
    key: str
    customer: str
    number: str
    title: str
    created: str


@dataclass(frozen=True)
class Opp:
    key: str
    customer: str                     # end customer (deploys)
    acv: int
    created: str
    status: str = "open"
    bill_to: str | None = None        # contracting party when different from the end customer
    product: str = ""
    stage: str | None = None
    account: int = 0                  # index of the customer's CRM account the deal sits under
    duplicate: bool = False           # entered twice in CRM (two aliases of one record)
    booking: bool | str = AUTO        # finance booking draft; AUTO: always when bill_to is set, else by chance
    text: str = ""


@dataclass(frozen=True)
class Renewal:
    key: str
    agreement: str
    acv: int
    created: str
    term_start: str
    term_end: str
    status: str = "open"
    text: str = ""


@dataclass(frozen=True)
class OrderForm:
    key: str
    agreement: str
    value: int
    start: str
    end: str
    created: str
    status: str = "signed"
    text: str = ""


@dataclass(frozen=True)
class Amendment:
    key: str
    agreement: str
    value: int
    start: str
    end: str
    created: str
    status: str = "signed"
    kind: str = "incremental"         # incremental | replacement
    replaces: str | None = None       # replacement: key of the order form or amendment it replaces from ``start``
    text: str = ""


@dataclass(frozen=True)
class Note:
    channel: str
    author: str
    date: str
    text: str
    states: tuple = ()                # facts this note fully states: ("owns", parent, child) | ("resells", r, c) |
                                      # ("role", opp) | ("identity", company)


@dataclass(frozen=True)
class Task:
    suffix: str
    difficulty: int
    objective: str
    rule: dict
    expected: tuple
    rationale: str
    metric: str = "open_pipeline_acv"
    date_basis: str = "current_as_of"   # derived from the rule by the builder; "at_creation" here must agree


@dataclass(frozen=True)
class Core:
    name: str
    family: str                       # F1..F5 (ADR-0007); the public enum is derived
    title: str
    description: str
    reporting_date: str
    companies: tuple
    tasks: tuple
    owns: tuple = ()
    stakes: tuple = ()
    resells: tuple = ()
    franchises: tuple = ()
    agreements: tuple = ()
    records: tuple = ()
    notes: tuple = ()
    allowed_record_types: tuple = ("opportunity",)
    register_date: str = "2026-01-01"
    crm_hierarchy_date: str | None = None   # a stale CRM hierarchy snapshot date (F5); None = current
    industry: str = "general"
    background_records: int = 500           # approximate visible size of the whole world
    lookalike_rate: float = 0.06            # share of background companies named like a core brand
    brand_tokens: tuple = ()                 # core brand words used for background look-alikes
    extras: dict = field(default_factory=dict)

    @property
    def public_family(self) -> str:
        return FAMILIES[self.family]

    def check(self) -> list[str]:
        """Static checks of a core before rendering."""
        errors: list[str] = []
        companies = {c.key for c in self.companies}
        agreements = {a.key for a in self.agreements}
        records = {r.key for r in self.records}
        keys = [c.key for c in self.companies] + [a.key for a in self.agreements] + [r.key for r in self.records]
        if len(keys) != len(set(keys)):
            errors.append("keys must be unique across companies, agreements and records")
        if self.family not in FAMILIES:
            errors.append(f"family must be one of {sorted(FAMILIES)}")
        if not re.fullmatch(r"[a-z0-9]+", self.name):
            errors.append("name must be lower-case alphanumeric")

        def date(value, label, nullable=True):
            if value is None and nullable:
                return
            if not isinstance(value, str) or not DATE.match(value):
                errors.append(f"{label}: bad date {value!r}")

        for c in self.companies:
            if c.crm_parent not in (AUTO, None) and c.crm_parent not in companies:
                errors.append(f"{c.key}: unknown crm_parent {c.crm_parent}")
            for _, when in c.former_names:
                date(when, f"{c.key} former name", nullable=False)
        for o in self.owns:
            if o.parent not in companies or o.child not in companies:
                errors.append(f"owns {o}: unknown company")
            if not 50 < o.percent <= 100:
                errors.append(f"owns {o}: control needs more than 50%")
            date(o.start, f"owns {o.parent}->{o.child}")
            date(o.end, f"owns {o.parent}->{o.child}")
            if o.start and o.end and o.start >= o.end:
                errors.append(f"owns {o}: start must precede end")
        for s in self.stakes:
            if s.holder not in companies or s.company not in companies or not 0 < s.percent <= 50:
                errors.append(f"stake {s}: unknown company or not a minority stake")
        for r in self.resells:
            if r.reseller not in companies or r.customer not in companies:
                errors.append(f"resells {r}: unknown company")
            date(r.start, "resells")
            date(r.end, "resells")
        for f in self.franchises:
            if f.franchisor not in companies or f.franchisee not in companies:
                errors.append(f"franchise {f}: unknown company")
        for a in self.agreements:
            if a.customer not in companies:
                errors.append(f"agreement {a.key}: unknown customer")
            date(a.created, a.key, nullable=False)
        for r in self.records:
            date(r.created, r.key, nullable=False)
            if isinstance(r, Opp):
                if r.customer not in companies or (r.bill_to and r.bill_to not in companies):
                    errors.append(f"{r.key}: unknown company")
                if r.status not in ("open", "closed_won", "closed_lost"):
                    errors.append(f"{r.key}: bad opportunity status")
            elif isinstance(r, Renewal):
                if r.agreement not in agreements or r.status not in ("open", "closed_won", "closed_lost"):
                    errors.append(f"{r.key}: unknown agreement or bad status")
            elif isinstance(r, (OrderForm, Amendment)):
                if r.agreement not in agreements or r.status not in ("signed", "draft", "cancelled"):
                    errors.append(f"{r.key}: unknown agreement or bad status")
                date(r.start, r.key, nullable=False)
                date(r.end, r.key, nullable=False)
                if isinstance(r, Amendment) and (r.kind == "replacement") != (r.replaces is not None):
                    errors.append(f"{r.key}: a replacement amendment names what it replaces, and only it does")
                if isinstance(r, Amendment) and r.replaces is not None and r.replaces not in records:
                    errors.append(f"{r.key}: replaces unknown record")
            else:
                errors.append(f"{r!r}: unknown record kind")
        if len(self.tasks) != 3:
            errors.append("a world has exactly three objectives")
        for t in self.tasks:
            if t.difficulty not in (1, 2, 3, 4) or any(k not in records for k in t.expected):
                errors.append(f"{t.suffix}: bad difficulty or unknown expected record")
        return errors
