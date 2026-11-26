from app.grounding import extract_technical_tokens, find_unsupported

CONTEXT = (
    "Run SELECT * FROM pg_stat_activity WHERE state = 'active'; to find queries."
    " Terminate with pg_cancel_backend(pid). Increase max_connections."
)


def test_extracts_distinct_inline_code():
    answer = "Use `pg_cancel_backend(pid)` then `pg_cancel_backend(pid)` and `df -h`."
    assert extract_technical_tokens(answer) == ["pg_cancel_backend(pid)", "df -h"]


def test_supported_details_pass():
    answer = "Run `pg_cancel_backend(pid)` and raise `max_connections`."
    assert find_unsupported(answer, CONTEXT) == []


def test_invented_command_is_caught():
    answer = "Run `pg_cancel_backend(pid)` and then `kill -9 1234`."
    assert find_unsupported(answer, CONTEXT) == ["kill -9 1234"]


def test_details_from_the_users_own_question_are_allowed():
    answer = "The `502` error means the upstream failed."
    assert find_unsupported(answer, CONTEXT, query="I get a 502 error") == []


def test_empty_context_flags_every_technical_token():
    assert find_unsupported("Run `df -h`.", "") == ["df -h"]