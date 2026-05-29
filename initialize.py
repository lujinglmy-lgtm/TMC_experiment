from entity import Microservice, Server
import util
import math


def init_microservice(request_flows, micros_mu, micros_gpu, micros_comp=None):
    """
    初始化微服务
    :param request_flows: 请求流
    :param micros_mu: 每个微服务在一个核心上的处理率 μ
    :param micros_gpu: 每个微服务所需显存大小
    :return:
    """
    micros_list = []
    if micros_comp is None:
        micros_comp = [0 for _ in range(len(micros_mu))]
    for i in range(len(micros_mu)):
        pre_suc = find_pre_suc(request_flows, i)
        micro_mu = micros_mu[i]
        micro_gpu = micros_gpu[i]
        micro = Microservice(i, pre_suc, micro_mu, micro_gpu, micros_comp[i])
        micros_list.append(micro)
    return micros_list


def calculate_resource_server_num(micros_instance_num, micros_list: list[Microservice], server_core_num, server_gpu,
                                  server_comp):
    server_num_cpu = math.ceil(sum(micros_instance_num) / server_core_num)

    gpu_num = 0
    comp_num = 0
    for i in range(len(micros_instance_num)):
        gpu_num += micros_instance_num[i] * micros_list[i].micro_gpu
        comp_num += micros_instance_num[i] * micros_list[i].micro_comp
    server_num_gpu = math.ceil(gpu_num / server_gpu)
    server_num_comp = math.ceil(comp_num / server_comp)

    return max(server_num_cpu, server_num_gpu, server_num_comp)


def find_pre_suc(request_flow, micro_type):
    """
    找到指定微服务的所有前驱和后继
    :param request_flow: 所有请求流
    :param micro_type: 指定的微服务
    :return: 指定微服务的所有前驱和后继
    """
    pre_suc_list = []
    for flow in request_flow:
        index = util.get_value_index(flow, micro_type)
        # 该请求流中没有这个微服务
        if index == -1:
            continue
        # 是该流的第一个微服务
        elif index == 0:
            if flow[index + 1] != micro_type:
                pre_suc_list.append(flow[index + 1])
        # 是该流的最后一个微服务
        elif index == len(flow) - 1:
            if flow[index - 1] != micro_type:
                pre_suc_list.append(flow[index - 1])
        else:
            if flow[index - 1] != micro_type:
                pre_suc_list.append(flow[index - 1])
            if flow[index + 1] != micro_type:
                pre_suc_list.append(flow[index + 1])
    # 去除重复元素
    pre_suc_list = list(set(pre_suc_list))
    return pre_suc_list


def calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu,
                         micros_list: list[Microservice], server_comp):
    """
    计算所需要的服务器的台数
    :param request_flows: 所有的请求流
    :param request_flows_lamda: 每个请求流的到达率
    :param server_core_num: 服务器的核心数
    :param server_gpu: 服务器的显存大小
    :param micros_list: 微服务列表
    :return: 所需服务器的数量
    """
    # 获得每个微服务总的到达率和所需要的实例数
    micros_lamda, micros_instance_num = calculate_micros_lamda_instance(request_flows, request_flows_lamda, micros_list)
    # 将每个微服务所需要的实例数和总到达率更新到微服务列表
    for i in range(len(micros_list)):
        micros_list[i].instance_num = micros_instance_num[i]
        micros_list[i].sum_lamda = micros_lamda[i]

    return calculate_resource_server_num(micros_instance_num, micros_list, server_core_num, server_gpu, server_comp)


def calculate_micros_lamda_instance(request_flows, request_flows_lamda, micros_list: list[Microservice]):
    """
    计算每个微服务的总到达速率和所需要的实例数
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :param micros_list: 微服务列表
    :return: 每个微服务总到达率列表、每个微服务所需要的实例数列表
    """
    # 首先计算每个微服务的请求到达率
    micros_lamda = [0 for i in range(len(micros_list))]
    for i in range(len(request_flows)):
        flow = request_flows[i]
        lamda = request_flows_lamda[i]
        for m in flow:
            micros_lamda[m] += lamda
    # 计算每个微服务所需要的实例数
    micros_instance_num = []
    for i in range(len(micros_lamda)):
        if micros_list[i].micro_mu <= 10:
            micros_instance_num.append(math.floor(micros_lamda[i] / micros_list[i].micro_mu) + 10)
        else:
            micros_instance_num.append(math.floor(micros_lamda[i] / micros_list[i].micro_mu) + 5)
    return micros_lamda, micros_instance_num


def init_server(server_num, server_core_num, server_gpu, micro_type, server_comp):
    """
    初始化服务器
    :param server_num: 服务器数量
    :param server_core_num: 每台服务器的核心数
    :param server_gpu: 每台服务器的显存
    :param micro_type: 微服务的种类
    :return: 服务器对象列表
    """
    server_list = []
    for i in range(server_num):
        sum_core = server_core_num
        sum_gpu = server_gpu
        deployment = [0 for i in range(micro_type)]
        server = Server(sum_core, sum_gpu, deployment, server_comp)
        server_list.append(server)
    return server_list


def calculate_server_num_new(request_flows, request_flows_lamda, server_core_num, server_gpu,
                             micros_list: list[Microservice], instance_num_factor, server_comp):
    """
    计算所需要的服务器的台数，增加了实例扩增因子
    :param request_flows: 所有的请求流
    :param request_flows_lamda: 每个请求流的到达率
    :param server_core_num: 服务器的核心数
    :param server_gpu: 服务器的显存大小
    :param micros_list: 微服务列表
    :param instance_num_factor: 实例增加因子
    :return: 所需服务器的数量
    """
    # 获得每个微服务总的到达率和所需要的实例数
    micros_lamda, micros_instance_num = calculate_micros_lamda_instance_new(request_flows, request_flows_lamda,
                                                                            micros_list, instance_num_factor)
    # 将每个微服务所需要的实例数和总到达率更新到微服务列表
    for i in range(len(micros_list)):
        micros_list[i].instance_num = micros_instance_num[i]
        micros_list[i].sum_lamda = micros_lamda[i]

    return calculate_resource_server_num(micros_instance_num, micros_list, server_core_num, server_gpu, server_comp)


def calculate_micros_lamda_instance_new(request_flows, request_flows_lamda, micros_list: list[Microservice],
                                        instance_num_factor):
    """
    计算每个微服务的总到达速率和所需要的实例数，增加了实例扩增因子
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :param micros_list: 微服务列表
    :param instance_num_factor: 实例增加因子
    :return: 每个微服务总到达率列表、每个微服务所需要的实例数列表
    """
    # 首先计算每个微服务的请求到达率
    micros_lamda = [0 for _ in range(len(micros_list))]
    for i in range(len(request_flows)):
        flow = request_flows[i]
        lamda = request_flows_lamda[i]
        for m in flow:
            micros_lamda[m] += lamda
    # 计算每个微服务所需要的实例数
    micros_instance_num = []
    for i in range(len(micros_lamda)):
        instance_num = math.ceil(micros_lamda[i] / micros_list[i].micro_mu) + 1
        print(f'微服务{i}的请求到达率为{micros_lamda[i]}，实例数为{instance_num}')
        if micros_list[i].micro_mu <= 10:
            micros_instance_num.append(int(instance_num * (1 + instance_num_factor[0])))
        else:
            micros_instance_num.append(int(instance_num * (1 + instance_num_factor[1])))
    return micros_lamda, micros_instance_num


def calculate_server_num_new2(request_flows, request_flows_lamda, server_core_num, server_gpu,
                              micros_list: list[Microservice], add_instance_num, server_comp):
    """
    计算所需要的服务器的台数
    :param request_flows: 所有的请求流
    :param request_flows_lamda: 每个请求流的到达率
    :param server_core_num: 服务器的核心数
    :param server_gpu: 服务器的显存大小
    :param micros_list: 微服务列表
    :param add_instance_num: 实例增加数
    :return: 所需服务器的数量
    """
    # 获得每个微服务总的到达率和所需要的实例数
    micros_lamda, micros_instance_num = calculate_micros_lamda_instance_new2(request_flows, request_flows_lamda,
                                                                             micros_list, add_instance_num)
    # 将每个微服务所需要的实例数和总到达率更新到微服务列表
    for i in range(len(micros_list)):
        micros_list[i].instance_num = micros_instance_num[i]
        micros_list[i].sum_lamda = micros_lamda[i]

    return calculate_resource_server_num(micros_instance_num, micros_list, server_core_num, server_gpu, server_comp)


def calculate_micros_lamda_instance_new2(request_flows, request_flows_lamda, micros_list: list[Microservice],
                                         add_instance_num):
    """
    计算每个微服务的总到达速率和所需要的实例数
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :param micros_list: 微服务列表
    :param add_instance_num: 实例增加数
    :return: 每个微服务总到达率列表、每个微服务所需要的实例数列表
    """
    # 首先计算每个微服务的请求到达率
    micros_lamda = [0 for i in range(len(micros_list))]
    for i in range(len(request_flows)):
        flow = request_flows[i]
        lamda = request_flows_lamda[i]
        for m in flow:
            micros_lamda[m] += lamda
    # 计算每个微服务所需要的实例数
    micros_instance_num = []
    for i in range(len(micros_lamda)):
        if micros_list[i].micro_mu <= 10:
            micros_instance_num.append(math.floor(micros_lamda[i] / micros_list[i].micro_mu) + add_instance_num[0])
        else:
            micros_instance_num.append(math.floor(micros_lamda[i] / micros_list[i].micro_mu) + add_instance_num[1])
    return micros_lamda, micros_instance_num



