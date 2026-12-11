"""Every test runs without the developer's own pptkit profile (a saved brand would restyle new decks)."""
import os
import tempfile

os.environ.setdefault("PPTKIT_HOME", tempfile.mkdtemp(prefix="pptkit-home-"))
