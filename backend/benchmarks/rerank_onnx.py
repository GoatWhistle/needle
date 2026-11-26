from hashlib import file_digest
from importlib import import_module
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer

REVISION = "6f5ff65298512715a1e669753bc754d2bc8f367b"
GRAPH_SHA256 = "912fc1215c2dbff6499700534bd8d31253af01573861abbfc43afd1fab6cce5d"
TOKENIZER_SHA256 = "8bf8afbfd11306bd872018c53bfdf2e160a56f8edbcf49933324404791c148d3"


class Reranker:
    def __init__(self, snapshot: Path) -> None:
        graph = snapshot / "onnx/model_int8.onnx"
        for path, expected in (
            (graph, GRAPH_SHA256),
            (snapshot / "tokenizer.json", TOKENIZER_SHA256),
        ):
            with path.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Unexpected frozen model file: {path.name}")
        self.tokenizer = AutoTokenizer.from_pretrained(str(snapshot), local_files_only=True)
        ort = import_module("onnxruntime")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(graph), options, providers=["CPUExecutionProvider"])
        self.inputs = [v.name for v in self.session.get_inputs()]
        self.score("программа", ["Программа для работы"])

    def score(self, query: str, documents: list[str]) -> list[float]:
        if not documents:
            return []
        tokens = self.tokenizer(
            [query] * len(documents),
            documents,
            padding=True,
            truncation=True,
            max_length=128,
            return_tensors="np",
        )
        logits = np.asarray(self.session.run(None, {k: tokens[k] for k in self.inputs})[0])
        return logits.reshape(len(documents)).tolist()
