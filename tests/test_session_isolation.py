import json
import unittest
import zlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from discum import Client
from discum.gateway.session import Session


def ready_data(account_id, guild_ids=("guild",)):
    return {
        "session_id": f"session-{account_id}",
        "user": {"id": account_id},
        "guilds": [{"id": guild_id, "name": account_id, "channels": []}
                   for guild_id in guild_ids],
        "private_channels": [{"id": "dm", "type": 1, "name": account_id}],
        "relationships": [{"id": "friend", "type": 1, "nickname": account_id}],
        "user_guild_settings": {"entries": [{"guild_id": "guild", "label": account_id}]},
    }


def deliver(gateway, kind, data):
    # Each fixture uses an independent, freshly opened compression stream.
    gateway.interval = 40
    gateway._zlib = zlib.decompressobj()
    payload = json.dumps({"op": 0, "s": 1, "t": kind, "d": data}).encode()
    gateway.on_message(None, zlib.compress(payload))


class ClientSessionTests(unittest.TestCase):
    def new_client(self, name):
        with patch.object(Client, "getSuperProperties", return_value={"browser_user_agent": "test"}):
            client = Client(token=f"fixture-{name}", x_fingerprint="", log=False)
        self.addCleanup(client.s.close)
        return client

    def test_concurrent_clients_isolate_ready_events_and_view_writes(self):
        alice = self.new_client("alice")
        deliver(alice.gateway, "READY", ready_data("alice"))
        bob = self.new_client("bob")
        self.assertEqual(alice.gateway.session.user["id"], "alice")
        events_delivered = Barrier(2, timeout=5)

        def drive(client, account_id):
            gateway = client.gateway
            deliver(gateway, "READY", ready_data(account_id))
            deliver(gateway, "READY_SUPPLEMENTAL", {
                "guilds": [{"id": "guild", "voice_states": [{"user_id": account_id}]}],
            })
            events_delivered.wait()
            session = gateway.session
            session.guild("guild").updateOneMember("same-member", {"owner": account_id})
            session.DM("dm").updateData({"topic": account_id})
            session.updateUserSettings({"owner": account_id})
            events_delivered.wait()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(drive, alice, "alice")
            second = pool.submit(drive, bob, "bob")
            first.result()
            second.result()

        for client, account_id in ((alice, "alice"), (bob, "bob")):
            session = client.gateway.session
            self.assertEqual(session.user["id"], account_id)
            self.assertEqual(session.guild("guild").name, account_id)
            self.assertEqual(session.guild("guild").members["same-member"]["owner"], account_id)
            self.assertEqual(session.guild("guild").voiceStates, [{"user_id": account_id}])
            self.assertEqual(session.DM("dm").data["topic"], account_id)
            self.assertEqual(session.relationship("friend").data["nickname"], account_id)
            self.assertEqual(session.userGuildSetting("guild").data["label"], account_id)
            self.assertEqual(session.userSettings["owner"], account_id)

    def test_fresh_ready_keeps_only_own_members_for_existing_guilds(self):
        first = self.new_client("first")
        second = self.new_client("second")
        for client, name in ((first, "first"), (second, "second")):
            deliver(client.gateway, "READY", ready_data(name))
            client.gateway.session.guild("guild").updateOneMember("member", {"owner": name})

        first.gateway.resetMembersOnSessionReconnect = False
        view = first.gateway.session.guild("guild")
        deliver(first.gateway, "READY", ready_data("first", ("guild", "new-guild")))
        self.assertEqual(view.members, {"member": {"owner": "first"}})
        self.assertEqual(first.gateway.session.guild("new-guild").members, {})
        self.assertEqual(second.gateway.session.guild("guild").members,
                         {"member": {"owner": "second"}})
        self.assertEqual(second.gateway.session.guildIDs, ["guild"])

    def test_sessions_take_ownership_of_shared_nested_input(self):
        state = {"guilds": {"guild": {"name": "original", "members": {}}}}
        supplemental = {"voice_states": {"guild": [{"user_id": "original"}]}}
        first = Session(state, supplemental)
        second = Session(state, supplemental)
        first.guild("guild").updateData({"name": "first"})
        first.guild("guild").voiceStates[0]["user_id"] = "first"
        self.assertEqual(second.guild("guild").name, "original")
        self.assertEqual(second.guild("guild").voiceStates, [{"user_id": "original"}])
        self.assertEqual(state["guilds"]["guild"]["name"], "original")
        self.assertEqual(supplemental["voice_states"]["guild"][0]["user_id"], "original")

        view = first.guild("guild")
        first.setSettingsReady(state)
        first.setSettingsReadySupp(supplemental)
        self.assertEqual(view.name, "original")
        self.assertEqual(view.voiceStates, [{"user_id": "original"}])


if __name__ == "__main__":
    unittest.main()
