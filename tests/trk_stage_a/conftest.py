"""BATCH 103 item 1 (Step 1 decision 3): the governed default of `SimulatedGateway` is that a FRESH window identity HOLDS (`SETTLEMENT_NOT_WIRED_HELD`) unless a settlement policy is wired.
Test modules written before Register revision 1 build Gateways without settlement (some in `setUpClass`); they are EXPLICITLY SCOPED here as legacy fixtures: the label below is set on the CLASS for this test package only and nothing in production code sets it.
STRICT modules (name parts below) run on the governed default (the label is removed for each of their tests) and must wire settlement themselves or expect the hold."""
import pytest
from stage_a.gateway import contracts as G

STRICT_NAME_PARTS = ("rev1_five_decisions", "batch103", "batch104", "r57_d16_gateway")
LEGACY_LABEL = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"
G.SimulatedGateway._shipped_default_scope = G.SimulatedGateway.legacy_fixture_scope      # test-support only: the value the PRODUCTION code ships, captured before this package scopes itself as legacy
G.SimulatedGateway.legacy_fixture_scope = LEGACY_LABEL      # package-wide explicit legacy scope (collected before any setUpClass)

@pytest.fixture(autouse=True)
def _strict_modules_use_the_governed_default(request):
    if any(p in request.node.nodeid for p in STRICT_NAME_PARTS):
        G.SimulatedGateway.legacy_fixture_scope = None
        yield
        G.SimulatedGateway.legacy_fixture_scope = LEGACY_LABEL
    else:
        yield
