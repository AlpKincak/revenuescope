"""Seeded background business activity (ADR-0007, P-8): other customers, groups, partners, franchise brands, deals,
contracts and routine Slack traffic. Background facts are canonical facts like any other, but they never touch a
core company: no ownership, channel or billing relation links the background to the core's network.

The background uses every record style the core can use (registers, transactions, name changes, reseller and
franchise agreements, booking drafts, duplicates, notes that state facts), so style alone cannot separate core
records from background records (checked by ``checks.style_parity``).
"""

from datetime import date, timedelta

from . import vocab
from .core import Agreement, Amendment, Company, Core, Franchise, Note, Opp, OrderForm, Owns, Renewal, Resells, Stake
from .rng import Rng


def _d(text: str) -> date:
    return date.fromisoformat(text)


def _iso(day: date) -> str:
    return day.isoformat()


class Background:
    def __init__(self, core: Core, rng: Rng):
        self.core, self.rng = core, rng
        self.reporting = _d(core.reporting_date)
        self.companies: list[Company] = []
        self.owns: list[Owns] = []
        self.stakes: list[Stake] = []
        self.resells: list[Resells] = []
        self.franchises: list[Franchise] = []
        self.agreements: list[Agreement] = []
        self.records: list = []
        self.notes: list[Note] = []
        self._n = 0
        self.used_names = {c.legal_name.lower() for c in core.companies}
        self.used_names |= {n.lower() for c in core.companies for n in c.crm_names()}
        self.used_numbers: set[str] = {a.number for a in core.agreements}
        people = rng.sample([f"{f} {l}" for f in vocab.FIRST for l in vocab.LAST], 9)
        self.reps = people
        self.visible = 0

    # ---- helpers ---------------------------------------------------------------------------------------------
    def key(self, kind: str) -> str:
        self._n += 1
        return f"bg{kind}{self._n}"

    def day_between(self, start: date, end: date) -> date:
        return start + timedelta(days=self.rng.below(max(1, (end - start).days)))

    def money(self, lo: int = 8000, hi: int = 450000) -> int:
        # log-uniform, rounded to 500 dollars
        steps = 60
        ratio = (hi / lo) ** (self.rng.below(steps + 1) / steps)
        return max(500, int(round(lo * ratio / 500.0)) * 500)

    def name(self, industry: str, country: str, place: str | None = None, noun: str | None = None) -> str:
        for attempt in range(200):
            p = place if place and attempt < 100 else self.rng.choice(vocab.PLACES)
            n = noun if noun and attempt == 0 else self.rng.choice(vocab.INDUSTRIES[industry])
            suffix = self.rng.choice(vocab.COUNTRIES[country][0])
            legal = f"{p} {n} {suffix}"
            if legal.lower() not in self.used_names and f"{p} {n}".lower() not in self.used_names:
                self.used_names |= {legal.lower(), f"{p} {n}".lower()}
                return legal
        raise RuntimeError("name space exhausted")

    def company(self, industry: str, country: str, legal: str, account_type: str = "customer",
                rename: bool | None = None, duplicate: bool | None = None) -> Company:
        city = self.rng.choice(vocab.COUNTRIES[country][1])
        crm: tuple | str = "auto"
        former: tuple = ()
        note = ""
        from .core import short_name
        if rename if rename is not None else self.rng.chance(0.04):
            old = self.name(industry, country)
            when = _iso(self.day_between(self.reporting - timedelta(days=500), self.reporting - timedelta(days=20)))
            former = ((old, when),)
            if self.rng.chance(0.5):
                crm = (short_name(old),)          # CRM still carries the former name
            else:
                note = f"Formerly {short_name(old)}."
        if duplicate if duplicate is not None else self.rng.chance(0.03):
            base = crm[0] if isinstance(crm, tuple) else short_name(legal)
            variant = self.rng.choice((f"{base} ({city})", base.upper(), f"{base} - Accounts Payable", f"{legal}"))
            crm = (base, variant)
        c = Company(self.key("c"), legal, crm=crm, industry=industry, city=city, country=country,
                    account_type=account_type, former_names=former, crm_note=note)
        self.companies.append(c)
        self.visible += len(c.crm_names()) + 1 + (1 if former else 0)
        return c

    def opp(self, customer: Company, bill_to: Company | None = None, product: str | None = None) -> Opp:
        created = self.day_between(self.reporting - timedelta(days=480), self.reporting - timedelta(days=3))
        age = (self.reporting - created).days
        p_closed = min(0.8, age / 600)
        status = "open" if not self.rng.chance(p_closed) else self.rng.weighted((("closed_won", 6), ("closed_lost", 4)))
        product = product or self.rng.choice(vocab.PRODUCTS)
        o = Opp(self.key("o"), customer.key, self.money(), _iso(created), status=status,
                bill_to=bill_to.key if bill_to else None, product=product,
                account=self.rng.below(len(customer.crm_names())), duplicate=self.rng.chance(0.03))
        self.records.append(o)
        self.visible += 1 + (1 if o.duplicate else 0) + (1 if bill_to else 0)
        if self.rng.chance(0.16):
            self.note_about(o, customer)
        return o

    def note_about(self, record, customer: Company, contract: bool = False) -> None:
        template = self.rng.choice(vocab.SLACK_CONTRACT if contract else vocab.SLACK_DEAL)
        text = template.format(account="{" + customer.key + "}", ref="{" + record.key + ":id}",
                               product=getattr(record, "product", "") or self.rng.choice(vocab.PRODUCTS),
                               person=self.rng.choice(self.reps).split()[0], day=self.rng.choice(vocab.WEEKDAYS))
        when = _d(record.created) + timedelta(days=self.rng.below(40))
        when = min(when, self.reporting - timedelta(days=1))
        channel = "#renewals" if contract else self.rng.choice(vocab.CHANNELS)
        self.notes.append(Note(channel, self.rng.choice(self.reps), _iso(when), text))
        self.visible += 1

    def contracts(self, customer: Company) -> None:
        number = None
        while number is None or number in self.used_numbers:
            number = f"MSA-{self.rng.between(1000, 9899)}"
        self.used_numbers.add(number)
        start = self.day_between(self.reporting - timedelta(days=720), self.reporting + timedelta(days=45))
        created = start - timedelta(days=self.rng.between(10, 40))
        agreement = Agreement(self.key("a"), customer.key, number, f"{number} {self.rng.choice(vocab.PRODUCTS)}",
                              _iso(created))
        self.agreements.append(agreement)
        term = self.rng.choice((365, 365, 730, 1095))
        end = start + timedelta(days=term)
        status = self.rng.weighted((("signed", 80), ("draft", 12), ("cancelled", 8)))
        value = self.money(20000, 600000)
        of = OrderForm(self.key("f"), agreement.key, value, _iso(start), _iso(end), _iso(created), status=status)
        self.records.append(of)
        self.visible += 2
        if status == "signed" and self.rng.chance(0.35):
            a_start = self.day_between(start + timedelta(days=30), end - timedelta(days=30))
            if self.rng.chance(0.3):
                am = Amendment(self.key("m"), agreement.key, int(value * self.rng.choice((1.1, 1.2, 0.9))) // 500 * 500,
                               _iso(a_start), _iso(end), _iso(a_start - timedelta(days=10)), kind="replacement",
                               replaces=of.key)
            else:
                am = Amendment(self.key("m"), agreement.key, self.money(5000, 120000), _iso(a_start), _iso(end),
                               _iso(a_start - timedelta(days=10)))
            self.records.append(am)
            self.visible += 1
        if status == "signed" and self.rng.chance(0.5):
            r_created = end - timedelta(days=self.rng.between(60, 150))
            if r_created < self.reporting:
                r_status = "open" if self.rng.chance(0.7) else self.rng.choice(("closed_won", "closed_lost"))
                ren = Renewal(self.key("r"), agreement.key, int(value * self.rng.choice((1.0, 1.05, 1.1))) // 500 * 500,
                              _iso(r_created), _iso(end), _iso(end + timedelta(days=365)), status=r_status)
                self.records.append(ren)
                self.visible += 1
        if self.rng.chance(0.2):
            self.note_about(of, customer, contract=True)

    # ---- clusters --------------------------------------------------------------------------------------------
    def standalone(self, industry: str, country: str, legal: str | None = None, rename: bool | None = None,
                   duplicate: bool | None = None) -> Company:
        c = self.company(industry, country, legal or self.name(industry, country), rename=rename, duplicate=duplicate)
        for _ in range(self.rng.weighted(((1, 4), (2, 4), (3, 2)))):
            self.opp(c)
        if self.rng.chance(0.3):
            self.contracts(c)
        return c

    def group(self, industry: str, country: str, place: str | None = None, force: str | None = None) -> None:
        place = place or self.rng.choice(vocab.PLACES)
        parent = self.company(industry, country, self.name(industry, country, place=place))
        members = [parent]
        for _ in range(self.rng.weighted(((1, 3), (2, 3), (3, 2), (4, 1), (5, 1)))):
            child = self.company(industry, country, self.name(industry, country, place=place))
            dated = self.rng.chance(0.3) or (force is not None and len(members) == 1)
            start = None
            if dated:
                start = _iso(self.day_between(self.reporting - timedelta(days=500), self.reporting - timedelta(days=10)))
            percent = 100 if self.rng.chance(0.8) else self.rng.between(51, 90)
            holder = parent if len(members) < 3 or self.rng.chance(0.6) else self.rng.choice(members[1:])
            how = force if force is not None and len(members) == 1 else \
                self.rng.choice(("acquisition", "acquisition", "merger"))
            self.owns.append(Owns(holder.key, child.key, start=start, percent=percent, how=how))
            self.visible += 1 if dated else 0
            if dated and self.rng.chance(0.5):
                self.notes.append(Note(self.rng.choice(("#rev-ops", "#finance-ops")), self.rng.choice(self.reps), start,
                                       f"Heads up: {{{holder.key}}} completed its acquisition of {{{child.key}}} "
                                       f"effective {start}.", states=(("owns", holder.key, child.key),)))
                self.visible += 1
            members.append(child)
        if self.rng.chance(0.15):
            other = self.company(self.rng.choice(tuple(vocab.INDUSTRIES)), country, self.name(industry, country))
            self.stakes.append(Stake(parent.key, other.key, self.rng.choice((20, 25, 30, 40, 49))))
            members.append(other)
        self.visible += 1  # register
        for m in members:
            for _ in range(self.rng.weighted(((0, 2), (1, 4), (2, 3)))):
                self.opp(m)
            if self.rng.chance(0.2):
                self.contracts(m)

    def reorganisation(self, industry: str, country: str, kind: str) -> None:
        """A group in which one company changes hands on a date: an intra-group transfer or a divestiture."""
        place = self.rng.choice(vocab.PLACES)
        parent = self.company(industry, country, self.name(industry, country, place=place))
        a = self.company(industry, country, self.name(industry, country, place=place))
        moved = self.company(industry, country, self.name(industry, country, place=place))
        day = _iso(self.day_between(self.reporting - timedelta(days=420), self.reporting - timedelta(days=15)))
        self.owns.append(Owns(parent.key, a.key))
        if kind == "transfer":
            b = self.company(industry, country, self.name(industry, country, place=place))
            self.owns += [Owns(parent.key, b.key), Owns(a.key, moved.key, end=day), Owns(b.key, moved.key, start=day)]
        elif kind == "sale":   # bought by another background group
            other = self.company(industry, country, self.name(industry, country))
            self.owns += [Owns(a.key, moved.key, end=day), Owns(other.key, moved.key, start=day)]
            self.visible += 1
        else:
            self.owns.append(Owns(a.key, moved.key, end=day))
        self.visible += 2
        for m in (parent, a, moved):
            self.opp(m)

    def partner(self, industry: str, country: str) -> None:
        partner = self.company("technology", country, self.name("technology", country), account_type="partner")
        self.visible += 1  # reseller agreement
        for _ in range(self.rng.between(1, 3)):
            customer = self.company(industry, country, self.name(industry, country))
            start = None if self.rng.chance(0.6) else _iso(
                self.day_between(self.reporting - timedelta(days=500), self.reporting - timedelta(days=60)))
            end = None if self.rng.chance(0.85) else _iso(self.reporting + timedelta(days=self.rng.between(30, 300)))
            self.resells.append(Resells(partner.key, customer.key, start, end))
            for _ in range(self.rng.between(1, 2)):
                o = self.opp(customer, bill_to=partner if self.rng.chance(0.7) else None)
                if o.bill_to and start and o.created < start:   # keep background channel deals consistent
                    self.records.remove(o)
                    self.records.append(Opp(o.key, o.customer, o.acv, start, o.status, o.bill_to, o.product,
                                            o.stage, o.account, o.duplicate, o.booking, o.text))

    def franchise(self, industry: str, country: str) -> None:
        brand = self.rng.choice(vocab.PLACES)
        franchisor = self.company(industry, country, self.name(industry, country, place=brand))
        self.opp(franchisor)
        for _ in range(self.rng.between(1, 2)):
            city = self.rng.choice(vocab.COUNTRIES[country][1])
            legal = None
            for _ in range(20):
                candidate = f"{brand} {city} {self.rng.choice(vocab.INDUSTRIES[industry])} {self.rng.choice(vocab.COUNTRIES[country][0])}"
                if candidate.lower() not in self.used_names:
                    legal = candidate
                    break
            if legal is None:
                continue
            self.used_names.add(legal.lower())
            franchisee = self.company(industry, country, legal)
            start = _iso(self.day_between(self.reporting - timedelta(days=900), self.reporting - timedelta(days=100)))
            self.franchises.append(Franchise(franchisor.key, franchisee.key, brand, start))
            self.visible += 1
            self.opp(franchisee)

    def contracts_with_replacement(self, industry: str, country: str) -> None:
        c = self.company(industry, country, self.name(industry, country))
        number = f"MSA-{self.rng.between(1000, 9899)}"
        while number in self.used_numbers:
            number = f"MSA-{self.rng.between(1000, 9899)}"
        self.used_numbers.add(number)
        start = self.reporting - timedelta(days=self.rng.between(200, 500))
        agreement = Agreement(self.key("a"), c.key, number, f"{number} {self.rng.choice(vocab.PRODUCTS)}",
                              _iso(start - timedelta(days=20)))
        end = start + timedelta(days=730)
        value = self.money(30000, 400000)
        of = OrderForm(self.key("f"), agreement.key, value, _iso(start), _iso(end), _iso(start - timedelta(days=15)))
        a_start = start + timedelta(days=self.rng.between(60, 180))
        am = Amendment(self.key("m"), agreement.key, value + self.money(5000, 60000), _iso(a_start), _iso(end),
                       _iso(a_start - timedelta(days=12)), kind="replacement", replaces=of.key)
        renewal = Renewal(self.key("r"), agreement.key, value + self.money(5000, 60000),
                          _iso(min(end - timedelta(days=self.rng.between(60, 150)), self.reporting - timedelta(days=5))),
                          _iso(end), _iso(end + timedelta(days=365)))
        self.agreements.append(agreement)
        self.records += [of, am, renewal]
        self.visible += 4

    def stake_holder(self, industry: str, country: str) -> None:
        holder = self.company(industry, country, self.name(industry, country))
        other = self.company(industry, country, self.name(industry, country))
        self.stakes.append(Stake(holder.key, other.key, self.rng.choice((15, 20, 30, 45))))
        self.visible += 1
        for m in (holder, other):
            self.opp(m)

    def lookalike(self, industry: str, country: str) -> None:
        token = self.rng.choice(self.core.brand_tokens)
        noun_industry = self.rng.choice(tuple(vocab.INDUSTRIES))
        legal = self.name(noun_industry, country, place=token)
        self.standalone(noun_industry, country, legal)


def generate(core: Core, rng: Rng, core_visible: int) -> Background:
    bg = Background(core, rng)
    industries = tuple(vocab.INDUSTRIES)
    countries = tuple(vocab.COUNTRIES)
    home = core.extras.get("country", "US")
    # Style quota: every world's background carries every record style a core can use, whatever the core uses.
    for kind in ("partner", "partner", "franchise"):
        getattr(bg, kind)(rng.choice(industries), home)
    for how in ("acquisition", "merger", "incorporation"):
        bg.group(rng.choice(industries), home, force=how)
    bg.reorganisation(rng.choice(industries), home, "sale")
    bg.reorganisation(rng.choice(industries), home, "transfer")
    bg.reorganisation(rng.choice(industries), home, "divestiture")
    for _ in range(2):
        bg.standalone(rng.choice(industries), home, None, rename=True)
    bg.standalone(rng.choice(industries), home, None, duplicate=True)
    for _ in range(3):
        bg.contracts(bg.company(rng.choice(industries), home, bg.name(rng.choice(industries), home)))
    for _ in range(2):
        bg.contracts_with_replacement(rng.choice(industries), home)
    if not any(s for s in bg.stakes):
        bg.stake_holder(rng.choice(industries), home)
    target = max(0, core.background_records - core_visible)
    while bg.visible < target - 20:
        industry = core.industry if core.industry in vocab.INDUSTRIES and rng.chance(0.35) else rng.choice(industries)
        country = home if rng.chance(0.6) else rng.choice(countries)
        if core.brand_tokens and rng.chance(core.lookalike_rate):
            bg.lookalike(industry, country)
            continue
        kind = rng.weighted((("standalone", 55), ("group", 22), ("partner", 10), ("franchise", 5)))
        getattr(bg, kind)(industry, country)
    for _ in range(max(4, target // 60)):
        template = rng.choice(vocab.SLACK_GENERAL)
        text = template.format(day=rng.choice(vocab.WEEKDAYS), person=rng.choice(bg.reps).split()[0])
        when = _iso(bg.day_between(bg.reporting - timedelta(days=300), bg.reporting - timedelta(days=1)))
        bg.notes.append(Note(rng.choice(vocab.CHANNELS), rng.choice(bg.reps), when, text))
    return bg
