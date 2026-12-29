import pytest
from mantis_extractor import build_index_from_mapping
from spacy.tokens.underscore import Underscore

# The small vocabulary from the Mantis Extractor README.
TERMS_CSV = "id,term\nC9000001,heart attack\nC9000002,high blood pressure\n"
TERMS_TOML = """
[[file]]
path = "terms.csv"
delimiter = ","
header = true
quoting = false
id = "id"
terms = [{ column = "term" }]
"""


@pytest.fixture(autouse=True)
def restore_span_extensions():
    """Put spaCy's span extensions back after each test.

    Creating a Mantis Extractor component replaces span._.similarity and span._.semtypes with
    read-only versions, which would break the QuickUMLS tests that run later in this process.
    Create the component inside the test (or a function-scoped fixture), so this covers it.
    """
    saved = dict(Underscore.span_extensions)
    yield
    Underscore.span_extensions.clear()
    Underscore.span_extensions.update(saved)


@pytest.fixture(scope="session")
def terms_mapping(tmp_path_factory):
    directory = tmp_path_factory.mktemp("mantis_terms")
    (directory / "terms.csv").write_text(TERMS_CSV, encoding="utf-8")
    mapping = directory / "terms.toml"
    mapping.write_text(TERMS_TOML, encoding="utf-8")
    return mapping


@pytest.fixture(scope="session")
def terms_index(terms_mapping):
    index = terms_mapping.with_name("terms.mantis")
    build_index_from_mapping(str(terms_mapping), str(index), lowercase=True)
    return index
