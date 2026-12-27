import argparse

from .config import load_env
from .server import serve


def main():
    parser = argparse.ArgumentParser(description="Support assistant")
    parser.add_argument("--demo", action="store_true", help="use scripted answers instead of the Claude API")
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()

    load_env()
    if options.demo:
        from .demo import DemoModel

        model = DemoModel()
    else:
        try:
            from .claude import Claude

            model = Claude()
        except ImportError:
            raise SystemExit("Install the requirements first, or start with --demo.")
    serve(model, options.port)


if __name__ == "__main__":
    main()
