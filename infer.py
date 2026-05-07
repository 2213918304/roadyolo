"""
路面病害检测 - 推理脚本

Usage:
    python infer.py --source data/images/test/img001.jpg
    python infer.py --source data/images/test/           # 整个目录
    python infer.py --source video.mp4                   # 视频
    python infer.py --source data/images/test/ --conf 0.3 --iou 0.45 --save-txt
    python infer.py --source data/images/test/ --no-save  # 仅打印，不保存
"""

import argparse
import time
from pathlib import Path

from ultralytics import YOLO


PROJECT_ROOT    = Path(__file__).parent.resolve()
DEFAULT_WEIGHTS = PROJECT_ROOT / "runs" / "detect" / "roadyolo" / "weights" / "best.pt"
DEFAULT_OUTPUT  = PROJECT_ROOT / "runs" / "infer"

CLASS_NAMES = [
    "Transverse Patch",
    "Longitudinal Patch",
    "Transverse Crack",
    "Longitudinal Crack",
    "Manhole Cover",
    "Pothole",
    "Alligator Crack",
]

# 各类别颜色（BGR）
CLASS_COLORS = {
    0: (0,   255, 0),
    1: (0,   200, 100),
    2: (255, 100, 0),
    3: (200, 50,  0),
    4: (0,   0,   255),
    5: (255, 0,   0),
    6: (180, 0,   180),
}


def parse_args():
    parser = argparse.ArgumentParser(description="YOLOv8 路面病害推理")
    parser.add_argument("--source",  required=True,             help="图片路径/目录/视频文件")
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS), help="模型权重路径")
    parser.add_argument("--output",  default=str(DEFAULT_OUTPUT),  help="结果输出目录")
    parser.add_argument("--conf",    type=float, default=0.25,  help="置信度阈值")
    parser.add_argument("--iou",     type=float, default=0.45,  help="NMS IoU 阈值")
    parser.add_argument("--img",     type=int,   default=640,   help="推理图像尺寸")
    parser.add_argument("--device",  default="0",               help="GPU 设备")
    parser.add_argument("--save-txt", action="store_true",      help="保存 YOLO 格式标注 txt")
    parser.add_argument("--no-save",  action="store_true",      help="不保存结果图片")
    parser.add_argument("--show",     action="store_true",      help="实时显示（需要桌面环境）")
    parser.add_argument("--batch",    type=int, default=1,      help="推理批大小")
    return parser.parse_args()


def print_detection_summary(results_list):
    """打印检测统计."""
    total_boxes = 0
    class_counts = {i: 0 for i in range(len(CLASS_NAMES))}

    for r in results_list:
        if r.boxes is not None:
            for cls_id in r.boxes.cls.cpu().numpy().astype(int):
                class_counts[cls_id] += 1
                total_boxes += 1

    if total_boxes == 0:
        print("  未检测到病害目标")
        return

    print(f"\n  检测统计（共 {total_boxes} 个目标）:")
    print(f"  {'类别':<25} {'数量':>6}")
    print("  " + "-" * 33)
    for cls_id, count in class_counts.items():
        if count > 0:
            print(f"  {CLASS_NAMES[cls_id]:<25} {count:>6}")


def main():
    args = parse_args()

    weights_path = Path(args.weights)
    if not weights_path.exists():
        print(f"[错误] 权重文件不存在: {weights_path}")
        print("  请先运行 train.py 完成训练")
        return

    source = Path(args.source)
    if not source.exists():
        print(f"[错误] 输入源不存在: {source}")
        return

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  路面病害检测 - 推理")
    print(f"  权重:  {weights_path}")
    print(f"  输入:  {source}")
    print(f"  输出:  {output_dir}")
    print(f"  Conf:  {args.conf}  IoU: {args.iou}")
    print("=" * 60)

    model = YOLO(str(weights_path))

    start = time.time()
    results = model.predict(
        source=str(source),
        conf=args.conf,
        iou=args.iou,
        imgsz=args.img,
        device=args.device,
        save=not args.no_save,
        save_txt=args.save_txt,
        save_conf=args.save_txt,
        project=str(output_dir),
        name="results",
        exist_ok=True,
        show=args.show,
        verbose=True,
        stream=True,
        batch=args.batch,
    )

    results_list = list(results)
    elapsed = time.time() - start

    n_images = len(results_list)
    fps = n_images / elapsed if elapsed > 0 else 0

    print(f"\n  推理完成: {n_images} 张图片 | {elapsed:.1f}s | {fps:.1f} FPS")
    print_detection_summary(results_list)

    if not args.no_save:
        print(f"\n  结果保存至: {output_dir / 'results'}")


if __name__ == "__main__":
    main()
