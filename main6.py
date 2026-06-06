import random
import os
import json

import get_input
import pandas as pd
import util
from deploy import CDRA_deploy, CDS_deploy, GRLS_deploy
from initialize import calculate_server_num_new2, init_microservice, init_server
from MDSGA import MDSGA_deploy
from route import calculate_server_lamda, calculate_system_delay


# 服务器的核心数
server_core_num = 16
# 服务器的显存大小，单位 MB
server_gpu = 24 * 1024
# 服务器支持的浮点运算量，单位 GFLOPS
server_comp = 82.58 * 1000
# 微服务的种类数
micro_type = 7
# 每个微服务表现的底线
min_performance = [92, 85, 0, 97, 94, 0.57, 0.5]

RESULT_COLUMNS = ['algorithm', 'add_instance_num', 'avg_delay', 'cost_gpu_gb', 'cost_comp_gflops']
CONFIG_PATH = 'main6_experiments_config.json'
DEFAULT_RANDOM_SEED = 5


def random_generate_inputs(flow_type_num, avg_flow_length):
    """
    随机生成实验数据。
    :param flow_type_num: 请求链种类数
    :param avg_flow_length: 平均请求链长度
    :return: 请求流、请求流到达率、模拟处理速率、模拟显存、模拟计算量
    """
    micro_list = [i for i in range(micro_type)]
    micros_mu = [random.randint(30, 50) for _ in range(micro_type)]
    micros_gpu = [random.randint(500, 1000) for _ in range(micro_type)]
    micros_comp = [random.randint(10, 20) for _ in range(micro_type)]

    while True:
        request_flows = []
        request_flows_lamda = []
        for _ in range(flow_type_num):
            length = random.randint(avg_flow_length - 1, avg_flow_length + 1)
            flow = random.choices(micro_list, weights=[1, 1, 1, 0.1, 1, 1, 1], k=length)
            flow.sort()
            request_flows.append(flow)
            request_flows_lamda.append(random.randint(200, 600))
        covered = {m for flow in request_flows for m in flow}
        if covered == set(micro_list):
            break
    return request_flows, request_flows_lamda, micros_mu, micros_gpu, micros_comp


def init_CDRA(flow_type_num, avg_flow_length, add_instance_num):
    """
    运行 CDRA 算法。
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :param add_instance_num: 实例增加数
    :return: 微服务列表、服务器列表、输入数据、请求流和请求到达率
    """
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)

    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    server_num = calculate_server_num_new2(
        request_flows,
        request_flows_lamda,
        server_core_num,
        server_gpu,
        micros_list,
        add_instance_num,
        server_comp,
    )
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    CDRA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_MDSGA(flow_type_num, avg_flow_length, add_instance_num):
    """
    运行 MDSGA 算法。
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :param add_instance_num: 实例增加数
    :return: 微服务列表、服务器列表、输入数据、请求流和请求到达率
    """
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)

    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    server_num = calculate_server_num_new2(
        request_flows,
        request_flows_lamda,
        server_core_num,
        server_gpu,
        micros_list,
        add_instance_num,
        server_comp,
    )
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    MDSGA_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_GRLS(flow_type_num, avg_flow_length, add_instance_num):
    """
    运行 GRLS 算法。
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :param add_instance_num: 实例增加数
    :return: 微服务列表、服务器列表、输入数据、请求流和请求到达率
    """
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)

    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    server_num = calculate_server_num_new2(
        request_flows,
        request_flows_lamda,
        server_core_num,
        server_gpu,
        micros_list,
        add_instance_num,
        server_comp,
    )
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    GRLS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def init_CDS(flow_type_num, avg_flow_length, add_instance_num):
    """
    运行 CDS 算法。
    :param flow_type_num: 请求种类
    :param avg_flow_length: 平均请求长度
    :param add_instance_num: 实例增加数
    :return: 微服务列表、服务器列表、输入数据、请求流和请求到达率
    """
    input_data = get_input.get_random_data(fileter=True)
    micros_mu = input_data.micro_mu
    micros_gpu = input_data.micros_gpu
    micros_comp = input_data.micros_comp
    request_flows, request_flows_lamda, _, _, _ = random_generate_inputs(flow_type_num, avg_flow_length)

    micros_list = init_microservice(request_flows, micros_mu, micros_gpu, micros_comp)
    server_num = calculate_server_num_new2(
        request_flows,
        request_flows_lamda,
        server_core_num,
        server_gpu,
        micros_list,
        add_instance_num,
        server_comp,
    )
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    CDS_deploy(micros_list, server_list, request_flows, request_flows_lamda)

    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    return micros_list, server_list, input_data, request_flows, request_flows_lamda


def calculate_avg_delay(request_flows, request_flows_lamda, micros_list, server_list):
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for j in range(len(flows_delay)):
        sum_response_delay += flows_delay[j] * request_flows_lamda[j]
    return sum_response_delay / sum(request_flows_lamda)


def reset_microservices(micros_list):
    for micro in micros_list:
        micro.instance_num = 0
        micro.sum_lamda = 0


def redeploy_once(input_data, micros_list, request_flows, request_flows_lamda, add_instance_num, deploy_func):
    reset_microservices(micros_list)
    server_num = calculate_server_num_new2(
        request_flows,
        request_flows_lamda,
        server_core_num,
        server_gpu,
        micros_list,
        add_instance_num,
        server_comp,
    )
    server_list = init_server(server_num, server_core_num, server_gpu, micro_type, server_comp)
    deploy_func(micros_list, server_list, request_flows, request_flows_lamda)

    avg_delay = calculate_avg_delay(request_flows, request_flows_lamda, micros_list, server_list)
    return util.show_result(input_data, micros_list, avg_delay, server_num)


# CDRA 重新部署
def run_CDRA(flow_type_num, avg_flow_length, random_seed, add_instance_num, change_num=24):
    random.seed(random_seed)
    micros_list, _, input_data, request_flows, request_flows_lamda = init_CDRA(
        flow_type_num,
        avg_flow_length,
        add_instance_num,
    )
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)

        result = redeploy_once(
            input_data,
            micros_list,
            request_flows,
            request_flows_lamda,
            add_instance_num,
            CDRA_deploy,
        )
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# MDSGA 重新部署
def run_MDSGA(flow_type_num, avg_flow_length, random_seed, add_instance_num, change_num=24):
    random.seed(random_seed)
    micros_list, _, input_data, request_flows, request_flows_lamda = init_MDSGA(
        flow_type_num,
        avg_flow_length,
        add_instance_num,
    )
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)

        result = redeploy_once(
            input_data,
            micros_list,
            request_flows,
            request_flows_lamda,
            add_instance_num,
            MDSGA_deploy,
        )
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# GRLS 重新部署
def run_GRLS(flow_type_num, avg_flow_length, random_seed, add_instance_num, change_num=24):
    random.seed(random_seed)
    micros_list, _, input_data, request_flows, request_flows_lamda = init_GRLS(
        flow_type_num,
        avg_flow_length,
        add_instance_num,
    )
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)

        result = redeploy_once(
            input_data,
            micros_list,
            request_flows,
            request_flows_lamda,
            add_instance_num,
            GRLS_deploy,
        )
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


# CDS 重新部署
def run_CDS(flow_type_num, avg_flow_length, random_seed, add_instance_num, change_num=24):
    random.seed(random_seed)
    micros_list, _, input_data, request_flows, request_flows_lamda = init_CDS(
        flow_type_num,
        avg_flow_length,
        add_instance_num,
    )
    delay_list = []
    service_quality_list = []
    cost_gpu_list = []
    cost_comp_list = []

    for i in range(change_num):
        random.seed(i + random_seed)
        print(f'第{i + 1}次请求发生变化')
        for j in range(len(request_flows_lamda)):
            request_flows_lamda[j] = random.randint(200, 600)

        result = redeploy_once(
            input_data,
            micros_list,
            request_flows,
            request_flows_lamda,
            add_instance_num,
            CDS_deploy,
        )
        delay_list.append(result['avg_delay'])
        service_quality_list.append(result['service_quality'])
        cost_gpu_list.append(result['sum_gpu'])
        cost_comp_list.append(result['sum_comp'])
    return delay_list, service_quality_list, cost_gpu_list, cost_comp_list


ALGORITHM_RUNNERS = {
    'CDRA': run_CDRA,
    'MDSGA': run_MDSGA,
    'GRLS': run_GRLS,
    'CDS': run_CDS,
}


def save_result(filename, result):
    """
    保存结果。
    :param filename: 文件名
    :param result: 数据
    """
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    df = pd.DataFrame(result, columns=RESULT_COLUMNS)
    df.to_excel(filename, index=False)


def load_experiments_config(config_path=CONFIG_PATH):
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    return config['experiments']


def run_experiment(experiment, random_seed=DEFAULT_RANDOM_SEED):
    algorithm_name = experiment['algorithm']
    scene_name = experiment['scene']
    flow_length = experiment['flow_length']
    flow_type_num = experiment['flow_type_num']
    steps = experiment['steps']
    add_instance_num = list(experiment['add_instance_num'])
    add_instance_step = experiment['add_instance_step']

    if algorithm_name not in ALGORITHM_RUNNERS:
        raise ValueError(f'未知算法：{algorithm_name}')
    if add_instance_step % 2 != 0:
        raise ValueError('add_instance_step 必须是偶数，才能让 add_instance_num[1] 每次增加一半')

    run_algorithm = ALGORITHM_RUNNERS[algorithm_name]
    result = []
    for _ in range(steps):
        add_instance_num[0] += add_instance_step
        add_instance_num[1] += add_instance_step // 2

        delay_list, _, cost_gpu_list, cost_comp_list = run_algorithm(
            flow_type_num,
            flow_length,
            random_seed,
            add_instance_num,
            1,
        )
        result.append([
            algorithm_name,
            add_instance_num[0],
            delay_list[0],
            cost_gpu_list[0],
            cost_comp_list[0],
        ])

    output_file = f"result/{algorithm_name}-{scene_name}.xlsx"
    save_result(output_file, result)
    return output_file


def run_all_experiments(config_path=CONFIG_PATH, random_seed=DEFAULT_RANDOM_SEED):
    output_files = []
    experiments = load_experiments_config(config_path)
    for index, experiment in enumerate(experiments, start=1):
        print(
            f"开始运行第 {index}/{len(experiments)} 组实验："
            f"{experiment['algorithm']}-{experiment['scene']}"
        )
        output_file = run_experiment(experiment, random_seed)
        output_files.append(output_file)
        print(f"实验结果已保存：{output_file}")
    return output_files


# 随机种子相同，固定时延，比较对比算法的资源消耗。
# 小场景：flow_length = 4, flow_type_num = 10
# 中场景：flow_length = 6, flow_type_num = 30
# 大场景：flow_length = 8, flow_type_num = 50
if __name__ == '__main__':
    run_all_experiments()
