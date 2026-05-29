import random

import pandas as pd
import itertools
from entity import *
import math

# 参数量->显存需求（MB）    4（float32 4Byte） 4（pytorch框架下的估计因子，TensorRT估计因子2，ONNX Runtime估计因子3）
# 模型：yolo11 显卡：A6000 图片输入尺寸640
# 模型 参数量 最大占用显存
# (n 2.6M 192.34MB) (s 9.4M 223.14MB) (m 20.1M 296.56MB) (l 25.3M 319.34MB) (x 56.9M 454.74MB)
# 推理速度->服务速率  推理时间取倒数
# 到达率 自己设置


def get_data():
    # 为每个文件指定要读取的列名
    columns_per_file = {
        'data/01_class_scene.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/02_class_object.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/03_room_layout.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/04_jigsaw.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/05_segmentsemantic.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/06_normal.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time',  'std_performance'],
        'data/07_autoencoder.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance']
    }

    # 2. 读取每个文件前3行对应列的数据
    all_data = []

    for file, cols in columns_per_file.items():
        df = pd.read_excel(file, usecols=cols)
        df = df[cols].head(2)  # 保证列顺序
        all_data.append(df.values.tolist())

    # 3. 生成所有可能的组合（5^7）
    combinations = itertools.product(*all_data)
    all_combinations = [list(combo) for combo in combinations]

    input_data_list = []
    for combination in all_combinations:
        rank_combination = []
        micro_mu = []
        micros_gpu = []
        micros_comp = []
        performance = []
        for com in combination:
            rank_combination.append(int(com[0]))
            micros_gpu.append(math.ceil(com[1] * 4 * 4 / 1024 / 1024))
            micros_comp.append(com[2])
            micro_mu.append(math.floor(1 / com[3]))
            performance.append(com[4])
        input_data = InputData(rank_combination, micro_mu, micros_gpu, performance, micros_comp)
        input_data_list.append(input_data)

    return input_data_list


def get_random_data(fileter=False):
    # 为每个文件指定要读取的列名
    columns_per_file = {
        'data/01_class_scene.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/02_class_object.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/03_room_layout.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/04_jigsaw.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/05_segmentsemantic.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/06_normal.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance'],
        'data/07_autoencoder.xlsx': ['rank', 'model_params', 'model_FLOPS', 'inference_time', 'std_performance']
    }

    # 2. 读取每个文件前3行对应列的数据
    all_data = []

    for file, cols in columns_per_file.items():
        if fileter is True:
            df = pd.read_excel(file.split('/')[0] + '/filter/' + file.split('/')[1], usecols=cols)
        else:
            df = pd.read_excel(file, usecols=cols)
        ranks = df['rank'].values.tolist()
        # 这个文件里面的数据有点特殊，随机选的话后面很容易没有符合推理速度的模型，在里面挑了一个推理速度适中的固定下来
        if file == 'data/04_jigsaw.xlsx':
            random_rank = 1595
        else:
            random_rank = random.choice(ranks)
        df = df[df['rank'] == random_rank]  # 保证列顺序
        all_data.append(df.values.tolist())

    rank_combination = []
    micro_mu = []
    micros_gpu = []
    micros_comp = []
    std_performance = []
    for com in all_data:
        rank_combination.append(int(com[0][0]))
        micros_gpu.append(math.ceil(com[0][1] * 4 * 4 / 1024 / 1024))
        micros_comp.append(com[0][2])
        micro_mu.append(math.floor(1 / com[0][3]))
        std_performance.append(com[0][4])
    init_data = InputData(rank_combination, micro_mu, micros_gpu, std_performance, micros_comp)

    return init_data
