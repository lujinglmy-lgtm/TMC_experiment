import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


DATA_PATH = 'result/动态结果/01-小网络/cost_comp.xlsx'
X_LABEL = 'Timeline'
Y_LABEL = 'Computational Cost (GFLOPs)'
Y_LIMITS = (0, 3200)
Y_TICK_STEPS = 8
OUTPUT_PATH = 'result/动态结果/01-小网络/cost_comp.png'


df = pd.read_excel(DATA_PATH)
# 将第一列设为行索引
df: pd.DataFrame = df.set_index(df.columns[0])
# 获取自变量名称，也就是索引列名称
iv_name = df.index.name
# 获取自变量的值
x_values = [int(c) for c in df.columns]
# 获取算法名称
algorithms = df.index.tolist()
# 获取数据
values = [df.loc[algo].astype(float).tolist() for algo in algorithms]

# 配色、标记和线型设置
base_colors = ['#e3716e', '#7ac7e2', '#54beaa', '#eca680']
extra_colors = ['#d1c3f2', '#f3d1b0', '#b7e0d8', '#e3cce2', '#cbe3f2']
all_colors = base_colors + extra_colors[:max(0, len(algorithms) - len(base_colors))]
markers = ['o', '^', 'v', '*', 's', 'P', 'D', 'h', 'X']
marker_size = 9
line_style = ['--', '--', ':', '-', '-.', ':', '--', ':', '-']
line_width = 2.5

# 绘图
sns.set(style='whitegrid')
fig, ax = plt.subplots(figsize=(8, 5))

for i, algo in enumerate(algorithms):
    ax.plot(
        x_values,
        values[i],
        label=algo,
        color=all_colors[i],
        marker=markers[i % len(markers)],
        linestyle=line_style[i % len(line_style)],
        markersize=marker_size,
        linewidth=line_width
    )

ax.legend(fontsize=12, loc='best', framealpha=0.4)
ax.set_xlabel(X_LABEL or iv_name, fontdict={'size': 16})
ax.set_ylabel(Y_LABEL, fontsize=14)
ax.set_xticks(x_values)
ax.set_xticklabels(x_values, fontsize=12)
ax.tick_params(axis='y', labelsize=12)
ax.grid(linestyle='--')
ax.set_ylim(*Y_LIMITS)
if Y_TICK_STEPS is not None:
    y_min, y_max = Y_LIMITS
    step = (y_max - y_min) / Y_TICK_STEPS
    ax.set_yticks([y_min + i * step for i in range(Y_TICK_STEPS + 1)])
plt.tight_layout()

if OUTPUT_PATH is None:
    out_dir = 'result'
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, iv_name + '.png')
else:
    out_path = OUTPUT_PATH
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

plt.savefig(out_path, dpi=500, bbox_inches='tight')
plt.show()
