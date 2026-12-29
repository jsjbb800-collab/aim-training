"""One-token constrained decoding on CPU. We never execute arbitrary model text."""
import math
import os
import random
from pathlib import Path

from tokenizers import Tokenizer

ROOT = Path(os.environ.get("G4_MODEL", "weights"))
VERSION = "Qwen2.5-0.5B-Instruct/onnx-q4@22942cb7"
PREFIX = ("<|im_start|>system\nYou are an order support router. Choose one letter. "
          "A = lookup shipping status or delivery date. B = report a verified shipment. "
          "C = inspect conflicting records. D = escalate unsupported actions or problems to a human."
          "<|im_end|>\n<|im_start|>user\n")
SUFFIX = "\nAnswer with one letter.<|im_end|>\n<|im_start|>assistant\n"


class Router:
    def __init__(self):
        self.tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))

    def encode(self, prompt):
        return self.tok.encode(prompt).ids


class Qwen(Router):
    name = VERSION

    def __init__(self):
        import numpy as np
        import onnxruntime as ort
        super().__init__()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(ROOT / "model_q4.onnx"), opts,
                                            providers=["CPUExecutionProvider"])
        self.past = {x.name: np.zeros((1, 2, 0, 64), dtype=np.float32)
                     for x in self.session.get_inputs()[3:]}

    def choose(self, ids, options, seed):
        import numpy as np
        tokens = np.array([ids], dtype=np.int64)
        feed = dict(self.past, input_ids=tokens, attention_mask=np.ones_like(tokens),
                    position_ids=np.arange(len(ids), dtype=np.int64)[None, :])
        logits = self.session.run(["logits"], feed)[0][0, -1]
        scores = [float(logits[self.tok.token_to_id(letter)]) for letter in options]
        weights = [math.exp((x - max(scores)) / 0.12) for x in scores]
        return random.Random(seed).choices(options, weights)[0]
