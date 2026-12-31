import pytest

pytest.importorskip("ipywidgets")

import spacy

from medspacy import visualization


@pytest.fixture
def rendered(monkeypatch):
    calls = []

    def visualize_ent(doc, **kwargs):
        calls.append(doc.text)
        return doc.text

    monkeypatch.setattr(visualization, "visualize_ent", visualize_ent)
    return calls


@pytest.fixture
def widgets():
    created = []
    yield created
    for widget in created:
        widget.slider.unobserve_all()
        widget.radio.unobserve_all()
        widget.slider.close()
        widget.radio.close()
        widget.output.close()


@pytest.fixture
def docs():
    nlp = spacy.blank("en")
    return [nlp(text) for text in ["first", "second", "third", "fourth"]]


@pytest.mark.parametrize("replacement_count", [1, 4, 2])
def test_set_docs_replaces_and_displays_documents(docs, rendered, widgets, replacement_count):
    widget = visualization.MedspaCyVisualizerWidget(docs[:2])
    widgets.append(widget)
    widget.slider.value = 1
    rendered.clear()

    replacement = list(reversed(docs))[:replacement_count]
    widget.set_docs(replacement)

    assert widget.docs is replacement
    assert widget.slider.value == 0
    assert widget.slider.max == replacement_count - 1
    assert rendered[-1] == replacement[0].text

    widget._on_click_next(None)
    if replacement_count > 1:
        assert widget.slider.value == 1
        assert rendered[-1] == replacement[1].text
    else:
        assert widget.slider.value == 0
