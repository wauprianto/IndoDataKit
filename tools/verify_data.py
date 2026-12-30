"""Check committed reference files against the reviewed snapshot."""

from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "src" / "indodatakit" / "data"
HASHES = {
    "sample": "55746a560ce9c2d2d630ff2f364461023eca1e9860bb4a36d797c4eb52b606ef",
    "provinces": "44526346cd05cb64a502336ae81a34ebb782f61f603b0ce051c34c94f58e1fbd",
    "regencies": "b5d59362e312b490cd96aad0236d20cb10684b0af7cabef94cf5b7589cc0a2a8",
    "districts": "7508ac29b2934d4c094b96988d696a03779792ecd221245ae0cf4ff293567868",
    "villages": "d97b37b85fdc9bf065d21df94628787af8ce8381dd831ed15ab168a441f87184",
    "crosswalk": "b468fd1716e42e116d5e200a6cc7655c475dd3d2bad3aec626598e8ac4c05261",
    "holidays": "ee6b14a70da1dc26ea039c3a93b3a5682ea6094f675242b1f6c9267edef26d68",
}


def main() -> None:
    for name, expected in HASHES.items():
        actual = sha256((BASE / f"{name}.csv").read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"Unexpected snapshot for {name}. Observed SHA-256 {actual}")
        print(f"{name} OK")


if __name__ == "__main__":
    main()
