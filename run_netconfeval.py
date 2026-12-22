"""Run all or one stateful track with NetConfEval and a local Ollama model."""
import argparse
import json
import logging
import sys
from pathlib import Path

from evaluate import TASKS, grade, rows


def run(track, model, output, chain_step, input_formatter, output_formatter):
    """Expose only the formatted prompt to a stateless text model."""
    class TextChain:
        def invoke(self, data):
            raw = model.invoke(data["input"])
            if not isinstance(raw, str):
                raise TypeError("Expected a text response")
            # ChainStep requires an outer envelope even for free-text tasks.
            return {"text": json.dumps({"status": "ok", "result": raw})}

    data = rows(track)
    predictions = {}
    for row in data:
        step = chain_step(llm_chain=TextChain(), input_formatter=input_formatter,
                          output_formatter=output_formatter)
        ok, result = step.process(row["prompt"])
        if not ok:
            raise RuntimeError(f"ChainStep failed for {row['id']}")
        prediction = {"id": row["id"], "generated": result["args"][0]}
        output.write(json.dumps(prediction) + "\n")
        output.flush()
        predictions[row["id"]] = prediction
    return grade(track, data, predictions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netconfeval", type=Path, required=True)
    parser.add_argument("--track", choices=TASKS)
    parser.add_argument("--model", required=True, help="NetConfEval Ollama configuration ID")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.netconfeval.resolve()))
    from netconfeval.common.model_configs import get_model_instance, model_configurations
    from netconfeval.foundation.step.chain_step import ChainStep
    from netconfeval.formatters.formatters import step_1_input_formatter, step_1_conflict_formatter

    if model_configurations.get(args.model, {}).get("type") != "Ollama":
        parser.error("Choose an Ollama configuration from NetConfEval common/model_configs.py")
    # Upstream ChainStep logs every raw answer at WARNING level.
    logging.basicConfig(level=logging.ERROR)
    model = get_model_instance(args.model)
    with args.out.open("x", encoding="utf-8") as output:
        for track in ([args.track] if args.track else TASKS):
            report = run(track, model, output, ChainStep, step_1_input_formatter,
                         step_1_conflict_formatter)
            print(json.dumps({track: report}))


if __name__ == "__main__":
    main()
