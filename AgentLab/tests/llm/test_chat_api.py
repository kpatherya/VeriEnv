import os
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agentlab.llm import tracking
from agentlab.llm.chat_api import (
    AnthropicModelArgs,
    AzureModelArgs,
    ChatModel,
    OpenAIModelArgs,
    RetryError,
    make_system_message,
    make_user_message,
)

# TODO(optimass): figure out a good model for all tests


def _completion(contents, finish_reason="stop", reasoning_tokens=0):
    choices = [
        SimpleNamespace(
            message=SimpleNamespace(content=content, reasoning=None, tool_calls=None),
            finish_reason=finish_reason,
        )
        for content in contents
    ]
    return SimpleNamespace(
        id="generation-123",
        choices=choices,
        usage=SimpleNamespace(
            prompt_tokens=10,
            completion_tokens=20,
            completion_tokens_details=SimpleNamespace(reasoning_tokens=reasoning_tokens),
        ),
    )


def _mock_chat_model(responses, max_retry=2):
    create = Mock(side_effect=responses)
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    model = ChatModel(
        model_name="test-model",
        client_class=lambda **kwargs: client,
        max_retry=max_retry,
    )
    return model, create


def test_empty_completion_is_logged_retried_and_counted(caplog):
    model, create = _mock_chat_model(
        [_completion([None], finish_reason="length", reasoning_tokens=20), _completion(["ok"])]
    )
    messages = [make_user_message("hello")]

    with tracking.set_tracker() as tracker:
        answer = model(messages)

    assert answer["content"] == "ok"
    assert create.call_count == 2
    assert create.call_args_list[0].kwargs["messages"] == messages
    assert create.call_args_list[1].kwargs["messages"] == messages
    assert tracker.input_tokens == 20
    assert tracker.output_tokens == 40
    assert "generation-123" in caplog.text
    assert "finish_reasons=['length']" in caplog.text
    assert "reasoning_tokens=20" in caplog.text


@pytest.mark.parametrize("contents", [[None], [""], ["  "], []])
def test_empty_completion_exhausts_retries(contents, caplog):
    model, create = _mock_chat_model([_completion(contents), _completion(contents)])

    with pytest.raises(RetryError, match="Empty or non-text completion"):
        model([make_user_message("hello")])

    assert create.call_count == 2
    assert not model.success
    assert "attempt 2/2" in caplog.text


def test_multiple_samples_retry_when_any_completion_is_empty():
    model, create = _mock_chat_model(
        [_completion(["valid", None]), _completion(["first", "second"])]
    )

    answers = model([make_user_message("hello")], n_samples=2)

    assert [answer["content"] for answer in answers] == ["first", "second"]
    assert create.call_count == 2


if "AGENTLAB_LOCAL_TEST" in os.environ:
    skip_tests = os.environ["AGENTLAB_LOCAL_TEST"] != "1"
else:
    skip_tests = False


@pytest.mark.pricy
@pytest.mark.skipif(skip_tests, reason="Skipping on remote as Azure is pricy")
@pytest.mark.skipif(
    not os.getenv("AZURE_OPENAI_API_KEY"), reason="Skipping as Azure API key not set"
)
def test_api_model_args_azure():
    model_args = AzureModelArgs(
        model_name="gpt-4.1-nano",
        deployment_name="gpt-4.1-nano",
        max_total_tokens=8192,
        max_input_tokens=8192 - 512,
        max_new_tokens=512,
        temperature=1e-1,
    )
    model = model_args.make_model()

    messages = [
        make_system_message("You are an helpful virtual assistant"),
        make_user_message("Give the third prime number"),
    ]
    answer = model(messages)

    assert "5" in answer.get("content")


@pytest.mark.pricy
@pytest.mark.skipif(skip_tests, reason="Skipping on remote as Azure is pricy")
@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="Skipping as OpenAI API key not set")
def test_api_model_args_openai():
    model_args = OpenAIModelArgs(
        model_name="gpt-4o-mini",
        max_total_tokens=8192,
        max_input_tokens=8192 - 512,
        max_new_tokens=512,
        temperature=1e-1,
    )
    model = model_args.make_model()

    messages = [
        make_system_message("You are an helpful virtual assistant"),
        make_user_message("Give the third prime number"),
    ]
    answer = model(messages)

    assert "5" in answer.get("content")


@pytest.mark.pricy
@pytest.mark.skipif(skip_tests, reason="Skipping on remote as Anthropic is pricy")
@pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"), reason="Skipping as Anthropic API key not set"
)
def test_api_model_args_anthropic():
    model_args = AnthropicModelArgs(
        model_name="claude-3-haiku-20240307",
        max_total_tokens=8192,
        max_input_tokens=8192 - 512,
        max_new_tokens=512,
        temperature=1e-1,
    )
    model = model_args.make_model()

    messages = [
        make_system_message("You are an helpful virtual assistant"),
        make_user_message("Give the third prime number. Just the number, no explanation."),
    ]
    answer = model(messages)
    assert "5" in answer.get("content")


if __name__ == "__main__":
    test_api_model_args_anthropic()
