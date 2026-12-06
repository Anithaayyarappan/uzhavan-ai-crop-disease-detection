"""
Uzhavan AI - Crop Disease Model Training (run on Google Colab with a free T4 GPU)

How to run on Colab:
    1. Runtime -> Change runtime type -> T4 GPU -> Save
    2. Upload this file (left Files panel -> upload icon)
    3. In a code cell run:
           !pip -q install kagglehub
           !python train_model.py
    4. When it finishes, download /content/output.zip

What it produces (inside output.zip):
    crop_model.keras          -> trained model (copy to the project's model/ folder)
    class_names.json          -> list of 38 class names (copy to model/)
    versions.txt              -> TensorFlow version used (install the SAME version on your laptop)
    training_curves.png       -> accuracy / loss graphs (for your report / PPT)
    confusion_matrix.png      -> confusion matrix (for your report / PPT)
    classification_report.txt -> precision / recall / F1 per class
    sample_images/            -> a few test leaf images for your demo

Model: MobileNetV2 (ImageNet weights) + transfer learning, 2 phases:
    Phase 1: backbone frozen, train only the new classifier head
    Phase 2: unfreeze the top layers of the backbone and fine-tune with a small learning rate
"""

import argparse
import json
import os
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf

parser = argparse.ArgumentParser()
parser.add_argument("--data_dir", default=None, help="Folder with one sub-folder per class. Auto-downloads PlantVillage if empty.")
parser.add_argument("--epochs", type=int, default=5, help="Phase 1 epochs (frozen backbone)")
parser.add_argument("--fine_tune_epochs", type=int, default=3, help="Phase 2 epochs (fine-tuning)")
parser.add_argument("--batch_size", type=int, default=64)
parser.add_argument("--img_size", type=int, default=224)
parser.add_argument("--out_dir", default="/content/output" if os.path.isdir("/content") else "output")
args = parser.parse_args()

IMG_SIZE = (args.img_size, args.img_size)
SEED = 42
os.makedirs(args.out_dir, exist_ok=True)
print("TensorFlow:", tf.__version__)
print("GPU:", tf.config.list_physical_devices("GPU") or "NOT FOUND - training will be very slow. Enable T4 GPU in Colab!")


# ---------------------------------------------------------------- 1. Dataset
def looks_like_class_root(path):
    """A class root folder has >= 10 sub-folders that contain images."""
    try:
        subs = [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
    except OSError:
        return False
    if len(subs) < 10:
        return False
    first = os.path.join(path, subs[0])
    return any(f.lower().endswith((".jpg", ".jpeg", ".png")) for f in os.listdir(first)[:20])


def find_data_dir(root):
    # Prefer the "color" folder of the PlantVillage dataset (it also has grayscale/segmented copies)
    for dirpath, dirnames, _ in os.walk(root):
        if os.path.basename(dirpath).lower() == "color" and looks_like_class_root(dirpath):
            return dirpath
    for dirpath, dirnames, _ in os.walk(root):
        if looks_like_class_root(dirpath):
            return dirpath
    raise SystemExit(f"Could not find class folders inside {root}")


if args.data_dir:
    data_dir = find_data_dir(args.data_dir)
else:
    import kagglehub

    print("Downloading PlantVillage dataset (~2 GB, takes 2-5 minutes)...")
    root = kagglehub.dataset_download("abdallahalidev/plantvillage-dataset")
    data_dir = find_data_dir(root)

print("Using data from:", data_dir)

train_ds, val_ds = tf.keras.utils.image_dataset_from_directory(
    data_dir,
    validation_split=0.2,
    subset="both",
    seed=SEED,
    image_size=IMG_SIZE,
    batch_size=args.batch_size,
    label_mode="int",
)
class_names = train_ds.class_names
num_classes = len(class_names)
print(f"{num_classes} classes:", class_names)

with open(os.path.join(args.out_dir, "class_names.json"), "w", encoding="utf-8") as f:
    json.dump(class_names, f, indent=2)

# Data augmentation is done in the input pipeline (NOT inside the model) so the saved
# model stays simple: Input -> Rescaling -> MobileNetV2 -> Pooling -> Dropout -> Dense.
augment = tf.keras.Sequential(
    [
        tf.keras.layers.RandomFlip("horizontal_and_vertical"),
        tf.keras.layers.RandomRotation(0.15),
        tf.keras.layers.RandomZoom(0.15),
        tf.keras.layers.RandomContrast(0.2),
    ]
)

AUTOTUNE = tf.data.AUTOTUNE
train_ds = train_ds.map(lambda x, y: (augment(x, training=True), y), num_parallel_calls=AUTOTUNE).prefetch(AUTOTUNE)
val_ds = val_ds.prefetch(AUTOTUNE)


# ---------------------------------------------------------------- 2. Model
base = tf.keras.applications.MobileNetV2(input_shape=IMG_SIZE + (3,), include_top=False, weights="imagenet")
base.trainable = False

inputs = tf.keras.Input(shape=IMG_SIZE + (3,), name="image")
x = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1.0, name="rescale")(inputs)  # 0..255 -> -1..1 (MobileNetV2 format)
x = base(x, training=False)  # keep BatchNorm in inference mode
x = tf.keras.layers.GlobalAveragePooling2D(name="gap")(x)
x = tf.keras.layers.Dropout(0.3, name="dropout")(x)
outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="predictions")(x)
model = tf.keras.Model(inputs, outputs, name="uzhavan_crop_model")
model.summary()

callbacks = [
    tf.keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=2, restore_best_weights=True),
    tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=1, verbose=1),
]

# Phase 1: train the head only
model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
hist1 = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs, callbacks=callbacks)

# Phase 2: fine-tune the last 40 layers of MobileNetV2
history = {k: list(v) for k, v in hist1.history.items()}
if args.fine_tune_epochs > 0:
    base.trainable = True
    for layer in base.layers[:-40]:
        layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, tf.keras.layers.BatchNormalization):
            layer.trainable = False
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-5), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    hist2 = model.fit(train_ds, validation_data=val_ds, epochs=args.fine_tune_epochs, callbacks=callbacks)
    for k, v in hist2.history.items():
        history.setdefault(k, []).extend(v)

model_path = os.path.join(args.out_dir, "crop_model.keras")
model.save(model_path)
print("Saved model to", model_path)

with open(os.path.join(args.out_dir, "versions.txt"), "w") as f:
    f.write(f"tensorflow=={tf.__version__}\n")
    f.write(f"keras=={tf.keras.__version__ if hasattr(tf.keras, '__version__') else 'bundled'}\n")
    f.write(f"numpy=={np.__version__}\n")


# ---------------------------------------------------------------- 3. Evaluation
val_loss, val_acc = model.evaluate(val_ds, verbose=0)
print(f"Validation accuracy: {val_acc * 100:.2f}%")

plt.figure(figsize=(12, 4))
plt.subplot(1, 2, 1)
plt.plot(history["accuracy"], label="train")
plt.plot(history["val_accuracy"], label="validation")
plt.title("Accuracy")
plt.xlabel("epoch")
plt.legend()
plt.subplot(1, 2, 2)
plt.plot(history["loss"], label="train")
plt.plot(history["val_loss"], label="validation")
plt.title("Loss")
plt.xlabel("epoch")
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(args.out_dir, "training_curves.png"), dpi=150)

y_true, y_pred = [], []
for images, labels in val_ds:
    probs = model.predict(images, verbose=0)
    y_true.extend(labels.numpy())
    y_pred.extend(np.argmax(probs, axis=1))

try:
    from sklearn.metrics import classification_report, confusion_matrix

    report = classification_report(y_true, y_pred, target_names=class_names, digits=3)
    cm = confusion_matrix(y_true, y_pred)
except ImportError:
    report = "scikit-learn not installed"
    cm = np.zeros((num_classes, num_classes), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t, p] += 1

with open(os.path.join(args.out_dir, "classification_report.txt"), "w") as f:
    f.write(f"Validation accuracy: {val_acc * 100:.2f}%\n\n{report}")
print(report)

short = [n.replace("___", ": ").replace("_", " ")[:28] for n in class_names]
plt.figure(figsize=(16, 14))
plt.imshow(cm, cmap="Greens")
plt.title(f"Confusion matrix (val acc {val_acc * 100:.1f}%)")
plt.xticks(range(num_classes), short, rotation=90, fontsize=7)
plt.yticks(range(num_classes), short, fontsize=7)
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.colorbar()
plt.tight_layout()
plt.savefig(os.path.join(args.out_dir, "confusion_matrix.png"), dpi=150)


# ---------------------------------------------------------------- 4. Sample images for the demo
sample_dir = os.path.join(args.out_dir, "sample_images")
os.makedirs(sample_dir, exist_ok=True)
wanted = []
for crop in ("Tomato", "Potato", "Pepper", "Corn", "Apple", "Grape"):
    wanted += [c for c in class_names if c.startswith(crop)]
for cls in wanted[:24]:
    files = sorted(os.listdir(os.path.join(data_dir, cls)))
    for k, fname in enumerate(files[-2:]):  # 2 images per class for testing the demo
        safe = cls.replace(",", "").replace(" ", "_").replace("(", "").replace(")", "")
        shutil.copy(os.path.join(data_dir, cls, fname), os.path.join(sample_dir, f"{safe}_{k + 1}.jpg"))

zip_path = shutil.make_archive(args.out_dir, "zip", args.out_dir)
print("\nDONE! Download this file:", zip_path)
