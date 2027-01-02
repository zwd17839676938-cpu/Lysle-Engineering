"""Train and measure an independent embedding candidate on synthetic data only.

The training and vector commands are from the pinned fastText CLI. This harness
does not load existing weights, touch a Lysle index or decide model admission.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile


FASTTEXT = "6c2204ba66776b700095ff73e3e599a908ffd9c3"
SOURCE_SHA256 = "422a86c7a6f7b91c40ecf716c2846c81756df154f4d70ee44f54705dddf4c73d"
TREE_SHA256 = "f85a960f2a73b60ead049b6e4ccb3e10dabb947da731629c1acd277887ce6153"
TOPICS = {"archive", "audit", "identity", "project", "retrieval", "supply", "release", "resource"}
DIMENSION = 32
TRAIN_SPLIT = 96
EVAL_SPLIT = 32


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def checked(path, digest, size):
    assert path.is_file() and not path.is_symlink()
    assert path.stat().st_size == size and sha(path) == digest, f"digest or length mismatch: {path.name}"


def source(archive, tree_file, out):
    checked(archive, SOURCE_SHA256, 4037728)
    assert sha(tree_file) == TREE_SHA256 and tree_file.stat().st_size < 200000
    git = json.loads(tree_file.read_bytes())
    assert git["sha"] == FASTTEXT and git["truncated"] is False
    names = {"LICENSE", "Makefile", "README.md", "docs/supervised-tutorial.md"}
    chosen = {r["path"]: r for r in git["tree"] if r["type"] == "blob"
              and (r["path"].startswith("src/") or r["path"] in names)}
    assert len(chosen) == 32
    out.mkdir(mode=0o700)
    found = {}
    prefix = "fastText-" + FASTTEXT
    with tarfile.open(archive, "r:gz") as tar:
        seen = set()
        for item in tar:
            path = PurePosixPath(item.name)
            assert item.name not in seen and not path.is_absolute() and ".." not in path.parts
            assert path.parts and path.parts[0] == prefix
            assert item.isdir() or item.isfile()
            seen.add(item.name)
            name = "/".join(path.parts[1:])
            if name not in chosen:
                continue
            entry = chosen[name]
            assert item.isfile() and item.size == entry["size"] and item.size < 1000000
            data = tar.extractfile(item).read()
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            assert blob == entry["sha"] and entry["mode"] in {"100644", "100755"}
            dest = out / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open("xb") as file:
                file.write(data)
            found[name] = dict(bytes=len(data), git_blob=blob, sha256=sha(dest))
    assert found.keys() == chosen.keys()
    assert (out / "LICENSE").read_bytes().startswith(b"MIT License")
    emit(dict(commit=FASTTEXT, checked_paths=found, archive_sha256=SOURCE_SHA256, tree_sha256=TREE_SHA256))


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def load_rows(path, expected, per_group):
    assert path.is_file() and not path.is_symlink() and path.stat().st_size < 16000
    rows = [tuple(line.split("\t")) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == expected and all(len(row) == 3 for row in rows)
    assert {topic for topic, _, _ in rows} == TOPICS
    assert Counter((topic, lang) for topic, lang, _ in rows) == {
        (topic, lang): per_group for topic in TOPICS for lang in ("en", "zh")}
    assert len({body for _, _, body in rows}) == len(rows)
    for _, _, body in rows:
        assert body == body.strip() and 8 <= len(body) <= 180
        assert "__label__" not in body and all(ch.isalnum() or ch == " " or ch == "'" for ch in body)
    return rows


def tool(executable, *args, data=None):
    return subprocess.run([str(executable), *map(str, args)], check=True, timeout=45,
                          input=data, text=True, encoding="utf-8", stdout=subprocess.PIPE).stdout


def train(executable, fixtures, out):
    rows = load_rows(fixtures / "train.tsv", TRAIN_SPLIT, 6)
    train_file = out / "train-fasttext.txt"
    with train_file.open("x", encoding="utf-8") as f:
        for topic, _, body in rows:
            f.write(f"__label__{topic} {body}\n")
    model = out / "candidate"
    repeat = out / "repeat"
    options = ["-dim", DIMENSION, "-lr", 0.45, "-epoch", 120, "-loss", "softmax",
               "-thread", 1, "-seed", 98, "-bucket", 4096, "-minCount", 1,
               "-minn", 2, "-maxn", 4, "-wordNgrams", 2, "-verbose", 1]
    for prefix in (model, repeat):
        tool(executable, "supervised", "-input", train_file, "-output", prefix, *options)
    weights = out / "candidate.bin"
    copies = (out / "repeat.bin", out / "repeat.vec")
    assert weights.read_bytes() == copies[0].read_bytes()
    assert (out / "candidate.vec").read_bytes() == copies[1].read_bytes()
    assert 100000 < weights.stat().st_size < 2000000
    report = dict(training_items=len(rows), source_sha256=sha(fixtures / "train.tsv"),
                  weight_sha256=sha(weights), weight_bytes=weights.stat().st_size,
                  vector_sha256=sha(out / "candidate.vec"), executable_sha256=sha(executable),
                  two_training_runs_equal=True, args=options, preexisting_weight_inputs=0)
    with (out / "train.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, sort_keys=True)
        f.write("\n")
    for file in copies:
        file.unlink()
    emit(report)


def distance(v, w):
    # All vectors are made unit length before calculating cosine similarity.
    return math.fsum(a * b for a, b in zip(v, w, strict=True))


def vectors(executable, weights, rows):
    data = "".join(body + "\n" for _, _, body in rows)
    lines = tool(executable, "print-sentence-vectors", weights, data=data).splitlines()
    assert len(lines) == len(rows)
    result = []
    for line in lines:
        values = [float(s) for s in line.split()]
        assert len(values) == DIMENSION and all(math.isfinite(x) for x in values)
        norm = math.sqrt(math.fsum(v * v for v in values))
        assert math.isfinite(norm) and norm > 0
        result.append([v / norm for v in values])
    assert len({tuple(v) for v in result}) == len(result)
    return result


def evaluate(executable, fixtures, trained):
    weight = trained / "candidate.bin"
    evidence = json.loads((trained / "train.json").read_bytes())
    checked(weight, evidence["weight_sha256"], evidence["weight_bytes"])
    assert evidence["executable_sha256"] == sha(executable)
    assert evidence["source_sha256"] == sha(fixtures / "train.tsv")
    assert evidence["training_items"] == TRAIN_SPLIT and evidence["preexisting_weight_inputs"] == 0
    train_rows = load_rows(fixtures / "train.tsv", TRAIN_SPLIT, 6)
    queries = load_rows(fixtures / "query.tsv", EVAL_SPLIT, 2)
    refs = load_rows(fixtures / "reference.tsv", EVAL_SPLIT, 2)
    assert len({row[2] for row in train_rows + queries + refs}) == TRAIN_SPLIT + 2 * EVAL_SPLIT
    docs_vec, query_vec = vectors(executable, weight, refs), vectors(executable, weight, queries)
    ranks = []
    for index, ((topic, lang, _), query) in enumerate(zip(queries, query_vec, strict=True)):
        # Match within the language used by each input. This fixture makes no
        # cross-language alignment claim.
        possible = [(distance(query, document), j, entry[0]) for j, (entry, document)
                    in enumerate(zip(refs, docs_vec, strict=True)) if entry[1] == lang]
        ranking = sorted(possible, key=lambda result: (-result[0], result[1]))
        first_correct = next(k for k, (_, _, label) in enumerate(ranking, 1) if label == topic)
        ranks.append(dict(query=index + 1, language=lang, topic=topic,
                          top=ranking[0][2], rank=first_correct))
    top1 = {lang: sum(r["rank"] == 1 and r["language"] == lang for r in ranks) for lang in ("en", "zh")}
    total = sum(top1.values())
    report = dict(training=TRAIN_SPLIT, documents=len(refs), queries=len(queries), dimension=DIMENSION,
                  same_language_top1=top1, top1_total=total,
                  mean_reciprocal_rank=round(math.fsum(1 / r["rank"] for r in ranks) / len(ranks), 6),
                  weights_sha256=sha(weight), corpora={name: sha(fixtures / name)
                  for name in ("train.tsv", "query.tsv", "reference.tsv")}, individual=ranks,
                  threshold={"overall": 28, "each_language": 13}, production=False, admission=False)
    emit(report)
    return 0 if total >= 28 and min(top1.values()) >= 13 else 3


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 5:
        raise SystemExit("python3 -IB SCRIPT source|train|evaluate ARG1 ARG2 ARG3")
    args = list(map(Path, sys.argv[2:]))
    mode = sys.argv[1]
    if mode == "source":
        source(*args)
    elif mode == "train":
        train(*args)
    elif mode == "evaluate":
        raise SystemExit(evaluate(*args))
    else:
        raise SystemExit("unknown phase")
