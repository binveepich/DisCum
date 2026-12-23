# Stydis optimizations in DisCum

This branch adapts changes from [UwU-Stydis](https://github.com/binveepich/UwU-Stydis/tree/d689c0ce865782725b28b024afc1ea3a0507365e/discum) to the DisCum upstream baseline at `3a3d933`. The branch is distributed under [GPLv3](COPYING) and retains the [original upstream copyright and MIT notice](LICENSE).

- REST requests get a default connect and read timeout. Request helpers preserve the caller's header overrides and interaction data.
- The Gateway tracks server sequence numbers, checks heartbeat acknowledgments, applies bounded retry delays, and stops on fatal close codes. Handler execution uses a fixed-size pool.
- READY parsing and session access handle missing fields. Upstream mappings for channel and relationship types are preserved.
- The port keeps the upstream authentication, client identification, telemetry, and button request behavior. Stydis-specific build discovery, client profiles, and outgoing opcode restrictions remain in the Stydis snapshot.

The branch requires Python 3.9 or later. Each Client owns its Gateway session and cache. Create a separate Client per account. Existing accessors such as `client.gateway.session.guild(guild_id)` read and update that Client's cache, including after a fresh READY.

See [the two-client example](examples/readme.md#check-two-independent-sessions) for an end-to-end smoke test.
