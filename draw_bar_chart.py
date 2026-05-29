import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

# ——— 1. 读取数据 ———
data_path = '数模.xlsx'
df = pd.read_excel(data_path)
df = df.set_index(df.columns[0])  # 第一列设为行索引

# 自变量名称和值
iv_name = df.index.name
x_values = [str(c) for c in df.columns]

# 算法名称和对应的数据
algorithms = df.index.tolist()
values = [df.loc[algo].astype(float).tolist() for algo in algorithms]

# ——— 2. 配色等设置 ———
base_colors = ['#e3716e', '#7ac7e2', '#54beaa', '#eca680']
extra_colors = ['#d1c3f2', '#f3d1b0', '#b7e0d8', '#e3cce2', '#cbe3f2']
all_colors = base_colors + extra_colors[:max(0, len(algorithms)-len(base_colors))]

# ——— 3. 手动设置柱子宽度 & 计算偏移 ———
n_groups = len(x_values)        # 组数（场景数）
n_algs = len(algorithms)      # 每组柱子数（算法数）

bar_width = 0.12  # <- 你可以在这里调整每根柱子的宽度（建议 0.1–0.2 之间）
# 计算每根柱子相对于组中心的偏移量，让它们紧密排列并整体居中
offsets = np.arange(n_algs) * bar_width - (bar_width * (n_algs - 1) / 2)

# x 轴每组的中心位置
group_centers = np.arange(n_groups)

# ——— 4. 绘图 ———
sns.set(style='whitegrid')
fig, ax = plt.subplots(figsize=(8, 5))

for i, algo in enumerate(algorithms):
    ax.bar(
        group_centers + offsets[i],  # 在组中心基础上加偏移
        values[i],                   # 对应的柱子高度
        width=bar_width,             # 手动指定宽度
        label=algo,
        color=all_colors[i],
        edgecolor='none'
    )

# ——— 5. 坐标轴 & 图例 ———
ax.set_xlabel(iv_name, fontdict={'size': 16})
ax.set_ylabel('GPU Memory Consumption (GB)', fontsize=14)

# 将 x 轴刻度放在每组柱子的正下方
ax.set_xticks(group_centers)
ax.set_xticklabels(x_values, fontsize=12)

ax.tick_params(axis='y', labelsize=12)
ax.legend(fontsize=12, loc='best', framealpha=0.4)
ax.set_ylim(0, 400000)
ax.grid(axis='y', linestyle='--')

plt.tight_layout()

# ——— 6. 保存 & 显示 ———
out_dir = 'result'
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, iv_name + 'a.png')
plt.savefig(out_path, dpi=500, bbox_inches='tight')
plt.show()
