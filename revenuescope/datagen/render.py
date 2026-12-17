"""Render canonical facts (core + background) into a canonical world, model-visible app records, the private ID map
and a provenance map (fact -> alternative sets of visible records that state it).

Canonical IDs (E###, D###) and visible IDs are assigned from the seed in shuffled order, so neither numbering nor
record order correlates with answer membership.
"""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from revenuescope.data import io

from . import vocab
from .core import AUTO, Agreement, Amendment, Company, Core, Opp, OrderForm, Renewal, short_name
from .rng import Rng

PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)(?::(id|legal))?\}")


def _d(text: str) -> date:
    return date.fromisoformat(text)


def valid_on(start: str | None, end: str | None, day: str) -> bool:
    return (start is None or start <= day) and (end is None or day < end)


@dataclass
class Model:
    """Core and background facts together; ``origin`` says which side each key came from."""
    core: Core
    companies: list
    owns: list
    stakes: list
    resells: list
    franchises: list
    agreements: list
    records: list
    notes: list
    reps: list
    origin: dict = field(default_factory=dict)

    @classmethod
    def merge(cls, core: Core, bg) -> "Model":
        model = cls(core, list(core.companies) + bg.companies, list(core.owns) + bg.owns, list(core.stakes) + bg.stakes,
                    list(core.resells) + bg.resells, list(core.franchises) + bg.franchises,
                    list(core.agreements) + bg.agreements, list(core.records) + bg.records,
                    list(core.notes) + bg.notes, bg.reps)
        for item in list(core.companies) + list(core.agreements) + list(core.records):
            model.origin[item.key] = "core"
        for item in bg.companies + bg.agreements + bg.records:
            if item.key in model.origin:
                raise ValueError(f"background key collides with core key {item.key}")
            model.origin[item.key] = "background"
        return model


@dataclass
class Rendered:
    world: dict
    visible: list
    id_map: dict                 # local id -> canonical id
    provenance: dict             # fact -> list of frozensets of local ids
    origin: dict                 # local id -> "core" | "background"
    canonical: dict              # author key -> canonical id
    primary: dict                # author key -> primary local id
    display: dict                # author key -> display name


class Renderer:
    def __init__(self, model: Model, rng: Rng):
        self.m, self.core, self.rng = model, model.core, rng
        self.reporting = model.core.reporting_date
        self.companies = {c.key: c for c in model.companies}
        self.agreements = {a.key: a for a in model.agreements}
        self.records = {r.key: r for r in model.records}
        self.visible: list[dict] = []
        self.id_map: dict[str, str] = {}
        self.provenance: dict = {}
        self.origin: dict[str, str] = {}
        self.used_ids: set[str] = set()
        self.primary: dict[str, str] = {}
        self.display: dict[str, str] = {}
        self.crm_accounts: dict[str, list[str]] = {}
        self.le: dict[str, str] = {}
        ids = self.rng.fork("canonical")
        entity_keys = ids.shuffle([c.key for c in model.companies] + [a.key for a in model.agreements])
        record_keys = ids.shuffle([r.key for r in model.records])
        if len(entity_keys) > 999 or len(record_keys) > 999:
            raise ValueError("canonical IDs are limited to 999 entities and 999 records")
        self.canonical = {k: f"E{i:03d}" for i, k in enumerate(entity_keys, 1)}
        self.canonical.update({k: f"D{i:03d}" for i, k in enumerate(record_keys, 1)})
        self.owner_of = {c.key: model.reps[self.rng.below(len(model.reps))] for c in model.companies}

    # ---- utilities -------------------------------------------------------------------------------------------
    def local(self, app: str, prefix: str) -> str:
        while True:
            rid = f"{app}:{prefix}_{self.rng.token(6)}"
            if rid not in self.used_ids:
                self.used_ids.add(rid)
                return rid

    def stamp(self, day: str) -> str:
        return f"{day}T{self.rng.between(8, 18):02d}:{self.rng.between(0, 59):02d}:00Z"

    def add(self, rid: str, record_type: str, title: str, text: str, fields: dict, day: str, origin: str,
            canonical_key: str | None = None) -> str:
        self.visible.append({"record_id": rid, "app": rid.split(":", 1)[0], "record_type": record_type, "title": title,
                             "text": text, "fields": fields, "created_at": self.stamp(day)})
        self.origin[rid] = origin
        if canonical_key is not None:
            self.id_map[rid] = self.canonical[canonical_key]
        return rid

    def state(self, fact: tuple, records: set[str]) -> None:
        alternatives = self.provenance.setdefault(fact, [])
        if frozenset(records) not in alternatives:
            alternatives.append(frozenset(records))

    def owner_on(self, child: str, day: str) -> str | None:
        for o in self.m.owns:
            if o.child == child and valid_on(o.start, o.end, day):
                return o.parent
        return None

    def top(self, key: str, day: str) -> str:
        seen = set()
        while (parent := self.owner_on(key, day)) is not None and parent not in seen:
            seen.add(key)
            key = parent
        return key

    def origin_of(self, key: str) -> str:
        return self.m.origin.get(key, "background")

    def first_seen(self, company: str) -> str:
        days = [r.created for r in self.m.records if getattr(r, "customer", None) == company]
        days += [a.created for a in self.m.agreements if a.customer == company]
        days += [o.start for o in self.m.owns if o.child == company and o.start]
        earliest = min(days + [self.core.register_date])
        return (_d(earliest) - timedelta(days=self.rng.between(20, 400))).isoformat()

    # ---- entities --------------------------------------------------------------------------------------------
    def render_companies(self) -> None:
        hierarchy_day = self.core.crm_hierarchy_date or self.reporting
        for c in self.m.companies:
            origin = self.origin_of(c.key)
            names = c.crm_names()
            self.crm_accounts[c.key] = [self.local("crm", "acct") for _ in names]
            self.le[c.key] = self.local("finance", "le")
            self.display[c.key] = names[0] if names else short_name(c.legal_name)
            self.primary[c.key] = self.crm_accounts[c.key][0] if names else self.le[c.key]
        for c in self.m.companies:
            origin = self.origin_of(c.key)
            parent = self.owner_on(c.key, hierarchy_day) if c.crm_parent == AUTO else c.crm_parent
            parent_id = self.crm_accounts[parent][0] if parent and self.crm_accounts.get(parent) else None
            created = self.first_seen(c.key)
            industry = c.industry.capitalize() if c.industry else "Business"
            for i, (name, rid) in enumerate(zip(c.crm_names(), self.crm_accounts[c.key])):
                text = f"{industry} company, {c.city or 'head office'}."
                if c.crm_note and i == 0:
                    text += f" {c.crm_note}"
                if self.core.crm_hierarchy_date:          # stale-snapshot worlds date every account alike
                    text += f" Account hierarchy last reviewed {hierarchy_day}."
                day = created if i == 0 else (_d(created) + timedelta(days=self.rng.between(30, 300))).isoformat()
                self.add(rid, "account", name, text,
                         {"account_name": name, "account_type": c.account_type, "parent_account": parent_id,
                          "owner": self.owner_of[c.key], "industry": c.industry or "general",
                          "billing_city": c.city or None}, min(day, self.reporting), origin, c.key)
            self.add(self.le[c.key], "legal_entity", c.legal_name, "",
                     {"legal_name": c.legal_name, "crm_account": self.crm_accounts[c.key][0] if c.crm_names() else None,
                      "other_crm_accounts": self.crm_accounts[c.key][1:], "registered_country": c.country},
                     (_d(created) + timedelta(days=1)).isoformat(), origin, c.key)
            identity = {self.le[c.key]}
            if len(c.crm_names()) > 1:
                self.state(("identity", self.canonical[c.key]), identity)
            names_seq = [n for n, _ in c.former_names] + [c.legal_name]
            for i, (old, when) in enumerate(c.former_names):
                rid = self.local("finance", "ncn")
                new = names_seq[i + 1]
                self.add(rid, "name_change_notice", f"Change of name: {old} to {new}",
                         f"{old} ({self.le[c.key]}) changed its registered name to {new} effective {when}. Contracts, "
                         "accounts and records under the former name continue with the same legal entity.",
                         {"legal_entity": self.le[c.key], "former_name": old, "new_name": new, "effective_date": when,
                          "references": [self.le[c.key]]}, when, origin)
                self.state(("identity", self.canonical[c.key]), {rid})
        for a in self.m.agreements:
            rid = self.local("finance", "agr")
            self.primary[a.key] = rid
            self.display[a.key] = a.number
            customer = self.companies[a.customer]
            self.add(rid, "agreement", a.title, f"Master subscription agreement with {customer.legal_name.rstrip('.')}.",
                     {"agreement_number": a.number, "customer": self.le[a.customer], "references": [self.le[a.customer]]},
                     a.created, self.origin_of(a.key), a.key)

    # ---- ownership, channels, franchises ---------------------------------------------------------------------
    def render_ownership(self) -> None:
        reg_day = self.core.register_date
        edge_records: dict = {}
        # registers: one per top-level company holding anything on the register date
        holders = {o.parent for o in self.m.owns if valid_on(o.start, o.end, reg_day)} | {s.holder for s in self.m.stakes}
        tops = sorted({self.top(h, reg_day) for h in holders}, key=lambda k: self.canonical[k])
        for top in tops:
            tree, frontier = {top}, [top]
            while frontier:
                parent = frontier.pop()
                for o in self.m.owns:
                    if o.parent == parent and valid_on(o.start, o.end, reg_day) and o.child not in tree:
                        tree.add(o.child)
                        frontier.append(o.child)
            lines, holdings, refs = [], [], []
            edges = sorted((o for o in self.m.owns if o.parent in tree and valid_on(o.start, o.end, reg_day)),
                           key=lambda o: (self.canonical[o.parent], self.canonical[o.child]))
            stakes = sorted((s for s in self.m.stakes if s.holder in tree),
                            key=lambda s: (self.canonical[s.holder], self.canonical[s.company]))
            for o in edges:
                p, c = self.companies[o.parent], self.companies[o.child]
                lines.append(f"{p.legal_name} ({self.le[o.parent]}) owns {o.percent}% of {c.legal_name} ({self.le[o.child]}).")
                holdings.append({"parent": self.le[o.parent], "subsidiary": self.le[o.child], "percent": o.percent})
                refs += [self.le[o.parent], self.le[o.child]]
            for s in stakes:
                h, c = self.companies[s.holder], self.companies[s.company]
                lines.append(f"{h.legal_name} ({self.le[s.holder]}) holds {s.percent}% of {c.legal_name} "
                             f"({self.le[s.company]}), a non-controlling minority stake.")
                holdings.append({"parent": self.le[s.holder], "subsidiary": self.le[s.company], "percent": s.percent})
                refs += [self.le[s.holder], self.le[s.company]]
            origin = self.origin_of(top)
            rid = self.local("finance", "reg")
            self.add(rid, "ownership_register", f"{self.companies[top].legal_name} - group structure at {reg_day}",
                     " ".join(lines), {"as_of": reg_day, "holdings": holdings, "references": sorted(set(refs))},
                     reg_day, origin)
            for o in edges:
                edge_records.setdefault(o, set()).add(("register", rid))
        # transactions: one per (company, effective date) with any dated control change
        changes: dict = {}
        for o in self.m.owns:
            if o.start:
                changes.setdefault((o.child, o.start), [None, None])[0] = o
            if o.end:
                changes.setdefault((o.child, o.end), [None, None])[1] = o
        for (child, day), (start, end) in sorted(changes.items(), key=lambda kv: (self.canonical[kv[0][0]], kv[0][1])):
            c = self.companies[child]
            target = f"{c.legal_name} ({self.le[child]})"
            prev = (_d(day) - timedelta(days=1)).isoformat()
            if start and end:
                old, new = self.companies[end.parent], self.companies[start.parent]
                same = self.top(end.parent, prev) == self.top(start.parent, prev)
                kind = "intra_group_transfer" if same else "acquisition"
                text = (f"{old.legal_name} ({self.le[end.parent]}) transferred its {end.percent}% holding in {target} to "
                        f"{new.legal_name} ({self.le[start.parent]}). Effective date {day}: {new.legal_name} owns "
                        f"{start.percent}% from and including that date and {old.legal_name} no longer does."
                        if same else
                        f"{new.legal_name} ({self.le[start.parent]}) acquired {start.percent}% of {target} from "
                        f"{old.legal_name} ({self.le[end.parent]}). Completion date {day}: owned by {new.legal_name} from "
                        f"and including that date; {old.legal_name} no longer owns it from that date.")
                fields = {"transaction_type": kind, "transferor": self.le[end.parent], "transferee": self.le[start.parent],
                          "target": self.le[child], "percent": start.percent, "effective_date": day}
                title = (f"Intra-group transfer of {c.legal_name}" if same else f"Acquisition of {c.legal_name}")
                origin = self.origin_of(start.parent)
            elif start:
                p = self.companies[start.parent]
                if start.how == "merger":
                    text = (f"{target} merged into the {short_name(p.legal_name)} group: {p.legal_name} "
                            f"({self.le[start.parent]}) holds {start.percent}% of it from the completion date {day} "
                            "inclusive. The merged company keeps its own name and accounts.")
                    kind, title = "merger", f"Merger of {c.legal_name} into {short_name(p.legal_name)}"
                elif start.how == "incorporation":
                    text = (f"{p.legal_name} ({self.le[start.parent]}) incorporated {target} as a {start.percent}% owned "
                            f"subsidiary on {day}.")
                    kind, title = "incorporation", f"Incorporation of {c.legal_name}"
                else:
                    text = (f"{p.legal_name} ({self.le[start.parent]}) acquired {start.percent}% of {target}. Completion "
                            f"date {day}; owned from and including the completion date.")
                    kind, title = "acquisition", f"Acquisition of {c.legal_name}"
                fields = {"transaction_type": kind, "acquirer": self.le[start.parent], "target": self.le[child],
                          "percent": start.percent, "effective_date": day}
                origin = self.origin_of(start.parent)
            else:
                p = self.companies[end.parent]
                text = (f"{p.legal_name} ({self.le[end.parent]}) sold its entire {end.percent}% holding in {target} to a "
                        f"buyer outside the group. Effective {day}: {p.legal_name} no longer owns it from and including "
                        "that date.")
                kind, title = "divestiture", f"Divestiture of {c.legal_name}"
                fields = {"transaction_type": kind, "seller": self.le[end.parent], "target": self.le[child],
                          "percent": end.percent, "effective_date": day}
                origin = self.origin_of(end.parent)
            fields["references"] = sorted({v for k, v in fields.items() if isinstance(v, str) and v.startswith("finance:")})
            rid = self.local("finance", "txn")
            self.add(rid, "corporate_transaction", title, text, fields,
                     (_d(day) + timedelta(days=self.rng.between(0, 3))).isoformat(), origin)
            for o in (start, end):
                if o is not None:
                    edge_records.setdefault(o, set()).add(("txn", rid))
        for o in self.m.owns:
            parts = edge_records.get(o, set())
            needed = {rid for kind, rid in parts if kind == "txn"}
            if o.start is None:
                needed |= {rid for kind, rid in parts if kind == "register"}
            if not needed:
                raise ValueError(f"ownership {o} is stated by no visible record")
            fact = ("owns", self.canonical[o.parent], self.canonical[o.child], o.start, o.end)
            self.state(fact, needed)

    def render_channels(self) -> None:
        by_reseller: dict = {}
        for r in self.m.resells:
            by_reseller.setdefault(r.reseller, []).append(r)
        for reseller, grants in sorted(by_reseller.items(), key=lambda kv: self.canonical[kv[0]]):
            p = self.companies[reseller]
            lines, auth, refs = [], [], [self.le[reseller]]
            for g in sorted(grants, key=lambda g: self.canonical[g.customer]):
                c = self.companies[g.customer]
                frm = f"from {g.start}" if g.start else "from the agreement date"
                to = f"until {g.end} (exclusive)" if g.end else "until further notice"
                lines.append(f"{p.legal_name} ({self.le[reseller]}) is authorised to resell to {c.legal_name} "
                             f"({self.le[g.customer]}) {frm} {to}.")
                auth.append({"end_customer": self.le[g.customer], "valid_from": g.start, "valid_to": g.end})
                refs.append(self.le[g.customer])
            starts = [g.start for g in grants if g.start]
            day = min(starts) if starts else (_d(self.core.register_date) - timedelta(days=self.rng.between(30, 300))).isoformat()
            rid = self.local("finance", "rsl")
            self.add(rid, "reseller_agreement", f"Authorised reseller agreement - {p.legal_name}", " ".join(lines),
                     {"reseller": self.le[reseller], "authorisations": auth, "references": sorted(set(refs))},
                     min(day, self.reporting), self.origin_of(reseller))
            for g in grants:
                self.state(("reseller_for", self.canonical[g.reseller], self.canonical[g.customer], g.start, g.end), {rid})
        for f in self.m.franchises:
            fr, fe = self.companies[f.franchisor], self.companies[f.franchisee]
            rid = self.local("finance", "frn")
            self.add(rid, "franchise_agreement", f"Franchise agreement - {f.brand} brand - {fe.legal_name}",
                     f"{fe.legal_name} ({self.le[f.franchisee]}) operates under licence of the {f.brand} brand from "
                     f"{fr.legal_name} ({self.le[f.franchisor]}) since {f.start}. The franchisee is independently owned; "
                     f"it is not a subsidiary of {fr.legal_name}.",
                     {"franchisor": self.le[f.franchisor], "franchisee": self.le[f.franchisee], "brand": f.brand,
                      "start_date": f.start, "independently_owned": True,
                      "references": [self.le[f.franchisor], self.le[f.franchisee]]}, f.start, self.origin_of(f.franchisor))

    # ---- financial records -----------------------------------------------------------------------------------
    def render_records(self) -> None:
        bookings = self.rng.fork("bookings")
        for r in self.m.records:
            origin, canon = self.origin_of(r.key), self.canonical[r.key]
            if isinstance(r, Opp):
                c = self.companies[r.customer]
                accounts = self.crm_accounts[r.customer]
                account_id = accounts[min(r.account, len(accounts) - 1)] if accounts else None
                account_name = c.crm_names()[min(r.account, len(accounts) - 1)] if accounts else short_name(c.legal_name)
                product = r.product or "Platform Subscription"
                stage = {"closed_won": "Closed Won", "closed_lost": "Closed Lost"}.get(r.status) or r.stage or \
                    vocab.STAGES[bookings.below(len(vocab.STAGES))]
                fields = {"account": account_id, "status": r.status, "stage": stage, "acv_usd_cents": r.acv * 100,
                          "created_date": r.created, "owner": self.owner_of[r.customer], "product": product}
                text = r.text or (bookings.choice(vocab.OPP_TEXT_BILLED) if r.bill_to else bookings.choice(vocab.OPP_TEXT)
                                  ).format(product=product)
                rid = self.add(self.local("crm", "opp"), "opportunity", f"{account_name} - {product}", text, fields,
                               r.created, origin, r.key)
                self.primary[r.key], self.display[r.key] = rid, f"{account_name} - {product}"
                self.state(("record", canon), {rid})
                if r.duplicate:
                    dup_day = min((_d(r.created) + timedelta(days=bookings.between(1, 40))).isoformat(), self.reporting)
                    dup = self.add(self.local("crm", "opp"), "opportunity", f"{account_name} - {product}", "",
                                   dict(fields, owner=self.m.reps[bookings.below(len(self.m.reps))]), dup_day, origin, r.key)
                    self.state(("record", canon), {dup})
                wants = r.booking if r.booking != AUTO else (r.bill_to is not None or bookings.chance(0.25))
                if wants or r.bill_to is not None:
                    payer = r.bill_to or r.customer
                    bk = self.add(self.local("finance", "bk"), "booking_draft", f"Booking draft - {product}",
                                  f"Booking draft for {rid}.",
                                  {"pipeline_ref": rid, "bill_to": self.le[payer], "deploy_at": self.le[r.customer],
                                   "acv_usd_cents": r.acv * 100, "references": [rid, self.le[payer], self.le[r.customer]]},
                                  min((_d(r.created) + timedelta(days=bookings.between(2, 30))).isoformat(), self.reporting),
                                  origin, r.key)
                    if r.bill_to is not None:
                        self.state(("role", canon), {bk})
            elif isinstance(r, Renewal):
                a = self.agreements[r.agreement]
                c = self.companies[a.customer]
                accounts = self.crm_accounts[a.customer]
                fields = {"account": accounts[0] if accounts else None, "status": r.status, "acv_usd_cents": r.acv * 100,
                          "agreement_ref": self.primary[a.key], "term_start": r.term_start, "term_end": r.term_end,
                          "created_date": r.created, "owner": self.owner_of[a.customer]}
                title = f"{self.display[a.customer]} - {a.number} Renewal"
                rid = self.add(self.local("crm", "opp"), "renewal_opportunity", title,
                               r.text or f"Renewal of {a.number} from {r.term_start}.", fields, r.created, origin, r.key)
                self.primary[r.key], self.display[r.key] = rid, title
                self.state(("record", canon), {rid})
            elif isinstance(r, (OrderForm, Amendment)):
                a = self.agreements[r.agreement]
                fields = {"agreement": self.primary[a.key], "customer": self.le[a.customer], "status": r.status,
                          "annual_value_usd_cents": r.value * 100, "effective_from": r.start, "effective_to": r.end}
                if isinstance(r, OrderForm):
                    rid = self.local("finance", "of")
                    title = f"{a.title} - Order Form"
                    record_type, text = "order_form", r.text or f"{r.status.capitalize()}."
                else:
                    rid = self.local("finance", "am")
                    title = f"{a.title} - Amendment ({r.kind})"
                    record_type = "amendment"
                    fields.update({"amendment_kind": r.kind, "replaces": None})
                    text = r.text or ("Replaces the named document from its effective date." if r.kind == "replacement"
                                      else "Incremental; all other terms unchanged.")
                    text = f"{text} {r.status.capitalize()}."
                self.primary[r.key], self.display[r.key] = rid, title
                fields["references"] = [self.primary[a.key], self.le[a.customer]]
                self.add(rid, record_type, title, text, fields, r.created, origin, r.key)
                self.state(("record", canon), {rid})
        # replacement links need every record's ID first
        for row in self.visible:
            if row["record_type"] == "amendment":
                key = next(k for k, v in self.primary.items() if v == row["record_id"])
                r = self.records[key]
                if r.replaces:
                    row["fields"]["replaces"] = self.primary[r.replaces]
                    row["fields"]["references"].append(self.primary[r.replaces])
                    if r.status == "signed":
                        self.state(("supersedes", self.canonical[r.key], self.canonical[r.replaces], r.start, None),
                                   {row["record_id"]})

    # ---- notes -----------------------------------------------------------------------------------------------
    def render_notes(self) -> None:
        for n in self.m.notes:
            refs: list[str] = []

            def sub(match):
                key, mode = match.group(1), match.group(2)
                if mode == "id":
                    refs.append(self.primary[key])
                    return self.primary[key]
                if mode == "legal":
                    return self.companies[key].legal_name
                return self.display[key]

            text = PLACEHOLDER.sub(sub, n.text)
            origin = "core" if n in self.core.notes else "background"
            rid = self.add(self.local("slack", "msg"), "message", n.channel, text,
                           {"channel": n.channel, "author": n.author, "references": sorted(set(refs))}, n.date, origin)
            for fact in n.states:
                kind = fact[0]
                if kind == "owns":
                    for o in self.m.owns:
                        if (o.parent, o.child) == fact[1:3]:
                            self.state(("owns", self.canonical[o.parent], self.canonical[o.child], o.start, o.end), {rid})
                elif kind == "resells":
                    for g in self.m.resells:
                        if (g.reseller, g.customer) == fact[1:3]:
                            self.state(("reseller_for", self.canonical[g.reseller], self.canonical[g.customer], g.start,
                                        g.end), {rid})
                elif kind == "role":
                    self.state(("role", self.canonical[fact[1]]), {rid})
                elif kind == "identity":
                    self.state(("identity", self.canonical[fact[1]]), {rid})
                else:
                    raise ValueError(f"unknown stated fact {fact}")

    # ---- canonical world -------------------------------------------------------------------------------------
    def world_doc(self, environment_id: str, split: str) -> dict:
        entities = [{"id": self.canonical[c.key], "name": c.legal_name, "entity_type": "company"} for c in self.m.companies]
        entities += [{"id": self.canonical[a.key], "name": a.title, "entity_type": "agreement"} for a in self.m.agreements]
        records, rels = [], []

        def rel(src, rtype, tgt, vf=None, vt=None):
            rels.append({"source_id": src, "relation_type": rtype, "target_id": tgt, "valid_from": vf, "valid_to": vt})

        for r in self.m.records:
            canon = self.canonical[r.key]
            if isinstance(r, Opp):
                ec, cp = self.canonical[r.customer], self.canonical[r.bill_to or r.customer]
                rec = {"record_type": "opportunity", "value_usd_cents": r.acv * 100, "agreement_id": None,
                       "valid_from": None, "valid_to": None}
            else:
                a = self.agreements[r.agreement]
                ec = cp = self.canonical[a.customer]
                if isinstance(r, Renewal):
                    rec = {"record_type": "renewal", "value_usd_cents": r.acv * 100, "valid_from": r.term_start,
                           "valid_to": r.term_end}
                else:
                    rec = {"record_type": "contract_version" if isinstance(r, OrderForm) else "amendment",
                           "value_usd_cents": r.value * 100, "valid_from": r.start, "valid_to": r.end}
                rec["agreement_id"] = self.canonical[a.key]
            records.append({"id": canon, "end_customer_id": ec, "contracting_party_id": cp, "status": r.status,
                            "created_date": r.created, **rec})
            rel(ec, "end_customer_of", canon)
            rel(cp, "contracting_party_of", canon)
            if rec["agreement_id"]:
                rel(canon, "covered_by", rec["agreement_id"])
            if isinstance(r, Amendment) and r.replaces and r.status == "signed":
                rel(canon, "supersedes", self.canonical[r.replaces], r.start, None)
        for o in self.m.owns:
            rel(self.canonical[o.parent], "owns", self.canonical[o.child], o.start, o.end)
        for g in self.m.resells:
            rel(self.canonical[g.reseller], "reseller_for", self.canonical[g.customer], g.start, g.end)
        rels.sort(key=lambda e: (e["relation_type"], e["source_id"], e["target_id"], e["valid_from"] or "", e["valid_to"] or ""))
        return {"schema_version": io.SCHEMA_VERSION, "environment_id": environment_id, "split": split,
                "title": self.core.title, "description": self.core.description,
                "entities": sorted(entities, key=lambda e: e["id"]),
                "financial_records": sorted(records, key=lambda r: r["id"]), "relationships": rels}


def render(model: Model, rng: Rng, environment_id: str, split: str) -> Rendered:
    r = Renderer(model, rng)
    r.render_companies()
    r.render_ownership()
    r.render_channels()
    r.render_records()
    r.render_notes()
    world = r.world_doc(environment_id, split)
    return Rendered(world, r.visible, r.id_map, r.provenance, r.origin, r.canonical, r.primary, r.display)
