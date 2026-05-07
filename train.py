"""
路面病害检测 - YOLOv8x 训练脚本

Usage:
    python train.py                          # 默认训练
    python train.py --epochs 200 --batch 8   # 自定义参数
    python train.py --resume                 # 断点续训
    python train.py --img 1280               # 高分辨率（提升小目标）

服务器环境: NVIDIA A5000 24GB
"""

import argparse
import os
from pathlib import Path

from ultralytics import YOLO


# ── 配置 ──────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.resolve()
DATA_YAML    = PROJECT_ROOT / "data" / "data.yaml"
RUNS_DIR     = PROJECT_ROOT / "runs"


def parse_args():
    parser = argparse.ArgumentParser(description="YOLOv8x 路面病害训练")
    parser.add_argument("--model",    default="yolov8x.pt",  help="预训练权重或已有模型路径")
    parser.add_argument("--epochs",   type=int, default=150,  help="训练轮数")
    parser.add_argument("--batch",    type=int, default=16,   help="批大小（A5000 24GB 推荐16）")
    parser.add_argument("--img",      type=int, default=640,  help="输入图像尺寸")
    parser.add_argument("--workers",  type=int, default=8,    help="数据加载线程数")
    parser.add_argument("--device",   default="0",            help="GPU 设备 (0 / cpu)")
    parser.add_argument("--resume",   action="store_true",    help="从上次断点继续训练")
    parser.add_argument("--name",     default="roadyolo",     help="实验名称")
    parser.add_argument("--patience", type=int, default=30,   help="早停耐心值")
    return parser.parse_args()


def main():
    args = parse_args()

    print("=" * 60)
    print("  路面病害检测 - YOLOv8x 训练")
    print(f"  数据集: {DATA_YAML}")
    print(f"  模型:   {args.model}")
    print(f"  Epochs: {args.epochs}  Batch: {args.batch}  Img: {args.img}")
    print(f"  输出:   {RUNS_DIR / 'detect' / args.name}")
    print("=" * 60)

    if args.resume:
        last_ckpt = RUNS_DIR / "detect" / args.name / "weights" / "last.pt"
        if not last_ckpt.exists():
            print(f"[错误] 未找到断点权重: {last_ckpt}")
            return
        model = YOLO(str(last_ckpt))
        print(f"[续训] 加载断点: {last_ckpt}")
    else:
        model = YOLO(args.model)
        print(f"[加载] 预训练权重: {args.model}")

    # 禁止 ultralytics 自动从网络下载（服务器无法访问 GitHub）
    os.environ["YOLO_OFFLINE"] = "1"

    results = model.train(
        data=str(DATA_YAML),
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.img,
        device=args.device,
        workers=args.workers,
        project=str(RUNS_DIR / "detect"),
        name=args.name,
        exist_ok=True,
        resume=args.resume,
        patience=args.patience,

        # ── 数据增强（最佳实践）──
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=5.0,
        translate=0.1,
        scale=0.5,
        shear=2.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.15,
        copy_paste=0.3,

        # ── 优化器 ──
        optimizer="AdamW",
        lr0=0.001,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,

        # ── 损失权重 ──
        box=7.5,
        cls=0.5,
        dfl=1.5,

        # ── 其他 ──
        val=True,
        save=True,
        save_period=10,
        plots=True,
        verbose=True,
        amp=True,
        close_mosaic=15,
    )

    best_pt = RUNS_DIR / "detect" / args.name / "weights" / "best.pt"
    print("\n" + "=" * 60)
    print(f"  训练完成!")
    print(f"  最优权重: {best_pt}")
    print(f"  mAP50:    {results.results_dict.get('metrics/mAP50(B)', 'N/A'):.4f}")
    print(f"  mAP50-95: {results.results_dict.get('metrics/mAP50-95(B)', 'N/A'):.4f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
