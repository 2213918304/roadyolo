"""
路面病害检测 - 模型评估脚本

Usage:
    python evaluate.py                              # 评估最优权重
    python evaluate.py --weights runs/detect/roadyolo/weights/best.pt
    python evaluate.py --split test                 # 在测试集上评估
    python evaluate.py --conf 0.001 --iou 0.6       # 自定义阈值（精确评估）
"""

import argparse
import json
from pathlib import Path

import numpy as np
from ultralytics import YOLO


PROJECT_ROOT = Path(__file__).parent.resolve()
DATA_YAML    = PROJECT_ROOT / "data" / "data.yaml"
DEFAULT_WEIGHTS = PROJECT_ROOT / "runs" / "detect" / "roadyolo" / "weights" / "best.pt"

CLASS_NAMES = [
    "Transverse Patch",
    "Longitudinal Patch",
    "Transverse Crack",
    "Longitudinal Crack",
    "Manhole Cover",
    "Pothole",
    "Alligator Crack",
]


def parse_args():
    parser = argparse.ArgumentParser(description="YOLOv8 路面病害评估")
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS), help="模型权重路径")
    parser.add_argument("--data",    default=str(DATA_YAML),       help="数据集 yaml")
    parser.add_argument("--split",   default="val",  choices=["val", "test"], help="评估集")
    parser.add_argument("--batch",   type=int, default=16)
    parser.add_argument("--img",     type=int, default=640)
    parser.add_argument("--device",  default="0")
    parser.add_argument("--conf",    type=float, default=0.001,  help="置信度阈值（低值=精确mAP）")
    parser.add_argument("--iou",     type=float, default=0.6,    help="NMS IoU 阈值")
    parser.add_argument("--save-json", action="store_true", help="保存结果为 JSON")
    return parser.parse_args()


def print_results_table(metrics):
    """打印逐类精度表格."""
    print("\n" + "=" * 75)
    print(f"  {'Class':<22} {'Images':>7} {'Instances':>10} {'P':>8} {'R':>8} {'mAP50':>8} {'mAP50-95':>10}")
    print("  " + "-" * 73)

    results_dict = metrics.results_dict
    box = metrics.box

    # 总体
    print(
        f"  {'all':<22} "
        f"{int(box.mp * 100):>7} "
        f"{'':>10} "
        f"{box.mp:>8.3f} "
        f"{box.mr:>8.3f} "
        f"{box.map50:>8.3f} "
        f"{box.map:>10.3f}"
    )
    print("  " + "-" * 73)

    # 逐类
    if hasattr(box, 'ap_class_index') and box.ap_class_index is not None:
        for i, cls_idx in enumerate(box.ap_class_index):
            cls_name = CLASS_NAMES[cls_idx] if cls_idx < len(CLASS_NAMES) else f"class_{cls_idx}"
            ap50     = box.ap50[i]    if hasattr(box, 'ap50')    else 0.0
            ap       = box.ap[i]      if hasattr(box, 'ap')      else 0.0
            p        = box.p[i]       if hasattr(box, 'p')       else 0.0
            r        = box.r[i]       if hasattr(box, 'r')       else 0.0
            print(
                f"  {cls_name:<22} "
                f"{'':>7} "
                f"{'':>10} "
                f"{p:>8.3f} "
                f"{r:>8.3f} "
                f"{ap50:>8.3f} "
                f"{ap:>10.3f}"
            )

    print("=" * 75)


def main():
    args = parse_args()

    weights_path = Path(args.weights)
    if not weights_path.exists():
        print(f"[错误] 权重文件不存在: {weights_path}")
        print("  请先运行 train.py 完成训练")
        return

    print("=" * 60)
    print("  路面病害检测 - 模型评估")
    print(f"  权重:  {weights_path}")
    print(f"  数据:  {args.data}  [{args.split}]")
    print(f"  Conf:  {args.conf}  IoU: {args.iou}")
    print("=" * 60)

    model = YOLO(str(weights_path))

    metrics = model.val(
        data=args.data,
        split=args.split,
        batch=args.batch,
        imgsz=args.img,
        device=args.device,
        conf=args.conf,
        iou=args.iou,
        plots=True,
        verbose=True,
        save_json=args.save_json,
    )

    print_results_table(metrics)

    summary = {
        "weights": str(weights_path),
        "split":   args.split,
        "mAP50":   float(metrics.box.map50),
        "mAP50_95": float(metrics.box.map),
        "precision": float(metrics.box.mp),
        "recall":    float(metrics.box.mr),
    }

    out_json = PROJECT_ROOT / "runs" / "detect" / "roadyolo" / f"eval_{args.split}.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"\n  结果已保存: {out_json}")


if __name__ == "__main__":
    main()
