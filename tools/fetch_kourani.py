"""Download the Kourani et al. benchmark texts used as BPMN scenarios and check them against the
blob hashes in meta.yaml. The source repository has no license, so the texts are not part of this one."""

import hashlib
import sys
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent / "eval" / "scenarios" / "bpmn"
RAW = "https://raw.githubusercontent.com/humam-kourani/EvaluatingLLMsProcessModeling/{commit}/{file}"


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main() -> int:
    failed = 0
    for meta_path in sorted(ROOT.glob("k*/meta.yaml")):
        src = yaml.safe_load(meta_path.read_text(encoding="utf-8"))["source"]
        target = meta_path.parent / "scenario.md"
        if target.exists() and blob_sha(target.read_bytes()) == src["blob_sha"]:
            print(f"{meta_path.parent.name}: present")
            continue
        data = httpx.get(RAW.format(**src), follow_redirects=True, timeout=30).raise_for_status().content
        if blob_sha(data) != src["blob_sha"]:
            print(f"{meta_path.parent.name}: hash mismatch, not written")
            failed += 1
            continue
        target.write_bytes(data)
        print(f"{meta_path.parent.name}: fetched")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
