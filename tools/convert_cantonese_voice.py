"""Makes the file with the Cantonese voice that the add-on downloads.

The voice is speaker 100 of https://huggingface.co/hon9kon9ize/bert-vits2-cantonese (MIT). MeloTTS
(MIT) has the same kind of voice, so its code can read this one. Usage, with PyTorch and onnx:

    python -O tools/convert_cantonese_voice.py G_326000.pth config.json path/to/MeloTTS/melo out.onnx

``-O`` skips a check in MeloTTS that one part has 3 layers. Here it has 4, which works as well.

Its text model (BERT) is left out: it is 13 times as large as the voice, which works without it.
"""

import importlib
import json
import re
import sys
import types
from pathlib import Path

import numpy as np
import onnx
import torch
from onnx import TensorProto, helper, numpy_helper

SPEAKER = 100
CANTONESE = 1  # the number of the language
_FLOW_LAYER = r"flow\.flows\.0\.enc\.attn_layers\.\d+\.conv_q\.weight"
_LARGE = 1024  # numbers in a weight; smaller ones aren't worth halving


def load(weights: Path, config: Path, melo: Path) -> torch.nn.Module:
    """The voice, with only the one speaker."""
    package = types.ModuleType("melo")  # without its __init__, which wants every language
    package.__path__ = [str(melo)]
    sys.modules["melo"] = package
    sys.modules["melo.monotonic_align"] = types.ModuleType("melo.monotonic_align")  # for training
    models = importlib.import_module("melo.models")

    about = json.loads(config.read_text(encoding="utf-8"))
    state = torch.load(weights, map_location="cpu", weights_only=True)["model"]
    state["emb_g.weight"] = state["emb_g.weight"][SPEAKER : SPEAKER + 1]
    # Without the text model all that is left of its part is what these add to every sound.
    bias = state.pop("enc_p.en_bert_proj.bias") + state.pop("enc_p.yue_bert_proj.bias")
    for name in ("en", "yue"):
        del state[f"enc_p.{name}_bert_proj.weight"]
    voice = models.SynthesizerTrn(
        n_vocab=len(state["enc_p.emb.weight"]),
        spec_channels=about["data"]["filter_length"] // 2 + 1,
        segment_size=about["train"]["segment_size"] // about["data"]["hop_length"],
        n_speakers=1,
        num_languages=len(state["enc_p.language_emb.weight"]),
        num_tones=len(state["enc_p.tone_emb.weight"]),
        n_layers_trans_flow=len([n for n in state if re.fullmatch(_FLOW_LAYER, n)]),
        **about["model"],
    )
    missing, unknown = voice.load_state_dict(state, strict=False)
    if unknown or any("bert_proj" not in name for name in missing):
        raise SystemExit(f"This is another kind of voice: {missing} {unknown}")
    for part in (voice.enc_p.bert_proj, voice.enc_p.ja_bert_proj):
        torch.nn.init.zeros_(part.weight)
        torch.nn.init.zeros_(part.bias)
    voice.enc_p.bert_proj.bias.data.copy_(bias)
    del voice.enc_q  # for training
    for module in voice.modules():
        try:
            torch.nn.utils.remove_weight_norm(module)
        except ValueError:
            pass
    return voice.eval()


class Speaking(torch.nn.Module):
    """Takes the same as the Mandarin voice, and also gives how long each sound lasts."""

    def __init__(self, voice: torch.nn.Module) -> None:
        super().__init__()
        self.voice = voice

    def forward(self, x, x_lengths, tones, sid, noise_scale, length_scale, noise_scale_w):
        # The sounds are at the odd places. The gaps between them count as language 0.
        language = (torch.cumsum(torch.ones_like(x), 1) - 1) % 2 * CANTONESE
        bert = torch.zeros(1, 1024, 1).expand(1, 1024, x.shape[1])
        ja_bert = torch.zeros(1, 768, 1).expand(1, 768, x.shape[1])
        sound, path, *_ = self.voice.infer(
            x, x_lengths, sid, tones, language, bert, ja_bert, noise_scale=noise_scale,
            length_scale=length_scale, noise_scale_w=noise_scale_w, sdp_ratio=0.2,
        )  # fmt: skip
        return sound, path.sum(2)


def halve(model: onnx.ModelProto) -> None:
    """Store the weights as 16-bit numbers. They are turned back when the voice is loaded."""
    kept, casts = [], []
    for weight in model.graph.initializer:
        if weight.data_type == TensorProto.FLOAT and np.prod(weight.dims) >= _LARGE:
            half = numpy_helper.to_array(weight).astype(np.float16)
            kept.append(numpy_helper.from_array(half, weight.name + "_half"))
            cast = helper.make_node("Cast", [kept[-1].name], [weight.name], to=TensorProto.FLOAT)
            casts.append(cast)
        else:
            kept.append(weight)
    nodes = [*casts, *model.graph.node]
    del model.graph.node[:], model.graph.initializer[:]
    model.graph.node.extend(nodes)
    model.graph.initializer.extend(kept)


def main(weights: str, config: str, melo: str, out: str) -> None:
    voice = Speaking(load(Path(weights), Path(config), Path(melo)))
    length = 41
    numbers = torch.arange(length) % 2 * 20
    example = (
        numbers[None], torch.tensor([length]), numbers.clamp(max=5)[None], torch.tensor([0]),
        torch.tensor([0.5]), torch.tensor([1.0]), torch.tensor([0.6]),
    )  # fmt: skip
    with torch.no_grad():
        torch.onnx.export(
            voice, example, out, opset_version=17,
            input_names=["x", "x_lengths", "tones", "sid", "noise_scale", "length_scale", "noise_scale_w"],
            output_names=["y", "lengths"],
            dynamic_axes={"x": {1: "L"}, "tones": {1: "L"}, "y": {2: "N"}, "lengths": {2: "L"}},
        )  # fmt: skip
    model = onnx.load(out)
    halve(model)
    for name, value in (
        ("source", "https://huggingface.co/hon9kon9ize/bert-vits2-cantonese"),
        ("license", "MIT"),
        ("speaker", str(SPEAKER)),
    ):
        model.metadata_props.add(key=name, value=value)
    onnx.save(model, out)


if __name__ == "__main__":
    main(*sys.argv[1:])
