"""R65: the STRICT modules (governed default Gateway scope) must not depend on the package conftest's directory-scoped autouse fixture. With interleaved command-line paths (package, other directory, package) pytest builds a second `trk_stage_a` Package node to which that fixture is not applied, so a strict test ran on the legacy scope. Each strict module imports `strict_governed_default` (module-level autouse), which is applied wherever the module is collected."""
import pytest
from stage_a.gateway import contracts as G

LEGACY_LABEL = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"

@pytest.fixture(autouse=True)
def strict_governed_default():
    G.SimulatedGateway.legacy_fixture_scope = None
    yield
    G.SimulatedGateway.legacy_fixture_scope = LEGACY_LABEL
