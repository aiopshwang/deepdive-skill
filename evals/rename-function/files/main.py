import sys

from greeting import greet


def main(argv):
    names = argv[1:] or ["손님"]
    for name in names:
        print(greet(name))
    print(greet("모두", polite=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
