"""Gift FUSION command line entry point."""

import sys


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print("Gift FUSION: divergent rounds between artificial intelligences, judged by executable proof.")
        print("Commands: plant <seed.yaml> | status | merge <run_id>")
        return 0
    if args[0] == "status":
        print("No run found in this folder yet. Plant a seed first: fusion plant seed.yaml")
        return 0
    print(f"Unknown command: {args[0]}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
