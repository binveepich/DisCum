"""Open two independent DisCum sessions and check their account IDs."""

import argparse
import os
import sys
from contextlib import ExitStack
from queue import Empty, Queue
from threading import Thread
from time import monotonic

from discum import Client


TOKEN_VARIABLES = ("DISCUM_TOKEN_1", "DISCUM_TOKEN_2")


def run_gateway(client, label, results):
    gateway = client.gateway

    @gateway.command
    def report_ready(response):
        if response.event.ready:
            results.put((label, gateway.session.user.get("id")))

    try:
        gateway.run(auto_reconnect=False)
    finally:
        results.put((label, None))


def check_sessions(tokens, timeout):
    results = Queue()
    workers = []
    with ExitStack() as resources:
        for index, token in enumerate(tokens, start=1):
            client = Client(token=token, log=False)
            resources.callback(client.s.close)
            label = f"Client {index}"
            worker = Thread(target=run_gateway, args=(client, label, results),
                            name=label, daemon=True)
            workers.append((client.gateway, worker))

        try:
            for _, worker in workers:
                worker.start()

            accounts = {}
            deadline = monotonic() + timeout
            while len(accounts) < len(tokens):
                remaining = max(0, deadline - monotonic())
                try:
                    label, account_id = results.get(timeout=remaining)
                except Empty:
                    raise RuntimeError("Timed out waiting for both Gateway sessions to become ready.") from None
                if not account_id:
                    raise RuntimeError(f"{label} disconnected or returned no account ID.")
                accounts[label] = account_id

            if len(set(accounts.values())) != len(tokens):
                raise RuntimeError("Both sessions reported the same account ID.")
            for label in sorted(accounts):
                print(f"{label} ready (account …{accounts[label][-4:]})")
        finally:
            for gateway, worker in workers:
                if worker.is_alive():
                    gateway.close()
            for _, worker in workers:
                if worker.ident is not None:
                    worker.join(timeout=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=45, help="Seconds to wait for both READY events.")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be at least one second.")

    tokens = tuple(os.environ.get(variable, "").strip() for variable in TOKEN_VARIABLES)
    if not all(tokens):
        parser.error(f"Set both {TOKEN_VARIABLES[0]} and {TOKEN_VARIABLES[1]}.")
    if tokens[0] == tokens[1]:
        parser.error("Use tokens from two distinct accounts.")
    try:
        check_sessions(tokens, args.timeout)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
