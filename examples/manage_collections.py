"""Manage collections: list them, list subjects, remove a subject or delete a collection.

These calls are free.

Usage: python examples/manage_collections.py                        list your collections
       python examples/manage_collections.py subjects examples      list the subjects in one
       python examples/manage_collections.py remove examples person-b
       python examples/manage_collections.py delete examples        delete it and all its templates
"""
import sys

from _common import client, run, show


def main():
    vs = client()
    cmd, *rest = sys.argv[1:] or ["list"]

    def need(i: int, what: str) -> str:
        if len(rest) <= i:
            sys.exit(f"Missing {what}. See: python examples/manage_collections.py --help")
        return rest[i]

    if cmd in ("-h", "--help"):
        print(__doc__)
    elif cmd == "list":
        show("GET /collections", vs.list_collections())
    elif cmd == "subjects":
        name = need(0, "collection name")
        show(f"GET /collections/{name}/subjects", vs.list_subjects(name, limit=100))
    elif cmd == "remove":
        name, subject = need(0, "collection name"), need(1, "subject id")
        vs.delete_subject(name, subject)
        print(f"Removed {subject} from {name}.")
    elif cmd == "delete":
        name = need(0, "collection name")
        vs.delete_collection(name)
        print(f"Deleted collection {name}.")
    else:
        sys.exit(f'Unknown command "{cmd}". Use list, subjects, remove or delete.')


if __name__ == "__main__":
    run(main)
