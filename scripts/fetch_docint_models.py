"""Download only explicitly allowlisted public model files into a new local directory.

Do not use this acquisition step for inference or for private documents.
The weight digests and revision are pinned in source.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from document_intelligence.model_manifest import MODELS, verify_model


def fetch(kind, root):
    spec = MODELS[kind]
    destination = root / kind
    if destination.exists():
        return verify_model(destination, kind)
    with TemporaryDirectory(dir=root, prefix=f".{kind}-") as tmp:
        staging = Path(tmp) / kind
        staging.mkdir()

        def download(filename):
            target = staging / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{filename}"
            limit = spec["weight_bytes"] if filename == "model.safetensors" else 8 * 1024 * 1024
            count = 0
            with (
                urlopen(
                    Request(url, headers={"User-Agent": "docint-public-model-acquisition/1"}),
                    timeout=90,
                ) as response,
                target.open("xb") as output,
            ):
                if not response.geturl().startswith("https://"):
                    raise ValueError("Unexpected non-HTTPS model download")
                while chunk := response.read(1024 * 1024):
                    count += len(chunk)
                    if count > limit:
                        raise ValueError(f"Model file exceeds expected limit: {filename}")
                    output.write(chunk)
            if not count:
                raise ValueError(f"Empty model file: {filename}")
            print(f"{kind}/{filename}: {count} bytes", flush=True)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(download, spec["files"]))
        info = verify_model(staging, kind)
        # Refuse replacing an existing model directory.
        staging.rename(destination)
        return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--kind", choices=(*MODELS, "both", "unit-experiment"), default="both")
    args = parser.parse_args()
    args.model_dir.mkdir(parents=True, exist_ok=True)
    kinds = (
        list(MODELS)
        if args.kind == "unit-experiment"
        else ["embedding", "generation"]
        if args.kind == "both"
        else [args.kind]
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda k: fetch(k, args.model_dir), kinds))
    print(json.dumps(dict(zip(kinds, results, strict=True)), indent=2))


if __name__ == "__main__":
    main()
