# 路面病害检测系统 - YOLOv8x

基于 YOLOv8x 的路面病害自动检测系统，支持 7 类病害识别。

## 病害类别

| ID | 名称 | 说明 |
|----|------|------|
| 0 | Transverse Patch | 横向补丁 |
| 1 | Longitudinal Patch | 纵向补丁 |
| 2 | Transverse Crack | 横向裂缝 |
| 3 | Longitudinal Crack | 纵向裂缝 |
| 4 | Manhole Cover | 井盖 |
| 5 | Pothole | 坑洼 |
| 6 | Alligator Crack | 龟裂 |

## 环境要求

- Python 3.9+
- NVIDIA GPU（推荐 A5000 24GB）
- CUDA 11.8+

## 安装依赖

```bash
pip install -r requirements.txt
```

## 数据集结构

```
data/
├── images/
│   ├── train/   # 6400 张
│   ├── valid/   # 800 张
│   └── test/    # 800 张
├── labels/
│   ├── train/
│   ├── valid/
│   └── test/
└── data.yaml
```

## 训练

```bash
# 标准训练（推荐）
python train.py

# 高分辨率训练（提升小目标精度，显存需求更高）
python train.py --img 1280 --batch 8

# 断点续训
python train.py --resume

# 自定义参数
python train.py --epochs 200 --batch 16 --device 0
```

训练结果保存在 `runs/detect/roadyolo/`

## 评估

```bash
# 评估验证集
python evaluate.py

# 评估测试集
python evaluate.py --split test

# 自定义置信度/IoU
python evaluate.py --split test --conf 0.25 --iou 0.5
```

## 推理

```bash
# 单张图片
python infer.py --source data/images/test/img001.jpg

# 整个目录
python infer.py --source data/images/test/

# 视频
python infer.py --source road_video.mp4

# 调整阈值
python infer.py --source data/images/test/ --conf 0.3 --iou 0.45

# 同时保存 YOLO 格式标注
python infer.py --source data/images/test/ --save-txt
```

推理结果保存在 `runs/infer/results/`

## 可视化

```bash
# 全部可视化
python visualize.py --mode all

# 训练曲线
python visualize.py --mode curves

# 样本预测对比
python visualize.py --mode samples --n 16

# PR 曲线（需先运行 evaluate.py）
python visualize.py --mode pr
```

可视化结果保存在 `runs/visualize/`

## 预期性能（A5000 24GB）

| 指标 | 预期值 |
|------|--------|
| mAP50 | ~0.78-0.85 |
| mAP50-95 | ~0.52-0.62 |
| 训练时间 | ~2-4 小时（150 epochs）|
| 推理速度 | ~50-80 FPS（640px）|
