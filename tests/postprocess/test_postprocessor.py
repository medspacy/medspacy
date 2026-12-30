import os, sys
# recent pytest failed because of project directory is not included in sys.path somehow, might due to other configuration issue. Add this for a temp solution
sys.path.append(os.getcwd())
import spacy
from spacy.language import Language
from spacy.tokens import Span, Doc

from medspacy.target_matcher import TargetMatcher, TargetRule
from medspacy.postprocess import Postprocessor
from medspacy.postprocess import PostprocessingRule
from medspacy.postprocess import PostprocessingPattern
from medspacy.postprocess import postprocessing_functions

from typing import Iterable, Union, Literal

import pytest

import re

import tempfile

nlp = spacy.load("en_core_web_sm")

# Simple helper function to remove span groups
def remove_span_group(ent: Span,
    i: int,
    input_type: Literal["ents", "group"] = "ents",
    span_group_name: str = "medspacy_spans"):
    return postprocessing_functions.remove_ent(ent, i, "group", span_group_name)

class TestPostprocessor:
    def test_post_processor(self):
        """Test that the post processor executes a rule."""
        doc = nlp("There is shortness of breath.")
        doc.ents = (Span(doc, 2, 5, "CONDITION"),)

        postprocessor = Postprocessor(nlp)

        # let's add just one single rule with a very simple and naive pattern
        postprocessing_rules = [
            PostprocessingRule(
                patterns=[
                    PostprocessingPattern(lambda ent: ent is not None, True),
                ],
                action=postprocessing_functions.remove_ent,
                description="Remove any entity found."
            ),
        ]

        postprocessor.add(postprocessing_rules)

        doc = postprocessor(doc)

        # make sure we have no entities now (the rules actually ran)

        assert len(doc.ents) == 0

    def test_post_processor_execute_all_rules(self):
        """Test that the post processor executes all configured rules.
            See more here: https://github.com/medspacy/medspacy/issues/213"""
        doc = nlp("There is shortness of breath.")

        # NOTE: Since the issue this reproduces will check for two things which should not be
        # compared, the easiest way to show this is with a multi-word entity
        doc.ents = (Span(doc, 2, 5, "CONDITION"),)

        postprocessor = Postprocessor(nlp)

        # let's add just two rules
        # The first one should not actually perform an action, but is here for the example
        # The second one should actually perform an action, but this tests the expectation issue
        postprocessing_rules = [
            PostprocessingRule(
                patterns=[
                    PostprocessingPattern(lambda ent: ent.text == "SomeOtherEntity", True),
                ],
                action=postprocessing_functions.remove_ent,
                description="Remove an entity with a specific name which will not be in this tests"
            ),
            PostprocessingRule(
                patterns=[
                    PostprocessingPattern(lambda ent: ent is not None, True),
                ],
                action=postprocessing_functions.remove_ent,
                description="Remove any entity found."
            )
        ]

        postprocessor.add(postprocessing_rules)

        doc = postprocessor(doc)

        # make sure we have no entities now (all of the rules actually ran)

        assert len(doc.ents) == 0

    def test_post_processor_execute_all_rules_span_groups(self):
        """Test that the post processor executes all configured rules, but this time with Span Groups
            See more here: https://github.com/medspacy/medspacy/issues/213"""

        matcher = TargetMatcher(nlp, result_type="group")
        matcher.add([TargetRule("shortness of breath", "CONDITION", pattern=[{"LOWER": "shortness"},
                                                                             {"LOWER": "of"},
                                                                             {"LOWER": "breath"}])])
        doc = nlp("There is shortness of breath")
        matcher(doc)
        assert len(doc.spans["medspacy_spans"]) == 1

        # this time it works on group
        postprocessor = Postprocessor(nlp, input_span_type = "group")

        # let's add just two rules
        # The first one should not actually perform an action, but is here for the example
        # The second one should actually perform an action, but this tests the expectation issue
        postprocessing_rules = [
            PostprocessingRule(
                patterns=[
                    PostprocessingPattern(lambda span: span.text == "SomeOtherEntity", True),
                ],
                action=remove_span_group,
                description="Remove an entity with a specific name which will not be in this tests"
            ),
            PostprocessingRule(
                patterns=[
                    PostprocessingPattern(lambda span: span is not None, True),
                ],
                action=remove_span_group,
                description="Remove any entity found."
            )
        ]

        postprocessor.add(postprocessing_rules)

        doc = postprocessor(doc)

        # make sure we have no spans now (all of the rules actually ran)

        assert len(doc.spans["medspacy_spans"]) == 0


    @pytest.mark.parametrize(
        "action,attr",
        [
            (postprocessing_functions.set_negated, "is_negated"),
            (postprocessing_functions.set_uncertain, "is_uncertain"),
            (postprocessing_functions.set_historical, "is_historical"),
            (postprocessing_functions.set_hypothetical, "is_hypothetical"),
            (postprocessing_functions.set_family, "is_family"),
        ],
    )
    def test_set_context_attribute_actions(self, action, attr):
        """Test that each set_* action sets only its own ConText attribute."""
        doc = nlp("Mother has a history of diabetes.")
        doc.ents = (Span(doc, 5, 6, "CONDITION"),)
        ent = doc.ents[0]
        context_attrs = [
            "is_negated",
            "is_uncertain",
            "is_historical",
            "is_hypothetical",
            "is_family",
        ]
        for other in context_attrs:
            assert getattr(ent._, other) is False

        action(ent, 0)

        for other in context_attrs:
            assert getattr(ent._, other) is (other == attr)

        action(ent, 0, value=False)
        assert getattr(ent._, attr) is False
