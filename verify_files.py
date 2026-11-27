"""Verify a complete software distribution with the Python standard library."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import sys


def verify(root):
    manifest = "SHA256SUMS.txt"
    expected = {}
    for line in (root / manifest).read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = PurePosixPath(name)
        if (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
                or path.is_absolute() or ".." in path.parts or name in expected
                or path.as_posix() != name or name == manifest or not path.parts
                or path.parts[0] == ".git" or "\\" in name or ":" in name):
            raise ValueError(f"Invalid manifest entry {name}")
        expected[name] = digest
    actual = set()
    issues = []
    for path in root.rglob("*"):
        name = path.relative_to(root)
        if name.parts[0] == ".git":
            continue
        if path.is_symlink():
            issues.append(f"Unexpected symbolic link: {name}")
        elif path.is_file() and name.as_posix() != manifest:
            actual.add(name.as_posix())
    issues.extend(f"Missing: {name}" for name in sorted(expected.keys() - actual))
    issues.extend(f"Unexpected: {name}" for name in sorted(actual - expected.keys()))
    for name in sorted(actual & expected.keys()):
        if sha256((root / name).read_bytes()).hexdigest() != expected[name]:
            issues.append(f"Digest mismatch: {name}")
    if issues:
        for issue in issues:
            print(issue, file=sys.stderr)
        return 1
    print(f"PASS: {len(expected)} file identities and exact inventory.")
    return 0


if __name__ == "__main__":
    sys.exit(verify(Path(__file__).resolve().parent))
