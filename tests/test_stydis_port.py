import copy
import unittest
from unittest.mock import Mock, patch

import requests

from discum.RESTapiwrap import DEFAULT_TIMEOUT, TimeoutSession, Wrapper
from discum.gateway.gateway import GatewayServer
from discum.gateway.session import Session
from discum.gateway.start.parse import StartParse


class RestTests(unittest.TestCase):
    def test_default_and_explicit_timeouts(self):
        with patch.object(requests.Session, "request") as request:
            with TimeoutSession() as session:
                session.get("https://example.invalid")
                session.get("https://example.invalid", timeout=2)
        self.assertEqual(
            [call.kwargs["timeout"] for call in request.call_args_list],
            [DEFAULT_TIMEOUT, 2],
        )

    def test_request_does_not_mutate_caller_headers(self):
        overrides = {"remove": ["Accept"]}
        response = requests.Response()
        response.status_code = 204
        response._content = b""
        with patch.object(TimeoutSession, "request", return_value=response):
            with TimeoutSession() as session:
                Wrapper.sendRequest(session, "get", "https://example.invalid",
                                    headerModifications=overrides, log=False)
        self.assertEqual(overrides, {"remove": ["Accept"]})


class SessionTests(unittest.TestCase):
    def test_ready_handles_missing_members_and_preserves_input(self):
        payload = {"d": {"guilds": [{"id": "1", "channels": [{"id": "2", "type": 15}]}]}}
        previous = copy.deepcopy(payload)
        ready = StartParse.ready(payload)
        self.assertEqual(payload, previous)
        self.assertEqual(ready["guilds"]["1"]["channels"]["2"]["type"], "guild_forum")
        self.assertEqual(ready["guilds"]["1"]["members"], {})
        self.assertEqual(ready["user_guild_settings"]["entries"], [])

    def test_session_accepts_updates_before_supplemental_data(self):
        session = Session({}, {})
        session.removeDmData("absent")
        session.removeGuildData("absent")
        session.setVoiceStateData("1", [])
        self.assertEqual(session.read()[1]["voice_states"], {"1": []})


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.gateway = GatewayServer("wss://example.invalid", "fake-token",
                                     {"browser_user_agent": "test"}, log=False)

    def test_fatal_close_never_retries(self):
        def run_forever(**_):
            self.gateway.on_close(None, 4004, "fixture")

        self.gateway.ws = Mock()
        self.gateway.ws.run_forever.side_effect = run_forever
        self.gateway.run()
        self.gateway.ws.run_forever.assert_called_once()
        self.assertEqual(self.gateway.state, "fatal")
        self.assertIsNone(self.gateway._pool)

    def test_resume_uses_server_sequence_and_run_can_be_reused(self):
        def run_forever(**_):
            self.gateway.on_open(None)

        self.gateway.ws = Mock()
        self.gateway.ws.run_forever.side_effect = run_forever
        for sequence in (0, 41):
            self.gateway.sequence = sequence
            self.gateway.session_id = "fixture"
            self.gateway.resumable = True
            self.gateway.run(auto_reconnect=False)
            self.assertIn('"seq": {}'.format(sequence),
                          self.gateway.ws.send.call_args.args[0])
            self.assertIsNone(self.gateway._pool)


if __name__ == "__main__":
    unittest.main()
