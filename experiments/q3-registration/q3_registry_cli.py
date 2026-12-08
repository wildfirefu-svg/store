"""Offline synthetic response consumer. Never contacts or mutates a registry.

stdin is a captured response; --request-hex preserves original request bytes.
No file, database, source message or A/S is opened. There is no peer transport
or authority assertion. A production client must authenticate before consuming.
Exit 0 only means a complete diagnostic response was checked.
"""
from __future__ import annotations

import argparse
import sys

from q3_registry_errors import ERROR_EXITS, error_response, parse_error_response
from q3_registry_protocol import (
    ProtocolError, canonical, decode_json, parse_mutation, parse_query, require, text,
)
from q3_registry_responses import parse_mutation_response, parse_query_response


def _request(raw, repo_id, mode):
    require(type(repo_id) is str and repo_id.startswith("synthetic:") and
            len(repo_id) > len("synthetic:"), "synthetic repo only")
    require(mode in ("query", "mutation"), "response consumer mode")
    return (parse_query if mode == "query" else parse_mutation)(raw, repo_id)


def consume_response(raw, request_raw, repo_id, mode):
    request = _request(request_raw, repo_id, mode)
    data = decode_json(raw)
    if type(data) is dict and "code" in data:
        value = parse_error_response(raw, request["request_id"])
        return value, ERROR_EXITS[value["code"]]
    parse = parse_query_response if mode == "query" else parse_mutation_response
    return parse(raw, request_raw, repo_id), 0


def evaluate(raw, request_raw, repo_id, mode):
    request_id = None
    try:
        # Preserve a strictly parsed ID even when another request field fails.
        envelope = decode_json(request_raw)
        require(canonical(envelope) == request_raw and type(envelope) is dict,
                "canonical request envelope")
        text(envelope.get("request_id"))
        request_id = envelope["request_id"]
        _request(request_raw, repo_id, mode)
        return consume_response(raw, request_raw, repo_id, mode)
    except Exception as error:
        # Unknown failures never become successful diagnostic objects. Do not
        # serialize arbitrary exception details into the closed error schema.
        code = error.code if isinstance(error, ProtocolError) else "AUTHORITY_UNAVAILABLE"
        if type(code) is not str or code not in ERROR_EXITS:
            code = "AUTHORITY_UNAVAILABLE"
        return error_response(code, request_id), ERROR_EXITS[code]


def _hex(value):
    try:
        return bytes.fromhex(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("request must be hexadecimal bytes") from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("query", "mutation"), required=True)
    parser.add_argument("--repo-id", required=True)
    parser.add_argument("--request-hex", type=_hex, required=True)
    args = parser.parse_args(argv)
    value, exit_code = evaluate(sys.stdin.buffer.read(), args.request_hex, args.repo_id, args.mode)
    sys.stdout.buffer.write(canonical(value))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
