"""Loads the trained Keras model, predicts the top-k classes and builds Grad-CAM heatmaps."""

import json
import os

import cv2
import numpy as np


class Predictor:
    def __init__(self, model_path, classes_path, img_size=224):
        self.model_path = model_path
        self.classes_path = classes_path
        self.img_size = img_size
        self.model = None
        self.class_names = []
        self.error = None
        self._load()

    @property
    def available(self):
        return self.model is not None

    def _load(self):
        if not os.path.exists(self.model_path) or not os.path.exists(self.classes_path):
            self.error = (
                "Model files not found. Train the model on Colab (training/train_model.py) and copy "
                "crop_model.keras and class_names.json into the model/ folder."
            )
            print("[WARN]", self.error)
            return
        try:
            import tensorflow as tf

            self.tf = tf
            with open(self.classes_path, encoding="utf-8") as f:
                self.class_names = json.load(f)
            try:
                self.model = tf.keras.models.load_model(self.model_path, compile=False)
            except Exception as exc:  # noqa: BLE001
                # Happens when Colab's Keras is newer than the laptop's Keras.
                # Rebuild the same architecture in code and load only the trained weights.
                print(f"[INFO] Full model load failed ({type(exc).__name__}); loading weights only.")
                self.model = self._build_architecture(len(self.class_names))
                self.model.load_weights(self.model_path)
            self._prepare_gradcam()
            # warm-up so the first real request is fast
            self.model(np.zeros((1, self.img_size, self.img_size, 3), dtype=np.float32), training=False)
            print(f"[OK] Model loaded with {len(self.class_names)} classes")
        except Exception as exc:  # noqa: BLE001 - show any load problem in the UI
            self.model = None
            self.error = f"Could not load the model: {exc}. Make sure your TensorFlow version matches versions.txt from Colab."
            print("[ERROR]", self.error)

    def _build_architecture(self, num_classes):
        """Exactly the same layers as training/train_model.py (weights are loaded afterwards)."""
        tf = self.tf
        size = (self.img_size, self.img_size, 3)
        base = tf.keras.applications.MobileNetV2(input_shape=size, include_top=False, weights=None)
        inputs = tf.keras.Input(shape=size, name="image")
        x = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1.0, name="rescale")(inputs)
        x = base(x, training=False)
        x = tf.keras.layers.GlobalAveragePooling2D(name="gap")(x)
        x = tf.keras.layers.Dropout(0.3, name="dropout")(x)
        outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="predictions")(x)
        return tf.keras.Model(inputs, outputs, name="uzhavan_crop_model")

    def _prep(self, bgr):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (self.img_size, self.img_size), interpolation=cv2.INTER_AREA)
        return np.expand_dims(rgb.astype(np.float32), 0)  # 0..255, the model rescales itself

    def predict(self, bgr, top_k=3):
        probs = self.model(self._prep(bgr), training=False).numpy()[0]
        order = np.argsort(probs)[::-1][:top_k]
        return [{"index": int(i), "class_name": self.class_names[i], "confidence": float(probs[i])} for i in order]

    # ------------------------------------------------------------- Grad-CAM
    def _prepare_gradcam(self):
        """Split the model into: pre-processing layers -> backbone (MobileNetV2) -> head layers."""
        tf = self.tf
        layers = [l for l in self.model.layers if not isinstance(l, tf.keras.layers.InputLayer)]
        nested = [l for l in layers if isinstance(l, tf.keras.Model)]
        if not nested:
            self.backbone = None
            return
        self.backbone = max(nested, key=lambda m: len(m.layers))
        idx = layers.index(self.backbone)
        self.pre_layers = layers[:idx]
        self.head_layers = layers[idx + 1 :]

    def gradcam(self, bgr, class_index):
        """Returns a 2-D float map in 0..1 showing where the model 'looked'."""
        tf = self.tf
        if self.backbone is None:
            return np.zeros((7, 7), dtype=np.float32)
        x = tf.convert_to_tensor(self._prep(bgr))
        with tf.GradientTape() as tape:
            h = x
            for layer in self.pre_layers:
                h = layer(h, training=False)
            conv = self.backbone(h, training=False)  # last conv feature map, e.g. 7x7x1280
            tape.watch(conv)
            out = conv
            for layer in self.head_layers:
                out = layer(out, training=False)
            score = out[:, class_index]
        grads = tape.gradient(score, conv)
        weights = tf.reduce_mean(grads, axis=(0, 1, 2))  # importance of each channel
        cam = tf.nn.relu(tf.reduce_sum(conv[0] * weights, axis=-1)).numpy()
        if cam.max() > 0:
            cam = cam / cam.max()
        return cam.astype(np.float32)
