import argparse
import json
import socket
import sys

HOST = "127.0.0.1"
PORT = 9876


def parse_value(value):
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def build_command(args):
    if args.json:
        return json.loads(args.json)

    cmd = {"action": args.action}
    for item in args.set:
        if "=" not in item:
            raise ValueError(f"Expected key=value, got: {item}")

        key, value = item.split("=", 1)
        cmd[key] = parse_value(value)

    return cmd


def send_command(cmd, host=HOST, port=PORT, timeout=5):
    data = json.dumps(cmd).encode("utf-8")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.sendall(data)
        chunks = []

        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)

    raw = b"".join(chunks).decode("utf-8")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description="Send commands to the Blender MCP add-on.")
    parser.add_argument("action", nargs="?", help="Command action, for example get_viewport_vertices")
    parser.add_argument("--json", help="Full JSON command object")
    parser.add_argument("--set", action="append", default=[], help="Command field as key=value")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--compact", action="store_true", help="Print compact JSON")
    args = parser.parse_args()

    if not args.json and not args.action:
        parser.error("provide an action or --json")

    try:
        cmd = build_command(args)
        result = send_command(cmd, host=args.host, port=args.port, timeout=args.timeout)
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1

    if args.compact:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
