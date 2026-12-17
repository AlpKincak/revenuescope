"""v0.2 dataset generator (ADR-0007).

A world is a hand-authored relational *core* (``core.py`` DSL: companies, ownership and channel facts with dates,
candidate records, look-alikes, three objectives with rule_spec and hand answers) plus a seeded *background* of
unrelated business activity. The renderer turns the canonical facts into CRM, Slack and finance records with opaque
random IDs and records which visible records state which fact (provenance). The builder writes the standard
environment layout (docs/CONTRACT.md section 4), so the existing validator, solver, runner, grader and diagnostics
apply unchanged. ``checks.py`` is the v0.2 validation suite.

Determinism: a core, a seed and ``GENERATOR_VERSION`` give byte-identical output on any Python 3.11+.
"""

GENERATOR_VERSION = "datagen-1"
DATASET_VERSION = "0.2"
