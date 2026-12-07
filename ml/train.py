"""
Two-stage training with resume support.

  Stage 1 - frozen ImageNet backbone, train the new head (lr 1e-3)
  Stage 2 - unfreeze the top N backbone layers, fine-tune (lr 1e-5)

Class imbalance -> class weights computed from the TRAIN split.
Progress (model + epoch counters + history) is checkpointed after EVERY epoch,
so an interrupted run can be resumed with the same command.

Run:  python -m ml.train
Extra:  --max-epochs N   train at most N epochs this invocation (then resume later)
"""
from __future__ import annotations

import argparse
import json

from tensorflow import keras

from ml.config import (BACKBONE, IMG_SIZE, EPOCHS_STAGE1, EPOCHS_STAGE2, HISTORY_PATH,
                       LABELS_PATH, LR_STAGE1, LR_STAGE2, MODEL_PATH, SEED,
                       STATE_PATH, UNFREEZE_LAST)
from ml.dataset import build_splits, class_weights, make_dataset
from ml.model import build_model, unfreeze_top


def _load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"stage1_done": 0, "stage2_done": 0, "history": {}}


def _save(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2))
    HISTORY_PATH.write_text(json.dumps(state["history"], indent=2))


class EpochCheckpoint(keras.callbacks.Callback):
    """Persist model + progress after each epoch so runs are resumable."""

    def __init__(self, state: dict, stage: str, budget: list[int]):
        super().__init__()
        self.state, self.stage, self.budget = state, stage, budget

    def on_epoch_end(self, epoch, logs=None):
        logs = logs or {}
        for k, v in logs.items():
            self.state["history"].setdefault(k, []).append(float(v))
        self.state[f"{self.stage}_done"] += 1
        self.model.save(MODEL_PATH)
        _save(self.state)
        self.budget[0] -= 1
        if self.budget[0] <= 0:
            self.model.stop_training = True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-epochs", type=int, default=10**6)
    args = ap.parse_args()

    keras.utils.set_random_seed(SEED)
    payload = build_splits()
    labels = payload["labels"]
    train_items, val_items = payload["splits"]["train"], payload["splits"]["val"]
    train_ds = make_dataset(train_items, training=True)
    val_ds = make_dataset(val_items, training=False)
    weights = class_weights(train_items, len(labels))

    state = _load_state()
    print("labels:", labels)
    print("class weights:", {labels[k]: round(v, 3) for k, v in weights.items()})
    print("progress:", {k: state[k] for k in ("stage1_done", "stage2_done")}, flush=True)

    if MODEL_PATH.exists() and (state["stage1_done"] or state["stage2_done"]):
        model = keras.models.load_model(MODEL_PATH)
    else:
        model = build_model(len(labels), BACKBONE)
    LABELS_PATH.write_text(json.dumps({"labels": labels, "backbone": BACKBONE,
                                    "img_size": IMG_SIZE}, indent=2))

    budget = [args.max_epochs]

    # ------------------------------------------------------------------ stage 1
    remaining1 = EPOCHS_STAGE1 - state["stage1_done"]
    if remaining1 > 0 and budget[0] > 0:
        print(f"\n=== Stage 1: frozen backbone ({remaining1} epochs left) ===", flush=True)
        model.compile(optimizer=keras.optimizers.Adam(LR_STAGE1),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        model.fit(train_ds, validation_data=val_ds,
                  epochs=min(remaining1, budget[0]), class_weight=weights, verbose=2,
                  callbacks=[EpochCheckpoint(state, "stage1", budget),
                             keras.callbacks.EarlyStopping(monitor="val_accuracy",
                                                           patience=4, mode="max",
                                                           restore_best_weights=True)])

    # ------------------------------------------------------------------ stage 2
    remaining2 = EPOCHS_STAGE2 - state["stage2_done"]
    if state["stage1_done"] >= EPOCHS_STAGE1 and remaining2 > 0 and budget[0] > 0:
        print(f"\n=== Stage 2: fine-tuning ({remaining2} epochs left) ===", flush=True)
        unfreeze_top(model, UNFREEZE_LAST)
        model.compile(optimizer=keras.optimizers.Adam(LR_STAGE2),
                      loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        model.fit(train_ds, validation_data=val_ds,
                  epochs=min(remaining2, budget[0]), class_weight=weights, verbose=2,
                  callbacks=[EpochCheckpoint(state, "stage2", budget),
                             keras.callbacks.EarlyStopping(monitor="val_accuracy",
                                                           patience=3, mode="max",
                                                           restore_best_weights=True)])

    done = (state["stage1_done"] >= EPOCHS_STAGE1 and state["stage2_done"] >= EPOCHS_STAGE2)
    model.save(MODEL_PATH)
    print(f"\nsaved model -> {MODEL_PATH}  (training complete: {done})")

    if done:
        from ml.evaluate import evaluate
        evaluate(model, "test")
    else:
        print("Re-run `python -m ml.train` to continue where it stopped.")


if __name__ == "__main__":
    main()
