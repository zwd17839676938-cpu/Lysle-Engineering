"""Evaluate the recovered synthetic model under additional input shapes.

Reuse the original trial's vector and ranking inputs. Scores describe this
synthetic corpus only. The token overlap comparison is a fixed baseline.
"""
from collections import defaultdict
import json
from pathlib import Path
import runpy
import sys


TRIAL = runpy.run_path("/trial.py")


def rank(query_rows, ref_rows, score, scope):
    ranks = defaultdict(list)
    for i, (topic, language, _) in enumerate(query_rows):
        eligible = [j for j, (_, target_lang, _) in enumerate(ref_rows)
                    if (language == target_lang) == (scope == "same")]
        ordered = sorted(eligible, key=lambda j: (-score(i, j), j))
        first_correct = next(k for k, j in enumerate(ordered, 1) if ref_rows[j][0] == topic)
        ranks[language].append(first_correct)
    return {language: dict(queries=len(values), top1=sum(v == 1 for v in values),
                           mrr=round(sum(1 / v for v in values) / len(values), 6),
                           per_query_rank=values) for language, values in sorted(ranks.items())}


def evaluate(executable, model, fixtures):
    evidence = json.loads((model.parent / "train.json").read_bytes())
    TRIAL["checked"](model, evidence["weight_sha256"], evidence["weight_bytes"])
    assert TRIAL["sha"](executable) == evidence["executable_sha256"]
    q = TRIAL["load_rows"](fixtures / "query.tsv", 32, 2)
    re = TRIAL["load_rows"](fixtures / "reference.tsv", 32, 2)
    model_vector = TRIAL["vectors"]
    query_vectors = model_vector(executable, model, q)
    reference_vectors = model_vector(executable, model, re)
    metric = TRIAL["distance"]
    original = rank(q, re, lambda i, j: metric(query_vectors[i], reference_vectors[j]), "same")
    cross = rank(q, re, lambda i, j: metric(query_vectors[i], reference_vectors[j]), "cross")
    assert all(x["queries"] == 16 for x in original.values())
    assert all(x["top1"] == 16 for x in original.values())
    q_sets = [set(body.split()) for _, _, body in q]
    re_sets = [set(body.split()) for _, _, body in re]
    overlap = rank(q, re, lambda i, j: len(q_sets[i] & re_sets[j]) / len(q_sets[i] | re_sets[j]), "same")
    plain = [(topic, lang, body.replace(" ", "")) for topic, lang, body in q if lang == "zh"]
    plain_vectors = model_vector(executable, model, plain)
    natural = rank(plain, re, lambda i, j: metric(plain_vectors[i], reference_vectors[j]), "same")
    report = dict(weights_sha256=TRIAL["sha"](model), original=original,
                  chinese_without_spaces=natural["zh"], cross_language=cross,
                  token_overlap=overlap, scope="Synthetic diagnostic; no admission or quality approval")
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 4:
        raise SystemExit("python3 -IB SCRIPT EXECUTABLE RECOVERED_MODEL FIXTURES")
    evaluate(*map(Path, sys.argv[1:]))
