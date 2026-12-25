"""Wiki Offline first: a stage of its own, right before common query.

Common query asks every skill that knows things at the same time. So a
question this skill can answer from its own articles was asked of Wikipedia
as well: the answer came from the device, the question had left it. And it
took seconds, since common query waits for them all.

This stage looks first. It takes a question only when it has an article with
exactly that title ("who was Ada Lovelace"), so nothing has to be asked
anywhere else. A title that is only nearly the same, "where is …" (which a map
answers better) and languages that need a translation go on to common query,
as before.

    "intents": {"pipeline": ["…", "ovos-wiki-offline-pipeline",
                             "ovos-common-query-pipeline-plugin", "…"]}

The skill speaks the answer the way it does when common query picks it.
"""
from ovos_plugin_manager.templates.pipeline import IntentHandlerMatch, PipelinePlugin

try:
    from . import SKILL_ID, exact_entry, is_loaded
except ImportError:   # the tests load the files on their own
    from wiki_offline_skill import SKILL_ID, exact_entry, is_loaded


class WikiOfflinePipeline(PipelinePlugin):
    """One stage: an article with exactly that title, or nothing."""

    def match(self, utterances, lang, message):
        if not is_loaded():
            return None
        from ovos_bus_client.session import SessionManager
        if SKILL_ID in (SessionManager.get(message).blacklisted_skills or []):
            return None
        for utterance in utterances:
            if isinstance(utterance, (list, tuple)):   # old style: (said, normalized)
                utterance = utterance[0]
            entry = exact_entry(utterance, lang.lower())
            if entry:
                return IntentHandlerMatch(
                    match_type=f"question:action.{SKILL_ID}",
                    match_data={"phrase": utterance, "answer": entry[1], "skill_id": SKILL_ID,
                                "conf": 1.0, "lang": lang},
                    skill_id=SKILL_ID, utterance=utterance)
        return None
