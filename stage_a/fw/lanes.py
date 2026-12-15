"""R95 compatibility export: the lane/classify/ConsumerManifest definitions now live in the neutral `stage_a.shared.consumer_lanes` (so the ML and standalone paths import without the FW package). These are the SAME objects (identity preserved), not copies."""
from ..shared.consumer_lanes import *      # noqa: F401,F403
from ..shared.consumer_lanes import ConsumerManifest, classify, BASELINE, MODEL_SPECIFIC, CONFLUENCE      # noqa: F401
