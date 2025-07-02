"""CLI entry point for the Creatine framework.

Usage:
    python -m creatine runserver app:app
    python -m creatine runserver app:app --host 0.0.0.0 --port 5000
"""

import argparse
import importlib
import logging
import sys
from typing import Any


def import_app(app_path: str) -> Any:
    """Import an application from a 'module:attribute' path.

    Args:
        app_path: Import path like 'app:app' or 'myapp.main:application'.

    Returns:
        The imported application object.

    Raises:
        SystemExit: If the module or attribute cannot be found.
    """
    module_path, _, attr = app_path.partition(":")
    if not attr:
        attr = "app"

    try:
        module = importlib.import_module(module_path)
    except ImportError as e:
        print(f"Error: Could not import module '{module_path}': {e}")
        sys.exit(1)

    try:
        return getattr(module, attr)
    except AttributeError:
        print(f"Error: Module '{module_path}' has no attribute '{attr}'")
        sys.exit(1)


def runserver(args: argparse.Namespace) -> None:
    """Start the development server using wsgiref."""
    from wsgiref.simple_server import make_server

    # Configure logging so LoggingMiddleware output is visible
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    app = import_app(args.app)

    print(f"\n  Creatine dev server")
    print(f"  http://{args.host}:{args.port}")
    print(f"  Press Ctrl+C to stop.\n")

    server = make_server(args.host, args.port, app)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


def main() -> None:
    """Parse CLI arguments and dispatch to the appropriate command."""
    parser = argparse.ArgumentParser(
        prog="creatine",
        description="Creatine — A Python Web Framework",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # runserver command
    server_parser = subparsers.add_parser(
        "runserver", help="Start the development server"
    )
    server_parser.add_argument(
        "app",
        help="Application path (module:attribute), e.g. app:app",
    )
    server_parser.add_argument(
        "--host", default="127.0.0.1", help="Host to bind to (default: 127.0.0.1)"
    )
    server_parser.add_argument(
        "--port", type=int, default=8000, help="Port to bind to (default: 8000)"
    )

    args = parser.parse_args()

    if args.command == "runserver":
        runserver(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
