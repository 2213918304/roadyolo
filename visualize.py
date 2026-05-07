"""
路面病害检测 - 可视化脚本

Usage:
    python visualize.py --mode curves        # 训练曲线
    python visualize.py --mode samples       # 验证集样本预览（含GT与预测对比）
    python visualize.py --mode pr            # PR 曲线
    python visualize.py --mode all           # 全部
    python visualize.py --mode samples --n 16 --conf 0.25
"""

import argparse
import random
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from ultralytics import YOLO


PROJECT_ROOT    = Path(__file__).parent.resolve()
DEFAULT_WEIGHTS = PROJECT_ROOT / "runs" / "detect" / "roadyolo" / "weights" / "best.pt"
RUNS_DIR        = PROJECT_ROOT / "runs" / "detect" / "roadyolo"
OUTPUT_DIR      = PROJECT_ROOT / "runs" / "visualize"

CLASS_NAMES = [
    "Transverse Patch",
    "Longitudinal Patch",
    "Transverse Crack",
    "Longitudinal Crack",
    "Manhole Cover",
    "Pothole",
    "Alligator Crack",
]

PALETTE = [
    "#00CC44", "#00AA66", "#FF6600", "#CC3300",
    "#0033FF", "#FF0000", "#BB00BB",
]


def parse_args():
    parser = argparse.ArgumentParser(description="路面病害可视化")
    parser.add_argument("--mode",    default="all", choices=["curves", "samples", "pr", "all"])
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    parser.add_argument("--n",       type=int, default=16, help="样本预览数量")
    parser.add_argument("--conf",    type=float, default=0.25)
    parser.add_argument("--device",  default="0")
    parser.add_argument("--split",   default="val", choices=["val", "test"])
    return parser.parse_args()


def plot_training_curves(runs_dir: Path, output_dir: Path):
    """绘制训练曲线（loss / mAP）."""
    results_csv = runs_dir / "results.csv"
    if not results_csv.exists():
        print(f"  [跳过] 未找到 results.csv: {results_csv}")
        return

    df = pd.read_csv(results_csv)
    df.columns = df.columns.str.strip()

    fig, axes = plt.subplots(2, 3, figsize=(16, 9))
    fig.suptitle("Training Curves - Road Defect Detection", fontsize=14, fontweight="bold")

    metrics = [
        ("train/box_loss",  "Train Box Loss",  axes[0, 0]),
        ("train/cls_loss",  "Train Cls Loss",  axes[0, 1]),
        ("train/dfl_loss",  "Train DFL Loss",  axes[0, 2]),
        ("val/box_loss",    "Val Box Loss",    axes[1, 0]),
        ("metrics/mAP50(B)", "mAP@50",         axes[1, 1]),
        ("metrics/mAP50-95(B)", "mAP@50-95",  axes[1, 2]),
    ]

    for col, title, ax in metrics:
        if col in df.columns:
            ax.plot(df["epoch"], df[col], linewidth=2, color="#2196F3")
            ax.set_title(title)
            ax.set_xlabel("Epoch")
            ax.grid(True, alpha=0.3)
            ax.spines[["top", "right"]].set_visible(False)
        else:
            ax.set_title(f"{title} (N/A)")
            ax.axis("off")

    plt.tight_layout()
    out = output_dir / "training_curves.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] 训练曲线已保存: {out}")


def plot_class_distribution(output_dir: Path):
    """绘制训练集类别分布."""
    labels_dir = PROJECT_ROOT / "data" / "labels" / "train"
    if not labels_dir.exists():
        print(f"  [跳过] 未找到标签目录: {labels_dir}")
        return

    counts = {i: 0 for i in range(len(CLASS_NAMES))}
    for txt in labels_dir.glob("*.txt"):
        try:
            lines = txt.read_text().strip().splitlines()
            for line in lines:
                cls_id = int(line.split()[0])
                if cls_id in counts:
                    counts[cls_id] += 1
        except Exception:
            continue

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(
        range(len(CLASS_NAMES)),
        [counts[i] for i in range(len(CLASS_NAMES))],
        color=PALETTE,
        edgecolor="white",
        linewidth=0.5,
    )
    ax.set_xticks(range(len(CLASS_NAMES)))
    ax.set_xticklabels(CLASS_NAMES, rotation=25, ha="right", fontsize=9)
    ax.set_ylabel("Instance Count")
    ax.set_title("Training Set - Class Distribution", fontsize=12, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)

    for bar, (_, cnt) in zip(bars, counts.items()):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 50,
                str(cnt), ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    out = output_dir / "class_distribution.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] 类别分布已保存: {out}")


def plot_sample_predictions(weights_path: Path, output_dir: Path, n: int, conf: float, device: str, split: str):
    """随机抽取验证/测试集图片，显示预测结果."""
    img_dir = PROJECT_ROOT / "data" / "images" / split
    if not img_dir.exists():
        print(f"  [跳过] 图像目录不存在: {img_dir}")
        return

    all_images = list(img_dir.glob("*.jpg")) + list(img_dir.glob("*.png"))
    if not all_images:
        print(f"  [跳过] 未找到图片: {img_dir}")
        return

    selected = random.sample(all_images, min(n, len(all_images)))

    model = YOLO(str(weights_path))

    cols = 4
    rows = (len(selected) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 5, rows * 4))
    fig.suptitle(f"Sample Predictions ({split}) - Conf≥{conf}", fontsize=13, fontweight="bold")
    axes = np.array(axes).flatten()

    for i, img_path in enumerate(selected):
        result = model.predict(str(img_path), conf=conf, device=device, verbose=False)[0]
        img_bgr = result.plot(line_width=2, font_size=10)
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        axes[i].imshow(img_rgb)
        axes[i].set_title(img_path.name[:30], fontsize=7)
        axes[i].axis("off")

    for j in range(len(selected), len(axes)):
        axes[j].axis("off")

    legend_patches = [
        mpatches.Patch(color=PALETTE[i], label=CLASS_NAMES[i])
        for i in range(len(CLASS_NAMES))
    ]
    fig.legend(handles=legend_patches, loc="lower center", ncol=4,
               fontsize=8, bbox_to_anchor=(0.5, 0))

    plt.tight_layout(rect=[0, 0.05, 1, 1])
    out = output_dir / f"sample_predictions_{split}.png"
    plt.savefig(out, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  [OK] 样本预览已保存: {out}")


def copy_yolo_pr_curves(runs_dir: Path, output_dir: Path):
    """复制 YOLO 自动生成的 PR 曲线图."""
    for fname in ["PR_curve.png", "P_curve.png", "R_curve.png", "confusion_matrix.png",
                  "confusion_matrix_normalized.png", "F1_curve.png"]:
        src = runs_dir / fname
        if src.exists():
            dst = output_dir / fname
            import shutil
            shutil.copy2(src, dst)
            print(f"  [OK] 已复制: {fname}")
        else:
            print(f"  [跳过] 未找到: {fname}（需先运行 evaluate.py --plots）")


def main():
    args = parse_args()

    output_dir = OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  路面病害检测 - 可视化")
    print(f"  模式:   {args.mode}")
    print(f"  输出:   {output_dir}")
    print("=" * 60)

    weights_path = Path(args.weights)

    if args.mode in ("curves", "all"):
        print("\n[1] 绘制训练曲线...")
        plot_training_curves(RUNS_DIR, output_dir)
        print("\n[2] 绘制类别分布...")
        plot_class_distribution(output_dir)

    if args.mode in ("pr", "all"):
        print("\n[3] 复制 PR / 混淆矩阵图...")
        copy_yolo_pr_curves(RUNS_DIR, output_dir)

    if args.mode in ("samples", "all"):
        if not weights_path.exists():
            print(f"\n  [跳过] 权重文件不存在: {weights_path}（需先完成训练）")
        else:
            print(f"\n[4] 生成样本预测图（{args.n} 张，{args.split} 集）...")
            plot_sample_predictions(
                weights_path, output_dir, args.n, args.conf, args.device, args.split
            )

    print(f"\n  全部可视化结果保存至: {output_dir}")


if __name__ == "__main__":
    main()
