"""Transfer-learning model definition (EfficientNetB0 / ResNet50)."""
from __future__ import annotations

import tensorflow as tf
import keras
from keras import layers

from ml.config import BACKBONE, IMG_SIZE, SEED


@keras.saving.register_keras_serializable(package="alz")
class BackbonePreprocess(layers.Layer):
    """Serializable wrapper around the backbone-specific `preprocess_input`."""

    def __init__(self, backbone: str = BACKBONE, **kwargs):
        super().__init__(**kwargs)
        self.backbone = backbone

    def call(self, x):
        if self.backbone.lower() == "resnet50":
            return keras.applications.resnet50.preprocess_input(x)
        return keras.applications.efficientnet.preprocess_input(x)

    def get_config(self):
        return {**super().get_config(), "backbone": self.backbone}


def _backbone(name: str):
    shape = (IMG_SIZE, IMG_SIZE, 3)
    if name.lower() == "resnet50":
        base = keras.applications.ResNet50(include_top=False, weights="imagenet",
                                           input_shape=shape)
        preprocess = keras.applications.resnet50.preprocess_input
    else:
        base = keras.applications.EfficientNetB0(include_top=False, weights="imagenet",
                                                 input_shape=shape)
        preprocess = keras.applications.efficientnet.preprocess_input
    return base, preprocess


def augmentation_block() -> keras.Sequential:
    """Augmentation that is anatomically safe for brain MRI slices."""
    return keras.Sequential([
        layers.RandomFlip("horizontal", seed=SEED),
        layers.RandomRotation(0.06, seed=SEED),
        layers.RandomZoom(0.10, seed=SEED),
        layers.RandomTranslation(0.05, 0.05, seed=SEED),
        layers.RandomContrast(0.10, seed=SEED),
    ], name="augmentation")


def build_model(n_classes: int, backbone: str = BACKBONE) -> keras.Model:
    base, _ = _backbone(backbone)
    base.trainable = False

    inputs = keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3), name="mri_image")
    x = augmentation_block()(inputs)
    x = BackbonePreprocess(backbone, name="preprocess")(x)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(n_classes, activation="softmax", name="predictions")(x)

    model = keras.Model(inputs, outputs, name=f"alzheimer_{backbone.lower()}")
    return model


def get_base(model: keras.Model) -> keras.Model:
    """Return the pretrained backbone sub-model inside `model`."""
    for layer in model.layers:
        if isinstance(layer, keras.Model) and layer.name != "augmentation":
            return layer
    raise ValueError("backbone not found")


def unfreeze_top(model: keras.Model, n_layers: int) -> None:
    base = get_base(model)
    base.trainable = True
    for layer in base.layers[:-n_layers]:
        layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, tf.keras.layers.BatchNormalization):
            layer.trainable = False
