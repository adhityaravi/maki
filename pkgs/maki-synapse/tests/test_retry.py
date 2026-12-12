import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from maki_common.claude import TokenUsage
from maki_synapse import main


@pytest.mark.parametrize("error, detail", [(TimeoutError, "upstream timeout"), (RuntimeError, "upstream error")])
def test_failed_json_retry_logs_first_call_usage(monkeypatch, caplog, error, detail):
    usage = TokenUsage(input_tokens=42, output_tokens=7)
    invoke = AsyncMock(side_effect=[("invalid JSON", usage), error("private detail")])
    monkeypatch.setattr(main, "invoke_claude", invoke)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(main._invoke_with_json_retry("hello", "", json_mode=True, request_id="req-1"))

    assert invoke.await_count == 2
    assert exc.value.status_code == 502
    assert exc.value.detail == detail
    record = caplog.records[-1]
    assert record.request_id == "req-1"
    assert record.token_usage == usage.to_log_dict()
