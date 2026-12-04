"""Which models may receive the budget."""

import privacy

LOCAL = ("ollama",)


def test_local_models_need_no_confirmation():
    assert privacy.may_send("ai_task.local", "ollama", None, LOCAL)


def test_other_models_need_confirmation_for_that_entity():
    assert not privacy.may_send("ai_task.cloud", "openai_conversation", None, LOCAL)
    assert not privacy.may_send("ai_task.cloud", "openai_conversation", "ai_task.other", LOCAL)
    assert privacy.may_send("ai_task.cloud", "openai_conversation", "ai_task.cloud", LOCAL)
    assert not privacy.may_send("ai_task.gone", "", None, LOCAL)
