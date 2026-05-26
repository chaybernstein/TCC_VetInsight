from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.nlp_processor import NLPProcessor
from vetinsight.terminology import VetTerminology


def test_default_aliases_group_abbreviations() -> None:
    terminology = VetTerminology()

    assert terminology.canonicalize("ALT") == "ALANINA AMINOTRANSFERASE"
    assert terminology.canonicalize("TGP") == "ALANINA AMINOTRANSFERASE"
    assert terminology.are_equivalent("IV", "EV") is True


def test_group_terms_returns_canonical_buckets() -> None:
    terminology = VetTerminology()

    grouped = terminology.group_terms(["ALT", "TGP", "Creat", "Creatinina"])

    assert "ALANINA AMINOTRANSFERASE" in grouped
    assert grouped["ALANINA AMINOTRANSFERASE"] == ["ALT", "TGP"]
    assert grouped["CREATININA"] == ["Creat", "Creatinina"]


def test_nlp_processor_normalize_name_uses_terminology() -> None:
    processor = NLPProcessor(model_name="pt")

    assert processor.normalize_name("tgp") == "ALANINA AMINOTRANSFERASE"
    assert processor.normalize_name("ev") == "INTRAVENOSO"
