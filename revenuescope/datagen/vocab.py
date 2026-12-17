"""Fixed vocabularies for template-generated background text (ADR-0007, P-8). No language model is involved."""

PLACES = (
    "Alder", "Amber", "Anchor", "Arbor", "Ashford", "Aspen", "Bayside", "Beacon", "Birch", "Blackstone", "Bluewater",
    "Boulder", "Bramble", "Bridgeport", "Brightwater", "Brookfield", "Calder", "Canyon", "Carlisle", "Castlegate",
    "Cedar", "Clearwater", "Coastal", "Copperleaf", "Cove", "Crescent", "Crestview", "Dalton", "Driftwood", "Eastgate",
    "Elmhurst", "Evergreen", "Fairhaven", "Falcon", "Fernwood", "Fieldstone", "Foxglove", "Glenmore", "Goldcrest",
    "Greystone", "Hadley", "Hawthorn", "Heather", "Highland", "Hollow Oak", "Ironbridge", "Juniper", "Keystone",
    "Kingsbury", "Lakeshore", "Larkspur", "Linden", "Lockwood", "Marigold", "Meadowbrook", "Millbrook", "Northgate",
    "Oakridge", "Orchard", "Palisade", "Pinecrest", "Prairie", "Quarry", "Redwood", "Ridgeline", "Riverside",
    "Rosewood", "Saddleback", "Sagebrush", "Silverline", "Southport", "Sterling", "Stonebridge", "Summitview",
    "Sunridge", "Tamarack", "Thornbury", "Timberline", "Trailhead", "Valleyview", "Wakefield", "Westbrook", "Willow",
    "Windmere", "Woodland",
)

INDUSTRIES = {
    "healthcare": ("Health", "Medical Group", "Clinics", "Diagnostics", "Imaging", "Care Partners", "Physicians"),
    "logistics": ("Logistics", "Freight", "Transport", "Distribution", "Haulage", "Shipping", "Warehousing"),
    "retail": ("Stores", "Retail", "Outfitters", "Market", "Home Goods", "Apparel", "Pharmacy"),
    "manufacturing": ("Manufacturing", "Industries", "Components", "Fabrication", "Plastics", "Metals", "Tooling"),
    "financial": ("Capital", "Financial", "Insurance", "Credit Union", "Asset Management", "Mutual", "Lending"),
    "hospitality": ("Hotels", "Resorts", "Hospitality", "Restaurants", "Dining", "Inns", "Leisure"),
    "energy": ("Energy", "Power", "Utilities", "Solar", "Renewables", "Gas", "Water"),
    "education": ("Learning", "Academy", "Schools", "College", "Education Trust", "Training", "Institute"),
    "technology": ("Systems", "Software", "Networks", "Labs", "Data", "Digital", "Cloud"),
    "construction": ("Builders", "Construction", "Homes", "Contracting", "Engineering", "Developments", "Civil"),
    "food": ("Foods", "Bakeries", "Farms", "Beverages", "Dairy", "Provisions", "Kitchens"),
    "media": ("Media", "Publishing", "Studios", "Broadcasting", "Press", "Entertainment", "Events"),
}

COUNTRIES = {
    "US": (("Inc.", "LLC", "Corp."), ("Austin", "Denver", "Columbus", "Charlotte", "Phoenix", "Portland", "Raleigh",
                                       "Minneapolis", "Nashville", "Sacramento", "Tampa", "Pittsburgh", "Omaha",
                                       "Boise", "Richmond")),
    "UK": (("Ltd", "plc", "Ltd"), ("Bristol", "Leeds", "Manchester", "Glasgow", "Cardiff", "Nottingham", "Leicester",
                                    "Reading", "Norwich", "Belfast")),
    "DE": (("GmbH", "AG", "GmbH"), ("Hamburg", "Cologne", "Stuttgart", "Leipzig", "Dresden", "Hanover")),
    "NL": (("B.V.", "B.V.", "N.V."), ("Utrecht", "Eindhoven", "Rotterdam", "Groningen")),
    "CA": (("Inc.", "Ltd.", "Corp."), ("Calgary", "Ottawa", "Halifax", "Winnipeg", "Victoria")),
    "AU": (("Pty Ltd", "Pty Ltd", "Ltd"), ("Brisbane", "Perth", "Adelaide", "Hobart", "Geelong")),
}

PRODUCTS = (
    "Demand Forecasting", "Route Optimizer", "Pricing Engine", "Inventory Insights", "Workforce Scheduler",
    "Churn Radar", "Spend Analytics", "Quality Monitor", "Energy Dashboard", "Claims Triage", "Patient Flow",
    "Fleet Telematics", "Contract Analytics", "Revenue Planner", "Supplier Risk", "Store Ops Suite",
    "Data Platform Seats", "Predictive Maintenance", "Capacity Planner", "Margin Explorer", "Service Desk Analytics",
    "Procurement Hub", "Loyalty Insights", "Shift Planner", "Yield Analytics", "Asset Tracker", "Compliance Monitor",
    "Field Service Planner", "Executive Dashboards", "Forecast Workbench",
)

STAGES = ("Discovery", "Qualification", "Proposal", "Negotiation")

FIRST = ("Alex", "Priya", "Jordan", "Mei", "Samuel", "Leila", "Tom", "Ana", "Daniel", "Fatima", "Chris", "Noah",
         "Grace", "Omar", "Hannah", "Lucas", "Sofia", "Ethan", "Isabel", "Kofi", "Maya", "Ravi", "Erin", "Victor",
         "Nina", "Tariq", "Laura", "Ben", "Yuki", "Carmen")
LAST = ("Walsh", "Patel", "Kim", "Okafor", "Novak", "Chen", "Garcia", "Haddad", "Brennan", "Ito", "Silva",
        "Schmidt", "Clarke", "Aziz", "Moreau", "Larsen", "Mensah", "Rossi", "Murphy", "Nguyen", "Bauer", "Kowalski",
        "Fischer", "Hughes", "Diaz", "Singh", "Evans", "Romero", "Price", "Lindqvist")

CHANNELS = ("#deal-desk", "#sales-na", "#sales-emea", "#sales-apac", "#renewals", "#partners", "#finance-ops",
            "#legal-review", "#cs-handoffs", "#rev-ops", "#forecast")

# Background Slack templates. {account} is an account name, {ref} a visible record ID, {product} a product name,
# {person} a colleague, {day} a weekday. They describe routine work and never state ownership or channel facts
# about anything except the background record they reference.
SLACK_DEAL = (
    "Pricing call with {account} went well; they want the {product} quote revised before {day}. See {ref}.",
    "Legal flagged the DPA wording on {ref} ({account}). {person}, can you take a look?",
    "{account} asked for a security questionnaire before they sign {ref}.",
    "Moved {ref} to next quarter; {account} budget sign-off slipped.",
    "Who is covering {account} while {person} is out? {ref} needs a follow-up this week.",
    "{account} procurement wants net-60 terms on {ref}. Deal desk, is that OK?",
    "Demo for {account} is booked for {day}. {ref} is the opportunity.",
    "Heads up: {account} is comparing us with two other vendors on {ref}.",
    "{ref}: {account} confirmed the pilot scope for {product}.",
    "Can someone double-check the ACV on {ref}? {account} mentioned a multi-year option.",
    "Closed out the paperwork for {ref}. Thanks {person} for the push with {account}.",
    "{account} wants to bundle {product} into {ref}; I'll update the quote.",
)
SLACK_CONTRACT = (
    "Order form {ref} for {account} is back from legal with minor redlines.",
    "{account} renewal conversation started; {ref} is the current agreement.",
    "Finance: {ref} ({account}) needs the PO number before we invoice.",
    "Reminder that {ref} for {account} auto-renews unless they give notice.",
    "{account} asked whether {ref} can be co-termed with their other order form.",
)
SLACK_GENERAL = (
    "Forecast call moved to {day}; please update your commits beforehand.",
    "Reminder: close dates in the past need to be fixed before the pipeline review.",
    "New deal desk template is live. Use it for anything with non-standard terms.",
    "Quarter-end freeze on contract edits starts {day}.",
    "Thanks all for a strong month. Pipeline review notes are in the usual folder.",
    "Please tag {person} on anything that needs a partner discount.",
    "Data-quality sweep this week: merge obvious duplicate accounts when you see them.",
    "Reminder: the finance ownership registers are updated quarterly; flag any corporate changes you hear about.",
)

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")

# Opportunity notes, drawn from one pool for core and background records alike (core authors may override).
OPP_TEXT = ("", "", "", "", "Expansion of the existing {product} deployment.", "Inbound lead from the spring webinar.",
            "Multi-site rollout planned in two phases.", "Customer asked for a fixed-price pilot first.",
            "Budget approved; waiting on procurement.", "Replacing an in-house spreadsheet process.")
OPP_TEXT_BILLED = ("", "", "Billed to a different company than the deployment site.",
                   "Ordering entity differs from the deployment site; see the booking draft.",
                   "Placed through a purchasing entity.")
