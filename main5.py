import random
from initialize import init_microservice, calculate_server_num, init_server
from deploy import *
from route import calculate_server_lamda, calculate_system_delay
import time
from MDSGA import MDSGA_deploy
import util
import get_input
from dynamic import *
from entity import *


# 服务器的核心数
server_core_num = 16
# 服务器的显存大小 24GB
server_gpu = 24 * 1024
# 服务器支持的浮点运算量 82.58TFLOPS
server_comp = 82.58 * 1000
# 微服务的种类数
micro_type = 7

min_performance = [0, 0, 0, 0, 0, 0, 0]


def random_generate_inputs(flow_type_num, avg_flow_length):
    """
    随机生成实验数据
    :param flow_type_num: 请求链种类数
    :param avg_flow_length: 平均请求链长度
    :return:
    """
    # 随机生成请求流
    request_flows = []
    micros_mu = []
    micros_gpu = []

    # 生成微服务列表、微服务的处理速率、每个微服务需要的显存数
    micro_list = [i for i in range(micro_type)]
    micros_mu = [random.randint(30, 50) for i in range(micro_type)]
    micros_gpu = [random.randint(500, 1000) for i in range(micro_type)]
    # 随机生成请求流
    while True:
        request_flows = []
        request_flows_lamda = []
        for i in range(flow_type_num):
            length = random.randint(avg_flow_length - 1, avg_flow_length + 1)
            flow = random.choices(micro_list, weights=[1, 1, 1, 0.1, 1, 1, 1], k=length)
            flow.sort()
            request_flows.append(flow)
            request_flows_lamda.append(random.randint(200, 600))
        covered = {m for flow in request_flows for m in flow}
        if covered == set(micro_list):
            break
    return request_flows, request_flows_lamda, micros_mu, micros_gpu


def init_JCQDA(flow_type_num, avg_flow_length):
    """
    本文算法的初始化
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :return: 微服务列表、服务器列表、输入数据、请求流和请求到达率
    """
    # 初始输入数据
    input_data = get_input.get_random_data()
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    # 随机生成请求流和请求流的到达率
    request_flows, request_flows_lamda, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    JCQDA_deploy(micros_list, server_list)
    # 将微服务列表恢复至原来的顺序
    micros_list.sort(key=lambda x: x.micro_type)
    # 获取每种微服务在系统中的平均排队和处理时延
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    # 系统平均时延
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    util.show_result(input_data, micros_list, avg_delay, server_num)
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_CDRA(flow_type_num, avg_flow_length):
    """
    运行CDRA算法
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :return:
    """
    # 初始输入数据
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    CDRA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 返回初始化的参数
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_MDSGA(flow_type_num, avg_flow_length):
    """
    运行MDSGA算法
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :return:
    """
    # 初始输入数据
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    MDSGA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 返回初始化的参数
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_GRLS(flow_type_num, avg_flow_length):
    """
    运行GRLS算法
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :return:
    """
    # 初始输入数据
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    GRLS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 返回初始化的参数
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_CDS(flow_type_num, avg_flow_length):
    """
    运行CDS算法
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :return:
    """
    # 初始输入数据
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    CDS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 返回初始化的参数
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def flows_change_run_LAMRA(micros_list: list[Microservice], server_list: list[Server], input_data: InputData,
                           request_flows, request_flows_lamda):
    """
    请求发生变化后运行LAMRA
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :param input_data: 输入数据
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :return:
    """
    # 模拟请求到达率改变，返回每个微服务的[type, inference_time, min_performance]
    result_list = flows_lamda_change_LAMRA(micros_list, request_flows, request_flows_lamda, min_performance)
    # 更新微服务和输入数据
    try:
        update_input_micros(result_list, micros_list, input_data)
    except ValueError as e:
        raise e
    # 更新服务器的GPU和计算量信息，清除路由信息
    update_servers(micros_list, server_list)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay: list[float] = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 计算平均时延
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    result = util.show_result(input_data, micros_list, avg_delay, len(server_list))
    return result


# 基于模型替换的动态算法
def run_LAMRA(flow_type_num, avg_flow_length, random_seed, change_num=24):
    random.seed(random_seed)
    # 初始部署
    micros_list, server_list, input_data, request_flows, request_flows_lamda = init_JCQDA(flow_type_num, avg_flow_length)

    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []
    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        try:
            result = flows_change_run_LAMRA(micros_list, server_list, input_data, request_flows, request_flows_lamda)
        except ValueError as e:
            raise e
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# CDRA重新部署
def run_CDRA(flow_type_num, avg_flow_length, random_seed, change_num=24):
    random.seed(random_seed)
    micros_list, server_list, input_data, request_flows, request_flows_lamda = init_CDRA(flow_type_num, avg_flow_length)
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        # 请求变化
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)
        # 重置微服务列表
        for micro in micros_list:
            micro.instance_num = 0
            micro.sum_lamda = 0
        # 重新运行
        # 计算需要服务器的台数
        server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
        # 初始化服务器
        server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
        # 部署
        CDRA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

        # 请求路由
        micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
        # 计算系统的时延
        flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
        # 获取结果
        sum_response_delay = 0
        for j in range(len(flows_delay)):
            sum_response_delay += flows_delay[j] * request_flows_lamda[j]
        avg_delay = sum_response_delay / sum(request_flows_lamda)
        result = util.show_result(input_data, micros_list, avg_delay, server_num)

        # 记录结果
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# MDSGA重新部署
def run_MDSGA(flow_type_num, avg_flow_length, random_seed, change_num=24):
    random.seed(random_seed)
    micros_list, server_list, input_data, request_flows, request_flows_lamda = init_MDSGA(flow_type_num,
                                                                                          avg_flow_length)
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        # 请求变化
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)
        # 重置微服务列表
        for micro in micros_list:
            micro.instance_num = 0
            micro.sum_lamda = 0
        # 重新运行
        # 计算需要服务器的台数
        server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
        # 初始化服务器
        server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
        # 部署
        MDSGA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

        # 请求路由
        micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
        # 计算系统的时延
        flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
        # 获取结果
        sum_response_delay = 0
        for j in range(len(flows_delay)):
            sum_response_delay += flows_delay[j] * request_flows_lamda[j]
        avg_delay = sum_response_delay / sum(request_flows_lamda)
        result = util.show_result(input_data, micros_list, avg_delay, server_num)

        # 记录结果
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# RLS重新部署
def run_GRLS(flow_type_num, avg_flow_length, random_seed, change_num=24):
    random.seed(random_seed)
    micros_list, server_list, input_data, request_flows, request_flows_lamda = init_GRLS(flow_type_num, avg_flow_length)
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        # 请求变化
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)
        # 重置微服务列表
        for micro in micros_list:
            micro.instance_num = 0
            micro.sum_lamda = 0
        # 重新运行
        # 计算需要服务器的台数
        server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
        # 初始化服务器
        server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
        # 部署
        GRLS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

        # 请求路由
        micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
        # 计算系统的时延
        flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
        # 获取结果
        sum_response_delay = 0
        for j in range(len(flows_delay)):
            sum_response_delay += flows_delay[j] * request_flows_lamda[j]
        avg_delay = sum_response_delay / sum(request_flows_lamda)
        result = util.show_result(input_data, micros_list, avg_delay, server_num)

        # 记录结果
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# CDS重新部署
def run_CDS(flow_type_num, avg_flow_length, random_seed, change_num=24):
    random.seed(random_seed)
    micros_list, server_list, input_data, request_flows, request_flows_lamda = init_CDS(flow_type_num, avg_flow_length)
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        # 请求变化
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)
        # 重置微服务列表
        for micro in micros_list:
            micro.instance_num = 0
            micro.sum_lamda = 0
        # 重新运行
        # 计算需要服务器的台数
        server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list, server_comp)
        # 初始化服务器
        server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
        # 部署
        CDS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

        # 请求路由
        micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
        # 计算系统的时延
        flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
        # 获取结果
        sum_response_delay = 0
        for j in range(len(flows_delay)):
            sum_response_delay += flows_delay[j] * request_flows_lamda[j]
        avg_delay = sum_response_delay / sum(request_flows_lamda)
        result = util.show_result(input_data, micros_list, avg_delay, server_num)

        # 记录结果
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


def save_result(filename, result):
    """
    保存结果
    :param filename: 文件名
    :param result: 数据
    :return:
    """
    for r in result:
        util.append_list_to_excel(r, filename)


# 对比算法实例数相同，不同算法每次变化相同
# 小场景：flow_length = 4, flow_type_num = 10
# 中场景：flow_length = 6, flow_type_num = 30
# 大场景：flow_length = 8, flow_type_num = 50

if __name__ == '__main__':
    flow_type_num = 50
    flow_length = 8

    head = ['Timeline']
    for i in range(24):
        head.append(i + 1)

    random_seed = 5

    try:
        # 本文算法
        delay_list1, service_quality_list1, cost_gpu_list1, cost_comp_list1 = run_LAMRA(flow_type_num, flow_length, random_seed)
        delay_list1.insert(0, 'LAMRA')
        service_quality_list1.insert(0, 'LAMRA')
        cost_gpu_list1.insert(0, 'LAMRA')
        cost_comp_list1.insert(0, 'LAMRA')

        delay_list2, service_quality_list2, cost_gpu_list2, cost_comp_list2 = run_CDRA(flow_type_num, flow_length, random_seed)
        delay_list2.insert(0, 'CDRA')
        service_quality_list2.insert(0, 'CDRA')
        cost_gpu_list2.insert(0, 'CDRA')
        cost_comp_list2.insert(0, 'CDRA')

        delay_list3, service_quality_list3, cost_gpu_list3, cost_comp_list3 = run_MDSGA(flow_type_num, flow_length, random_seed)
        delay_list3.insert(0, 'MDSGA')
        service_quality_list3.insert(0, 'MDSGA')
        cost_gpu_list3.insert(0, 'MDSGA')
        cost_comp_list3.insert(0, 'MDSGA')

        delay_list4, service_quality_list4, cost_gpu_list4, cost_comp_list4 = run_GRLS(flow_type_num, flow_length, random_seed)
        delay_list4.insert(0, 'GRLS')
        service_quality_list4.insert(0, 'GRLS')
        cost_gpu_list4.insert(0, 'GRLS')
        cost_comp_list4.insert(0, 'GRLS')

        delay_list5, service_quality_list5, cost_gpu_list5, cost_comp_list5 = run_CDS(flow_type_num, flow_length, random_seed)
        delay_list5.insert(0, 'CDS')
        service_quality_list5.insert(0, 'CDS')
        cost_gpu_list5.insert(0, 'CDS')
        cost_comp_list5.insert(0, 'CDS')


        delay_list = [head, delay_list1, delay_list2, delay_list3, delay_list4, delay_list5]
        service_quality = [head, service_quality_list1, service_quality_list2, service_quality_list3,
                           service_quality_list4, service_quality_list5]
        cost_gpu_list = [head, cost_gpu_list1, cost_gpu_list2, cost_gpu_list3, cost_gpu_list4, cost_gpu_list5]
        cost_comp_list = [head, cost_comp_list1, cost_comp_list2, cost_comp_list3, cost_comp_list4, cost_comp_list5]

        save_result('result/delay.xlsx', delay_list)
        save_result('result/service_quality.xlsx', service_quality)
        save_result('result/cost_gpu.xlsx', cost_gpu_list)
        save_result('result/cost_comp.xlsx', cost_comp_list)
    except ValueError:
        print(ValueError)




















