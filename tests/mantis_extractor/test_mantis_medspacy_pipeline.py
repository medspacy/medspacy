"""Mantis Extractor inside a medspacy.load() pipeline."""

import subprocess
import sys
import textwrap

import medspacy
from medspacy.ner import TargetRule

TEXT = "No evidence of heart attack. Patient has high blood pressure."


def load_pipeline(index, **config):
    nlp = medspacy.load()
    nlp.add_pipe(
        "mantis_extractor",
        config={"sources": {"terms": {"index": str(index)}}, **config},
        before="medspacy_context",
    )
    return nlp


def test_context_modifies_mantis_entities(terms_index):
    doc = load_pipeline(terms_index, result_type="ents")(TEXT)
    assert [(e.text, e.label_, e._.is_negated) for e in doc.ents] == [
        ("heart attack", "C9000001", True),
        ("high blood pressure", "C9000002", False),
    ]


def test_group_output_is_default(terms_index):
    doc = load_pipeline(terms_index)(TEXT)
    assert len(doc.ents) == 0
    assert {(s.text, s.label_, s._.similarity) for s in doc.spans["medspacy_spans"]} == {
        ("heart attack", "C9000001", 1.0),
        ("high blood pressure", "C9000002", 1.0),
    }


def test_context_modifies_span_group(terms_index):
    # ConText reads doc.ents unless told to read the span group.
    nlp = load_pipeline(terms_index)
    nlp.get_pipe("medspacy_context").input_span_type = "group"
    doc = nlp(TEXT)
    assert {(s.text, s._.is_negated) for s in doc.spans["medspacy_spans"]} == {
        ("heart attack", True),
        ("high blood pressure", False),
    }


def test_keeps_target_matcher_entities(terms_index):
    nlp = load_pipeline(terms_index, result_type="ents")
    nlp.get_pipe("medspacy_target_matcher").add(TargetRule("aspirin", "MEDICATION"))
    doc = nlp("Took aspirin after a heart attack.")
    assert [(e.text, e.label_) for e in doc.ents] == [
        ("aspirin", "MEDICATION"),
        ("heart attack", "C9000001"),
    ]


def test_pipe_n_process_with_spawn(terms_index):
    # Runs in a fresh interpreter with spawn forced, so this also covers Linux CI.
    # Uses span groups: ConText can't yet send a doc with entities between processes, because
    # its context_graph holds Span objects, whichever component made the entities.
    code = textwrap.dedent(
        """
        import multiprocessing as mp
        import sys
        import medspacy

        def matches(docs):
            return [
                [(s.text, s.label_, s._.similarity) for s in d.spans["medspacy_spans"]]
                for d in docs
            ]

        if __name__ == "__main__":
            mp.set_start_method("spawn", force=True)
            nlp = medspacy.load()
            config = {"sources": {"terms": {"index": sys.argv[1]}}}
            nlp.add_pipe("mantis_extractor", config=config, before="medspacy_context")
            texts = ["No evidence of heart attack.", "Patient has high blood pressure."] * 4
            serial = matches(nlp.pipe(texts))
            assert all(len(doc) == 1 for doc in serial)
            assert serial == matches(nlp.pipe(texts, n_process=2, batch_size=2))
            print("ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", code, str(terms_index)],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().endswith("ok")
