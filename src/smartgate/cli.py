"""Command-line entry point for SmartGate."""

from __future__ import annotations

import argparse
from importlib.metadata import PackageNotFoundError, version

import httpx
import uvicorn

from smartgate import __version__
from smartgate.gate import GateState, get_controller
from smartgate.recognition import PlateValidator
from smartgate.scanner import Scanner


def _prog_version() -> str:
    try:
        return version("smartgate")
    except PackageNotFoundError:
        return __version__


def main() -> None:
    parser = argparse.ArgumentParser(prog="smartgate", description="SmartGate System")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {_prog_version()}",
    )
    sub = parser.add_subparsers(dest="command", help="commands")

    p_status = sub.add_parser("status", help="show gate state")
    p_status.set_defaults(func=_cmd_status)

    p_open = sub.add_parser("open", help="open the gate")
    p_open.set_defaults(func=_cmd_open)

    p_close = sub.add_parser("close", help="close the gate")
    p_close.set_defaults(func=_cmd_close)

    p_scan = sub.add_parser("scan", help="scan license plate via camera")
    p_scan.add_argument("--timeout", type=int, default=30, help="timeout in seconds")
    p_scan.add_argument("--api-url", default="http://localhost:8000", help="backend API URL")
    p_scan.add_argument("-c", "--continuous", action="store_true", help="continuous scan mode")
    p_scan.set_defaults(func=_cmd_scan)

    p_serve = sub.add_parser("serve", help="start the web dashboard server")
    p_serve.add_argument("--port", type=int, default=8000, help="port to listen on")
    p_serve.set_defaults(func=_cmd_serve)

    args = parser.parse_args()
    if args.command is None:
        _cmd_status(args)
        return
    args.func(args)


def _cmd_status(_args: argparse.Namespace) -> None:
    ctrl = get_controller()
    label = "open" if ctrl.state is GateState.OPEN else "closed"
    print(f"Gate is {label}.")


def _cmd_open(_args: argparse.Namespace) -> None:
    get_controller().open()
    print("Gate opened.")


def _cmd_close(_args: argparse.Namespace) -> None:
    get_controller().close()
    print("Gate closed.")


def _cmd_scan(args: argparse.Namespace) -> None:
    scanner = Scanner()
    validator = PlateValidator()
    
    def on_plate_found(plate: str):
        if validator.is_authorized(plate):
            print(f"Success: Plate {plate} is AUTHORIZED.")
            get_controller().open()
            print("Gate opened successfully.")
            _report_scan(args.api_url, plate, True)
        else:
            print(f"Access Denied: Plate {plate} is NOT authorized.")
            _report_scan(args.api_url, plate, False)

    if args.continuous:
        scanner.run_loop(on_plate=on_plate_found)
    else:
        plate = scanner.run_loop(timeout_sec=args.timeout)
        if not plate:
            print("No valid license plate detected or scan timed out.")
            return

        print(f"Detected Plate: {plate}")
        on_plate_found(plate)


def _report_scan(api_url: str, plate: str, authorized: bool) -> None:
    """Sends the scan result to the backend API."""
    try:
        with httpx.Client() as client:
            client.post(f"{api_url}/api/logs", json={"plate": plate, "authorized": authorized})
    except Exception as e:
        print(f"Warning: Could not report to backend: {e}")


def _cmd_serve(args: argparse.Namespace) -> None:
    """Starts the FastAPI server with Uvicorn."""
    print(f"Starting SmartGate Dashboard on http://localhost:{args.port}")
    uvicorn.run("smartgate.api:app", host="0.0.0.0", port=args.port, reload=True)


if __name__ == "__main__":
    main()
