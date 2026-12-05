#!/usr/bin/env python3
"""module entry point"""

from argparse import ArgumentParser, Namespace


def parse_args() -> Namespace:
    parser = ArgumentParser(
        prog='myvim',
        description="simple vim-like TUI text editor that utilizes MVC pattern",
    )

    parser.add_argument(
        'file', required=False, type=str,
        help="file to edit",
    )

    return parser.parse_args()


def main() -> None:
    try:
        args = parse_args()

        # TODO: start editor
    except KeyboardInterrupt:
        print("Caught keyboard interrupt. Exiting...")
        exit(130)
    except Exception as e:
        print(f"Unhandled exception: {e}")
        exit(1)

if __name__ == '__main__':
    main()
