"""The stage before common query: exactly that title, or nothing."""
import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pytest

pytest.importorskip("ovos_plugin_manager.templates.pipeline")
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session

import wiki_offline_skill as wiki

_spec = importlib.util.spec_from_file_location("wiki_offline_pipeline", Path(__file__).resolve().parents[1] / "pipeline.py")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)


@pytest.fixture
def stage(skill, monkeypatch):
    monkeypatch.setattr(wiki, "_loaded", {wiki.SKILL_ID})
    return _module.WikiOfflinePipeline(bus=MagicMock(), config={})


def ask(stage, text, lang="en-US", session=None):
    context = {"session": session.serialize()} if session else {}
    return stage.match([text], lang, Message("recognizer_loop:utterance", {}, context))


def test_an_exact_title_is_answered(stage):
    m = ask(stage, "who was charlie chaplin")
    assert m.skill_id == wiki.SKILL_ID and m.match_type == f"question:action.{wiki.SKILL_ID}"
    assert m.match_data["answer"].startswith("Charlie Chaplin was") and m.match_data["phrase"] == "who was charlie chaplin"


def test_an_article_in_front_is_fine(stage):
    assert ask(stage, "what is the Eiffel Tower?")
    assert ask(stage, "tell me about tomato")


@pytest.mark.parametrize("text", [
    "who was charlie chaplen",          # nearly: common query may have something better
    "where is the eiffel tower",        # a map answers that
    "what is the weather",              # no such article
    "play charlie chaplin",
])
def test_the_rest_goes_on(stage, text):
    assert ask(stage, text) is None


def test_other_languages(stage):
    assert ask(stage, "quién fue Charlie Chaplin", "es-ES")
    assert ask(stage, "dónde está la Torre Eiffel", "es-ES") is None
    assert ask(stage, "wer war Charlie Chaplin", "de-DE") is None      # would need a translation


def test_nobody_home(stage, monkeypatch):
    monkeypatch.setattr(wiki, "_loaded", set())
    assert ask(stage, "who was charlie chaplin") is None


def test_a_session_without_the_skill(stage):
    assert ask(stage, "who was charlie chaplin", session=Session(blacklisted_skills=[wiki.SKILL_ID])) is None
