import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


DATA_PATH = 'result/动态结果/控制时延比资源消耗/控制时延比计算量消耗.xlsx'
X_LABEL = 'Scale'
Y_LABEL = 'Computational Cost (GFLOPs)'
Y_LIMITS = (0, 60000)
Y_TICK_STEPS = 6
OUTPUT_PATH = 'result/动态结果/控制时延比资源消耗/控制时延比计算量消耗.png'
BAR_WIDTH = 0.12


df = pd.read_excel(DATA_PATH)
# 将第一列设置为行索引
df = df.set_index(df.columns[0])

# 获取自变量名称和值
iv_name = df.index.name
x_values = [str(c) for c in df.columns]

# 获取算法名称和对应的数据
algorithms = df.index.tolist()
values = [df.loc[algo].astype(float).tolist() for algo in algorithms]

# 配色设置
base_colors = ['#e3716e', '#7ac7e2', '#54beaa', '#eca680']
extra_colors = ['#d1c3f2', '#f3d1b0', '#b7e0d8', '#e3cce2', '#cbe3f2']
all_colors = base_colors + extra_colors[:max(0, len(algorithms) - len(base_colors))]

# 计算每根柱子相对于组中心的偏移量
n_groups = len(x_values)
n_algs = len(algorithms)
offsets = np.arange(n_algs) * BAR_WIDTH - (BAR_WIDTH * (n_algs - 1) / 2)
group_centers = np.arange(n_groups)

# 绘图
sns.set(style='whitegrid')
fig, ax = plt.subplots(figsize=(8, 5))

for i, algo in enumerate(algorithms):
    ax.bar(
        group_centers + offsets[i],
        values[i],
        width=BAR_WIDTH,
        label=algo,
        color=all_colors[i],
        edgecolor='none'
    )

ax.set_xlabel(X_LABEL or iv_name, fontdict={'size': 16})
ax.set_ylabel(Y_LABEL, fontsize=14)
ax.set_xticks(group_centers)
ax.set_xticklabels(x_values, fontsize=12)
ax.tick_params(axis='y', labelsize=12)
ax.legend(fontsize=12, loc='best', framealpha=0.4)
ax.grid(axis='y', linestyle='--')

if Y_LIMITS is not None:
    ax.set_ylim(*Y_LIMITS)
    if Y_TICK_STEPS is not None:
        y_min, y_max = Y_LIMITS
        step = (y_max - y_min) / Y_TICK_STEPS
        ax.set_yticks([y_min + i * step for i in range(Y_TICK_STEPS + 1)])

plt.tight_layout()

if OUTPUT_PATH is None:
    out_dir = 'result'
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, iv_name + 'a.png')
else:
    out_path = OUTPUT_PATH
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

plt.savefig(out_path, dpi=500, bbox_inches='tight')
plt.show()
