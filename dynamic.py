import math

import pandas as pd
import numpy as np
from entity import *
from initialize import *
import random
import matplotlib
matplotlib.use('TkAgg')


def change_request_flow_lamda(micros_list: list[Microservice], request_flows, request_flows_lamda, min_performance,
                              interval):
    """
    随机改变一条请求流的到达率
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :param micros_list: 微服务列表
    :param min_performance: 每类服务的最小表现
    :param interval: 动态伸缩的区间
    :return: 请求到达率改变的微服务编号、最低推理速度、最小精度要求[type, inference_time, min_performance]
    """
    # print('---------------------------------------请求发生改变---------------------------------------')
    # 获取当前每个微服务的请求到达率
    old_micros_lamda, micros_instance_num = calculate_micros_lamda_instance(request_flows, request_flows_lamda,
                                                                            micros_list)
    # 随机获取要改变的请求流的到达率
    flow_index: int = random.randint(0, len(request_flows_lamda) - 1)
    # 改变该请求流的请求到达率
    stretch_factor = random.uniform(interval[0], interval[1])
    request_flows_lamda[flow_index] = math.ceil(request_flows_lamda[flow_index] * stretch_factor)
    # 获取更新后的每个微服务的请求到达率
    new_micros_lamda, _ = calculate_micros_lamda_instance(request_flows, request_flows_lamda, micros_list)
    result_list = []
    print(f'伸缩因子为：{stretch_factor}')
    for i in range(len(new_micros_lamda)):
        if old_micros_lamda[i] != new_micros_lamda[i]:
            # print(f'第{i}个微服务请求到达率发生变化{old_micros_lamda[i]} -> {new_micros_lamda[i]}')
            mu = math.ceil(new_micros_lamda[i] / micros_instance_num[i])
            # print(f'改变后最小服务速率为{mu}')
            inference_time = 1.0 / mu
            # print(f'第{i}种微服务请求到达率发生变化{old_micros_lamda[i]} -> {new_micros_lamda[i]}，最慢推理速度要求为{1.0 / mu}s')
            result_list.append([i, inference_time, min_performance[i]])
    return result_list


def get_best_model(result):
    """
    根据变化结果选取模型
    :param result: [type, inference_time, min_performance]
    :return:
    """
    file_name_list = ['data/01_class_scene.xlsx', 'data/02_class_object.xlsx', 'data/03_room_layout.xlsx',
                      'data/04_jigsaw.xlsx', 'data/05_segmentsemantic.xlsx', 'data/06_normal.xlsx',
                      'data/07_autoencoder.xlsx']
    # 读取所有模型数据
    df = pd.read_excel(file_name_list[result[0]])
    all_model: list[Model] = []
    # 将表格数据转化为对象
    for row in df.to_dict('records'):
        rank = int(row['rank'])
        gstc_value = row['gstc_value']
        model_params = row['model_params']
        model_flops = row['model_FLOPS']
        inference_time = row['inference_time']
        performance = row['performance']
        std_performance = row['std_performance']
        model = Model(rank, gstc_value, model_params, inference_time, performance, std_performance, model_flops)
        all_model.append(model)

    remove_index_list = []
    for i in range(len(all_model)):
        # 如果当前模型的推理时间大于最低推理时间，删除这条数据
        if all_model[i].inference_time > result[1]:
            remove_index_list.append(i)
    # 先将列表反转，再删除对应元素
    remove_index_list.reverse()
    for index in remove_index_list:
        all_model.pop(index)
    if len(all_model) == 0:
        message = f'没有找到微服务{result[0]}符合条件的模型'
        print(message)
        raise ValueError(message)
    # 求解帕累托前沿
    pareto = pareto_front(all_model)
    # 找到最优模型
    best_model = select_best_model(pareto, weights=(0.7, 0.1, 0.1, 0.1))
    # TODO 这里还要处理如果最优模型的精度小于最低阈值
    if best_model.performance < result[2]:
        pass
    return best_model


def is_dominated(point, others):
    """
    判断当前点是否被 others 中的某一个点支配
    :param point: 当前点
    :param others: 其它点
    :return: True or False
    """
    for other in others:
        if all(o <= p for o, p in zip(other, point)) and any(o < p for o, p in zip(other, point)):
            return True
    return False


def pareto_front(model_list):
    """
    寻找帕累托最优前沿
    :param model_list: 模型对象列表
    :return: 帕累托最优模型列表
    """
    # 构造指标矩阵
    metrics = np.array([
        [-model.gstc_value, model.model_params, model.inference_time, model.model_flops]
        for model in model_list
    ])

    pareto_indices = []
    for i, point in enumerate(metrics):
        others = np.delete(metrics, i, axis=0)
        if not is_dominated(point, others):
            pareto_indices.append(i)

    pareto_models = [model_list[i] for i in pareto_indices]
    return pareto_models


def select_best_model(models, weights):
    """
    根据权重选择最优模型
    :param models: 帕累托前沿的模型
    :param weights: 权重(gstc_value, 参数量, 推理时间, 计算量)
    :return: 最优模型
    """
    # 如果只有一个模型直接返回
    if len(models) == 1:
        return models[0]

    data = np.array([[-m.gstc_value, m.model_params, m.inference_time, m.model_flops] for m in models], dtype=float)

    # 安全 Min-max 归一化
    range_values = data.max(axis=0) - data.min(axis=0)
    range_values[range_values == 0] = 1
    normed = (data - data.min(axis=0)) / range_values
    # normed = (data - data.min(axis=0)) / (data.max(axis=0) - data.min(axis=0))
    scores = normed @ np.array(weights)

    best_index = np.argmin(scores)
    return models[best_index]


def update_input_micros(result_list, micros_list: list[Microservice], input_data: InputData):
    """
    更新输入和微服务
    :param result_list: [[type, inference_time, min_performance], ...]
    :param micros_list: 微服务列表
    :param input_data: 输入数据
    :return:
    """
    for result in result_list:
        # 获取当前微服务的最优模型
        try:
            # TODO 学长要实现的接口在这里，可以根据result里面的type和inference_time去搜索，min_performance不用也行
            # TODO 重写这个get_best_model就好
            best_model = get_best_model(result)
        except ValueError:
            raise ValueError
        # 获取当前的微服务，修改微服务的属性
        micro_type = result[0]
        micro = micros_list[micro_type]
        micro.micro_mu = math.ceil(1 / best_model.inference_time)
        micro.micro_gpu = math.ceil(best_model.model_params * 16 / 1024 / 1024)
        micro.micro_comp = best_model.model_flops

        # 修改输入数据
        input_data.rank_combination[micro_type] = best_model.rank
        input_data.micro_mu[micro_type] = micro.micro_mu
        input_data.micros_gpu[micro_type] = micro.micro_gpu
        input_data.micros_comp[micro_type] = micro.micro_comp
        input_data.std_performance[micro_type] = best_model.std_performance


def update_servers(micros_list: list[Microservice], servers_list: list[Server]):
    """
    更新服务器的GPU和计算量信息，并清除路由信息
    :param micros_list:
    :param servers_list:
    :return:
    """
    for server in servers_list:
        # 首先将服务器的路由信息清空
        for i in range(len(server.micros_lam)):
            server.micros_lam[i] = 0
        # 更新GPU和计算量信息
        server.remainder_gpu = server.sum_gpu
        server.remainder_comp = server.sum_comp
        for i in range(len(server.deployment)):
            server.remainder_gpu -= server.deployment[i] * micros_list[i].micro_gpu
            server.remainder_comp -= server.deployment[i] * micros_list[i].micro_comp


def flows_lamda_change_LAMRA(micros_list: list[Microservice], request_flows, request_flows_lamda, min_performance):
    # 获取每个微服务的实例数
    micros_instance_num = [micro.instance_num for micro in micros_list]
    # 修改每个请求的到达率
    for i in range(len(request_flows_lamda)):
        request_flows_lamda[i] = random.randint(200, 600)
    # 获取更新后的每个微服务的请求到达率
    new_micros_lamda, _ = calculate_micros_lamda_instance(request_flows, request_flows_lamda, micros_list)
    # 更新每个微服务的总到达率
    for i in range(len(micros_list)):
        micros_list[i].sum_lamda = new_micros_lamda[i]
    result_list = []
    for i in range(len(new_micros_lamda)):
        mu = math.ceil(new_micros_lamda[i] / micros_instance_num[i])
        inference_time = 1.0 / mu
        # 封装每个微服务在当前请求波动下的最小推理时间
        result_list.append([i, inference_time, min_performance[i]])
    return result_list





