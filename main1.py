
import random
from initialize import init_microservice, calculate_server_num, init_server
from deploy import *
from route import calculate_server_lamda, calculate_system_delay
import time
from MDSGA import MDSGA_deploy
import util
import get_input


# 服务器的核心数
server_core_num = 16
# 服务器的显存大小 24GB
server_gpu = 24 * 1024
# 服务器支持的浮点运算量 82.58TFLOPS
server_comp = 82.58 * 1000
# 微服务的种类数
micro_type = 7


# 因为这里的微服务种类只有7中，所以链中会有重复的微服务
def random_generate_inputs(flow_type_num, avg_flow_lambda, avg_flow_length):
    """
    随机生成实验数据
    :param flow_type_num: 请求链种类数
    :param avg_flow_lambda: 平均请求到达率
    :param avg_flow_length: 平均请链长
    :return:
    """

    # 生成微服务列表、微服务的处理速率、每个微服务需要的显存数
    micro_list = [i for i in range(micro_type)]
    micros_mu = [random.randint(30, 50) for i in range(micro_type)]
    micros_gpu = [random.randint(500, 1000) for i in range(micro_type)]
    micros_comp = [random.randint(10, 20) for i in range(micro_type)]
    # 随机生成请求流
    while True:
        request_flows = []
        request_flows_lamda = []
        for i in range(flow_type_num):
            length = random.randint(avg_flow_length - 1, avg_flow_length + 1)
            flow = []
            for _ in range(length):
                flow.append(random.choice(micro_list))
            flow.sort()
            request_flows.append(flow)
            request_flows_lamda.append(random.randint(avg_flow_lambda - 50, avg_flow_lambda + 50))
        covered = {m for flow in request_flows for m in flow}
        if covered == set(micro_list):
            break
    return request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp


def run_JCQDA(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    JCQDA_deploy(micros_list, server_list)
    # 将微服务列表恢复至原来的顺序
    micros_list.sort(key=lambda x: x.micro_type)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay


def run_GMDA(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    GMDA_deploy(micros_list, server_list)
    # 将微服务列表恢复至原来的顺序
    micros_list.sort(key=lambda x: x.micro_type)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay


def run_CDS(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    CDS_deploy(micros_list, server_list, request_flows, request_flows_lamda)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay


def run_MDSGA(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    MDSGA_deploy(micros_list, server_list, request_flows, request_flows_lamda)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay


def run_GRLS(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    GRLS_deploy(micros_list, server_list, request_flows, request_flows_lamda)
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay


def run_CDRA(flow_type_num, avg_flow_lambda, avg_flow_length):
    request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp = random_generate_inputs(
        flow_type_num, avg_flow_lambda, avg_flow_length)
    # 初始化微服务
    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    # 计算需要服务器的台数
    server_num = calculate_server_num(request_flows, request_flows_lamda, server_core_num, server_gpu, micros_list,
                                      server_comp)
    # 初始化服务器
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    # 部署
    CDRA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算系统的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    avg_delay = sum_response_delay / sum(request_flows_lamda)
    print(f'所有请求的平均端到端时延为：{avg_delay}')
    return avg_delay



# 静态实验：微服务种类：7，核心处理能力：30-50
# 默认配置：请求链长6，请求到达率400，请求种类30
# 因变量：时延
# 自变量：链长[4，5，6，7，8]、请求到达率[200,300,400,500,600]、请求种类[10，20，30，40，50]（三张图）




if __name__ == '__main__':
    random_seed = 0
    experiment_num = 1

    # 实验参数 TODO------------------------
    flow_type_num = 10
    avg_flow_lambda = 400
    avg_flow_length = 6

    delays = []
    # TODO------------------------
    head = ['flow_type_num']
    result = []
    for i in range(5):
        # TODO------------------------
        head.append(flow_type_num)
        # JCQDA
        random.seed(random_seed)
        delay1 = run_JCQDA(flow_type_num, avg_flow_lambda, avg_flow_length)
        # CDRA
        random.seed(random_seed)
        delay2 = run_CDRA(flow_type_num, avg_flow_lambda, avg_flow_length)
        # MDSGA
        random.seed(random_seed)
        delay3 = run_MDSGA(flow_type_num, avg_flow_lambda, avg_flow_length)
        # RLS
        random.seed(random_seed)
        delay4 = run_GRLS(flow_type_num, avg_flow_lambda, avg_flow_length)
        # CDS
        random.seed(random_seed)
        delay5 = run_CDS(flow_type_num, avg_flow_lambda, avg_flow_length)

        delays.append([delay1, delay2, delay3, delay4, delay5])
        # TODO------------------------
        flow_type_num += 10
    result.append(head)
    algorithms = ['JCQDA', 'CDRA', 'MDSGA', 'GRLS', 'CDS']
    for i in range(len(algorithms)):
        cur_algorithm_delay = [algorithms[i]]
        for j in range(len(delays)):
            cur_algorithm_delay.append(delays[j][i])
        result.append(cur_algorithm_delay)
    util.list_2_excel(result, 'result.xlsx')
