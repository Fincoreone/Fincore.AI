"""Chat history must never be wiped or lose messages.

Uses a fake in-memory S3, so these touch no real data.
"""
import io
import json

import pytest
from botocore.exceptions import ClientError

import server

OLD_CHAT = {"schema_version": 2, "messages": [{"role": "user", "content": "old"}]}


def s3_error(code):
    return ClientError({"Error": {"Code": code}}, "S3")


class FakeS3:
    """Holds one file and follows S3's IfMatch / IfNoneMatch rules."""

    def __init__(self, data=None):
        self.body = json.dumps(data) if data else None
        self.version = 0
        self.read_error = None
        self.after_read = None  # runs once, between a read and its save

    def get_object(self, **kwargs):
        if self.read_error:
            raise self.read_error
        body, etag = self.body, str(self.version)
        if self.after_read:
            action, self.after_read = self.after_read, None
            action()
        if body is None:
            raise s3_error("NoSuchKey")
        return {"Body": io.BytesIO(body.encode()), "ETag": etag}

    def put_object(self, Body, IfMatch=None, IfNoneMatch=None, **kwargs):
        if IfMatch is not None and IfMatch != str(self.version):
            raise s3_error("PreconditionFailed")
        if IfNoneMatch == "*" and self.body is not None:
            raise s3_error("PreconditionFailed")
        self.body = Body
        self.version += 1

    def contents(self):
        return [m["content"] for m in json.loads(self.body)["messages"]]


def use(monkeypatch, fake):
    monkeypatch.setattr(server, "_s3", lambda: fake)
    return fake


def save(text):
    server.save_message("test-user", text, "user", "test-bucket")


def test_new_user_starts_a_history(monkeypatch):
    s3 = use(monkeypatch, FakeS3())
    save("hello")
    assert s3.contents() == ["hello"]


def test_message_is_added_to_existing_history(monkeypatch):
    s3 = use(monkeypatch, FakeS3(OLD_CHAT))
    save("new")
    assert s3.contents() == ["old", "new"]


@pytest.mark.parametrize("error", [s3_error("AccessDenied"), TimeoutError()])
def test_failed_read_never_wipes_history(monkeypatch, error):
    s3 = use(monkeypatch, FakeS3(OLD_CHAT))
    s3.read_error = error
    with pytest.raises(type(error)):
        save("new")
    assert s3.contents() == ["old"]


@pytest.mark.parametrize("existing, expected", [
    (OLD_CHAT, ["old", "first", "second"]),
    (None, ["first", "second"]),
])
def test_simultaneous_messages_are_both_kept(monkeypatch, existing, expected):
    s3 = use(monkeypatch, FakeS3(existing))
    s3.after_read = lambda: save("first")  # sneaks in mid-save
    save("second")
    assert s3.contents() == expected