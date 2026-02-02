# 快速开始 (Phase 1)

## 1. 准备环境

```bash
conda env create -f environment.yml
conda activate mcm
```

## 2. 运行示例（Mock 数据）

```bash
python run_acquisition.py --demo
```

## 3. 输出

- 决策 JSON: `outputs/reports/acquisition_strategy.json`
- HTML 报告: `outputs/reports/acquisition_strategy.html`

## 4. 真实数据替换

- 按 `data/demo/*.csv` 的字段格式准备 `data/real/*.csv`
- 运行：

```bash
python run_acquisition.py --data data/real
```
