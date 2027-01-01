# Copyright 2018 The Google AI Language Team Authors and The HuggingFace Inc. team.
# Copyright (c) 2018, NVIDIA CORPORATION.  All rights reserved.
# Copyright 2020 The HuggingFace Team. All rights reserved.
# Licensed under the Apache License, Version 2.0. See upstream/r98-d/transformers/LICENSE.
# Modified for R98. Retain load_vocab, adapt test_full_tokenizer to fixed IDs,
# and compare BertEmbeddings shapes without running transformers or any model.
"""D03 static comparison of six pinned assets. No tokenizer evaluation or inference."""
import collections
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


FILES = {
    "config.json": (650, "7135149f7cffa1a573466c6e4d8423ed73b62fd2332c575bf738a0d033f70df7"),
    "tokenizer.json": (711661, "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0"),
    "tokenizer_config.json": (366, "9261e7d79b44c8195c1cada2b453e55b00aeb81e907a6664974b4d7776172ab3"),
    "special_tokens_map.json": (125, "b6d346be366a7d1d48332dbc9fdf3bf8960b5d879522b7799ddba59e76237ee3"),
    "vocab.txt": (231508, "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"),
    "onnx/model_quantized.onnx": (22972370, "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1"),
}


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def load_vocab(vocab_file):
    """Loads a vocabulary file into a dictionary."""
    vocab = collections.OrderedDict()
    with open(vocab_file, "r", encoding="utf-8") as reader:
        tokens = reader.readlines()
    for index, token in enumerate(tokens):
        token = token.rstrip("\n")
        vocab[token] = index
    return vocab


def vocabulary(path, ids, size):
    vocab = load_vocab(path)
    with path.open("r", encoding="utf-8") as stream:
        require(len(vocab) == size == sum(1 for _ in stream), "vocabulary size")
    require(all(type(i) is int for i in ids.values()) and dict(vocab) == ids, "WordPiece order")
    return vocab


def matrices(shapes, config):
    hidden = config["hidden_size"]
    for name, rows in (("word", "vocab_size"), ("position", "max_position_embeddings"),
                       ("token_type", "type_vocab_size")):
        require(shapes[name] == [config[rows], hidden], name + " embedding shape")


def controls():
    # BertTokenizationTest.setUp and test_full_tokenizer. Use the upstream
    # expected pieces, without invoking the tokenizer or loading any assets.
    tokens = ["[UNK]", "[CLS]", "[SEP]", "[PAD]", "[MASK]", "want", "##want",
              "##ed", "wa", "un", "runn", "##ing", ",", "low", "lowest"]
    pieces = ["un", "##want", "##ed", ",", "runn", "##ing"]
    ids = {token: i for i, token in enumerate(tokens)}
    cases = []

    def reject(label, func, *args):
        try:
            func(*args)
        except RuntimeError as exc:
            require(str(exc) == label, "incorrect rejection")
            cases.append(label)
        else:
            raise RuntimeError("expected refusal: " + label)

    with TemporaryDirectory() as folder:
        path = Path(folder) / "vocab.txt"
        path.write_text("".join(token + "\n" for token in tokens), encoding="utf-8")
        vocab = vocabulary(path, ids, len(tokens))
        require([vocab[p] for p in pieces] == [9, 6, 7, 12, 10, 11], "upstream ID example")
        reject("WordPiece order", vocabulary, path, {**ids, "want": 6, "##want": 5}, len(tokens))
        with path.open("a", encoding="utf-8") as duplicate:
            duplicate.write("lowest\n")
        reject("vocabulary size", vocabulary, path, ids, len(tokens))

    # Dimensions from BertModelTester. No buffers or parameters are needed.
    config = dict(vocab_size=99, hidden_size=32, max_position_embeddings=512, type_vocab_size=16)
    shapes = {"word": [99, 32], "position": [512, 32], "token_type": [16, 32]}
    matrices(shapes, config)
    for name in shapes:
        wrong = {**shapes, name: [shapes[name][0] + 1, 32]}
        reject(name + " embedding shape", matrices, wrong, config)
    return dict(upstream_ids=6, matrices=3, rejected=cases)


def verify_files(root):
    for name, (size, expected) in FILES.items():
        path = root / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == size, "file type or size")
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == expected, "file digest")


def graph_contract(path, cfg):
    import onnx
    from onnx import TensorProto
    require(onnx.__version__ == "1.24.0", "ONNX version")
    # Protobuf parsing only. No external-data loader, evaluator or session.
    g = onnx.ModelProto.FromString(path.read_bytes()).graph
    require(len(g.node) == 772, "node inventory")
    weights = {t.name: t for t in g.initializer}
    require(len(weights) == len(g.initializer) and all(not t.external_data and
            t.data_location != TensorProto.EXTERNAL for t in weights.values()), "initializer inventory")
    shapes = {}
    for name, index in (("word", "input_ids"), ("token_type", "token_type_ids"),
                        ("position", "/embeddings/Slice_output_0")):
        key = f"embeddings.{name}_embeddings.weight_quantized"
        weight = weights[key]
        require(weight.data_type == TensorProto.UINT8, "quantized storage")
        shapes[name] = list(weight.dims)
        selected = [n for n in g.node if n.op_type == "Gather" and list(n.input) == [key, index]]
        require(len(selected) == 1 and selected[0].domain in ("", "ai.onnx"), "embedding lookup")
    matrices(shapes, cfg)
    positions = weights["embeddings.position_ids"]
    require(list(positions.dims) == [1, cfg["max_position_embeddings"]] and
            positions.data_type == TensorProto.INT64, "position ids")

    def signature(item):
        t = item.type.tensor_type
        return t.elem_type, [d.dim_value or d.dim_param for d in t.shape.dim]

    axes = ["batch_size", "sequence_length"]
    require(len(g.input) == 3 and {x.name: signature(x) for x in g.input} ==
            {k: (TensorProto.INT64, axes) for k in ["input_ids", "attention_mask", "token_type_ids"]},
            "input dimensions")
    require(len(g.output) == 1 and g.output[0].name == "last_hidden_state" and
            signature(g.output[0]) == (TensorProto.FLOAT, axes + [cfg["hidden_size"]]),
            "output dimensions")
    return dict(embedding_shapes=shapes, inputs=3, outputs=1, lookups=3)


def observe(root):
    verify_files(root)
    cfg, tok, tc, special = (json.loads((root / (name + ".json")).read_bytes()) for name in
                             ("config", "tokenizer", "tokenizer_config", "special_tokens_map"))
    require(cfg["model_type"] == "bert" and tc["tokenizer_class"] == "BertTokenizer" and
            tok["model"]["type"] == "WordPiece" and
            tok["normalizer"]["lowercase"] == tc["do_lower_case"], "tokenizer family")
    vocab = vocabulary(root / "vocab.txt", tok["model"]["vocab"], cfg["vocab_size"])
    require(len(tok["added_tokens"]) == len(special) == 5 and
            all(tc[name] == token for name, token in special.items()), "special token inventory")
    require({a["content"]: a["id"] for a in tok["added_tokens"] if a["special"]} ==
            {token: vocab[token] for token in special.values()}, "special token ids")
    require(tok["model"]["unk_token"] == special["unk_token"] and
            tok["padding"]["pad_id"] == vocab[special["pad_token"]] == cfg["pad_token_id"] and
            tok["padding"]["pad_token"] == special["pad_token"], "padding and fallback")
    for name in ("cls_token", "sep_token"):
        token = special[name]
        require(tok["post_processor"]["special_tokens"][token]["ids"] == [vocab[token]],
                "post-processor ids")
    trunc = tok["truncation"]["max_length"]
    pad = tok["padding"]["strategy"]["Fixed"]
    require(0 < pad == trunc <= tc["model_max_length"] == cfg["max_position_embeddings"],
            "serialized length bounds")
    graph = graph_contract(root / "onnx/model_quantized.onnx", cfg)
    verify_files(root)
    return dict(files=len(FILES), matching_vocabulary_ids=len(vocab), special_ids=len(special),
                serialized_padding=pad, serialized_truncation=trunc, model_limit=tc["model_max_length"],
                **graph)


if __name__ == "__main__":
    mode, = sys.argv[1:]
    require(mode in ("controls", "observe"), "mode")
    result = controls() if mode == "controls" else observe(Path("/input"))
    print(json.dumps(dict(mode=mode, result=result, inference=False, admission=False), sort_keys=True))
