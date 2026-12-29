"""Mantis Extractor on its own, from the examples in its repository."""

import spacy
from mantis_extractor import Matcher

TEXT = "Patient had a Heart Attack and high blood pressure."


def test_matcher_from_mapping(terms_mapping):
    matcher = Matcher.from_mapping(str(terms_mapping), lowercase=True)
    best = {(g[0].text, g[0].concept_id, g[0].similarity) for g in matcher.match(TEXT)}
    assert best == {
        ("Heart Attack", "C9000001", 1.0),
        ("high blood pressure", "C9000002", 1.0),
    }


def test_component_in_blank_pipeline(terms_index):
    nlp = spacy.blank("en")
    nlp.add_pipe(
        "mantis_extractor",
        config={"sources": {"terms": {"index": str(terms_index)}}, "result_type": "ents"},
    )
    assert [(e.text, e.label_, e._.similarity) for e in nlp(TEXT).ents] == [
        ("Heart Attack", "C9000001", 1.0),
        ("high blood pressure", "C9000002", 1.0),
    ]


def test_threshold(terms_index):
    # A misspelled term matches only when the threshold allows it.
    def labels(threshold):
        nlp = spacy.blank("en")
        nlp.add_pipe(
            "mantis_extractor",
            config={
                "sources": {"terms": {"index": str(terms_index), "threshold": threshold}},
                "result_type": "ents",
            },
        )
        return [ent.label_ for ent in nlp("Patient has high blood presure.").ents]

    assert labels(1.0) == []
    assert labels(0.7) == ["C9000002"]
