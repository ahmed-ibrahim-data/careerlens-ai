"""Light-weight text cleaning shared by the web app and the ML scripts (no pandas / matplotlib needed at runtime).
Must stay identical to `clean_text` in train_evaluate.py (a unit test enforces this)."""
import re

def clean_text(t: str) -> str:
    """Stateless cleaning - uses no statistic learned from data, so it cannot leak."""
    t = t.lower()
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", t)      # urls / emails
    t = re.sub(r"[^a-z0-9+#./\s]", " ", t)                      # keep c++, c#, node.js, ci/cd (a leading dot is dropped: .net -> net)
    t = re.sub(r"(?<![a-z0-9])[./]+|[./]+(?![a-z0-9])", " ", t)
    return re.sub(r"\s+", " ", t).strip()
