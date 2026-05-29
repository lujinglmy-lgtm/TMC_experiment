import os
import random

import pandas as pd

import get_input
import util
from deploy import CDRA_deploy, CDS_deploy, GRLS_deploy
from initialize import calculate_server_num_new2, init_microservice, init_server
from MDSGA import MDSGA_deploy
from route import calculate_server_lamda, calculate_system_delay


# 服务器资源配置
server_core_num = 16
server_gpu = 24 * 1024
server_comp = 82.58 * 1000
micro_type = 7

# 实验配置
RANDOM_SEED = 5
RESULT_PATH = 'result/main6_resource_sweep.xlsx'
RUN_ALGORITHMS = ['CDRA', 'MDSGA', 'GRLS', 'CDS']
TARGET_TOLERANCE = 0.05

# add_instance_num = [低处理速率微服务额外实例数, 其它微服务额外实例数]
DEFAULT_ADD_START = [100, 50]
DEFAULT_ADD_STEP = [50, 25]
DEFAULT_MAX_ROUNDS = 100

# target_delay 填入前面小中大场景下 LAMRA 的平均时延。
# None 表示不提前停止，跑满 max_rounds。
SCENARIOS = [
    {
        'name': 'small',
        'flow_type_num': 10,
        'flow_length': 4,
        'target_delay': None
    },
    {
        'name': 'medium',
        'flow_type_num': 30,
        'flow_length': 6,
        'target_delay': None
    },
    {
        'name': 'large',
        'flow_type_num': 50,
        'flow_length': 8,
        'target_delay': None
    },
]

DEPLOY_ALGORITHMS = {
    'CDRA': CDRA_deploy,
    'MDSGA': MDSGA_deploy,
    'GRLS': GRLS_deploy,
    'CDS': CDS_deploy,
}


def random_generate_inputs(flow_type_num, avg_flow_length):
    """
    随机生成请求流和请求流到达率。
    """
    micro_list = [i for i in range(micro_type)]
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
            return request_flows, request_flows_lamda


def build_base_case(scenario, scenario_index):
    """
    为一个场景生成固定输入，保证同一场景内不同算法和不同实例数量可公平对比。
    """
    random.seed(RANDOM_SEED + scenario_index)
    input_data = get_input.get_random_data(fileter=True)
    request_flows, request_flows_lamda = random_generate_inputs(
        scenario['flow_type_num'],
        scenario['flow_length'],
    )
    return input_data, request_flows, request_flows_lamda


def calculate_avg_delay(request_flows, request_flows_lamda, micros_list, server_list):
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    sum_response_delay = 0
    for i in range(len(flows_delay)):
        sum_response_delay += flows_delay[i] * request_flows_lamda[i]
    return sum_response_delay / sum(request_flows_lamda)


def run_once(input_data, request_flows, request_flows_lamda, algorithm_name, add_instance_num):
    """
    在固定输入上，用指定额外实例数运行一次部署算法。
    """
    micros_list = init_microservice(
        request_flows,
        input_data.micro_mu,
        input_data.micros_gpu,
        input_data.micros_comp,
    )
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

    deploy_func = DEPLOY_ALGORITHMS[algorithm_name]
    deploy_func(micros_list, server_list, request_flows, request_flows_lamda)
    micros_list.sort(key=lambda micro: micro.micro_type)

    avg_delay = calculate_avg_delay(request_flows, request_flows_lamda, micros_list, server_list)
    result = util.show_result(input_data, micros_list, avg_delay, server_num)
    result['server_num'] = server_num
    result['total_instance_num'] = sum(micro.instance_num for micro in micros_list)
    return result


def target_reached(avg_delay, target_delay):
    if target_delay is None:
        return False
    return avg_delay <= target_delay * (1 + TARGET_TOLERANCE)


def run_sweep():
    """
    在小中大场景下逐步增加实例数量，记录对比算法的时延和资源消耗。
    """
    records = []
    for scenario_index, scenario in enumerate(SCENARIOS):
        input_data, request_flows, request_flows_lamda = build_base_case(scenario, scenario_index)

        for algorithm_index, algorithm_name in enumerate(RUN_ALGORITHMS):
            add_instance_num = list(scenario.get('add_start', DEFAULT_ADD_START))
            add_step = scenario.get('add_step', DEFAULT_ADD_STEP)
            max_rounds = scenario.get('max_rounds', DEFAULT_MAX_ROUNDS)

            for round_index in range(max_rounds):
                random.seed(RANDOM_SEED + scenario_index * 100000 + algorithm_index * 1000 + round_index)
                print(
                    f"{scenario['name']} - {algorithm_name} - "
                    f"第 {round_index + 1} 轮，额外实例数 {add_instance_num}"
                )

                try:
                    result = run_once(
                        input_data,
                        request_flows,
                        request_flows_lamda,
                        algorithm_name,
                        add_instance_num,
                    )
                    error = None
                    reached = target_reached(result['avg_delay'], scenario['target_delay'])
                except ValueError as exc:
                    result = {
                        'avg_delay': None,
                        'service_quality': None,
                        'sum_gpu': None,
                        'sum_comp': None,
                        'server_num': None,
                        'total_instance_num': None,
                    }
                    error = str(exc)
                    reached = False

                records.append({
                    'scenario': scenario['name'],
                    'algorithm': algorithm_name,
                    'round': round_index + 1,
                    'flow_type_num': scenario['flow_type_num'],
                    'flow_length': scenario['flow_length'],
                    'add_instance_low_mu': add_instance_num[0],
                    'add_instance_high_mu': add_instance_num[1],
                    'target_delay': scenario['target_delay'],
                    'target_tolerance': TARGET_TOLERANCE,
                    'reached_target': reached,
                    'error': error,
                    'avg_delay': result['avg_delay'],
                    'service_quality': result['service_quality'],
                    'gpu_consumption_gb': result['sum_gpu'],
                    'comp_consumption_gflops': result['sum_comp'],
                    'server_num': result['server_num'],
                    'total_instance_num': result['total_instance_num'],
                })

                if reached:
                    break

                add_instance_num[0] += add_step[0]
                add_instance_num[1] += add_step[1]
    return records


def save_result(records):
    os.makedirs(os.path.dirname(RESULT_PATH), exist_ok=True)
    pd.DataFrame(records).to_excel(RESULT_PATH, index=False)


if __name__ == '__main__':
    save_result(run_sweep())
