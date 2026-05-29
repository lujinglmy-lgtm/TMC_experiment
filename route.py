import math
from initialize import calculate_micros_lamda_instance
from entity import Server, NextHop, Path, Microservice


def calculate_server_lamda(request_flows, request_flows_lamda, micros_list: list[Microservice], server_list):
    """
    计算服务器上每个微服务的请求到达速率
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达速率
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :return:
    """
    # 获得每个微服务总的到达率和所需要的实例
    micros_lamda = [micro.sum_lamda for micro in micros_list]
    micro_instance_num = [micro.instance_num for micro in micros_list]
    # 计算服务器上每种微服务的请求到达速率
    for i in range(len(micros_list)):
        for server in server_list:
            server.micros_lam[i] += (server.deployment[i] / micro_instance_num[i]) * micros_lamda[i]
    # 计算每种微服务在系统中的平均排队和处理时延
    micro_avg_mmc_delay = []
    for i in range(len(micros_list)):
        avg_delay = 0
        for server in server_list:
            lam = server.micros_lam[i]
            mu = micros_list[i].micro_mu
            c = server.deployment[i]
            if c != 0:
                result = mmc_delay(lam, mu, c)
                avg_delay += result['w'] * (server.deployment[i] / micro_instance_num[i])
        micro_avg_mmc_delay.append(avg_delay)
    return micro_avg_mmc_delay




def get_one_request_routes(flow, server_list: list[Server]):
    all_hop = []
    for m in flow:
        # 保存部署了当前微服务实例的服务器索引
        m_server_list = []
        for i in range(len(server_list)):
            # 如果该服务器部署了当前微服务的实例
            if server_list[i].deployment[m] != 0:
                m_server_list.append(i)
        # 当前微服务往各个服务器上转发的概率
        sum_instance = 0
        for index in m_server_list:
            sum_instance += server_list[index].deployment[m]

        probability = []
        for index in m_server_list:
            pro = server_list[index].deployment[m] / sum_instance
            probability.append(pro)
        one_hop = NextHop(m_server_list, probability)
        all_hop.append(one_hop)
    all_path = compute_paths(all_hop)
    return all_path


def compute_paths(all_hop):
    """
    根据每一跳的服务器索引和相应概率计算所有的请求路径
    :param all_hop: 每一跳的信息
    :return: 所有的请求路径及概率
    """
    results = []

    def dfs(index, current_path, current_prob):
        if index == len(all_hop):
            results.append(Path(current_path.copy(), current_prob))
            return

        hop = all_hop[index]
        for server, prob in zip(hop.server_index_list, hop.probability_list):
            current_path.append(server)
            dfs(index + 1, current_path, current_prob * prob)
            current_path.pop()

    dfs(0, [], 1.0)
    return results


def calculate_one_request_delay(flow, server_list: list[Server], micros_list: list[Microservice]):
    """
    计算一条请求流的时延
    :param flow: 一条请求流
    :param server_list: 服务器列表
    :param micros_list: 微服务列表
    :return: 一条请求流的时延
    """
    # 首先求出当前请求流的所有路由路径以及概率
    all_path: list[Path] = get_one_request_routes(flow, server_list)
    sum_delay = 0
    # 计算每条路径的时延（处理+排队+通信）
    for one_path in all_path:
        server_index_list = one_path.path
        probability = one_path.probability
        delay = 0
        # 计算通信时延
        for i in range(len(server_index_list) - 1):
            if server_index_list[i] != server_index_list[i + 1]:
                delay += 0.01
        # 计算处理和排队时延
        for i in range(len(flow)):
            lam = server_list[one_path.path[i]].micros_lam[flow[i]]
            mu = micros_list[flow[i]].micro_mu
            c = server_list[one_path.path[i]].deployment[flow[i]]
            result = mmc_delay(lam, mu, c)
            delay += result['w']
        sum_delay += delay * probability
    return sum_delay


def mmc_delay(lam, mu, c):
    """
    计算m/m/c 排队系统的关键指标
    :param lam: 到达率 λ（请求/时间单位）
    :param mu: 服务率 μ（服务/时间单位）
    :param c: 服务台数量 c
    :return: dict: 包含以下键值对：
        - "rho": 系统利用率 ρ
        - "p0" : 系统空闲概率 p0
        - "lq" : 平均队列长度 lq
        - "wq" : 平均等待时间 wq
        - "ws" : 平均服务时间 ws
        - "w"  : 系统总时延 w
    """
    # 系统利用率 ρ
    rho = lam / (c * mu)
    if rho >= 1:
        print(lam, mu, c)
        print(f"系统不稳定 (ρ={rho:.3f} ≥ 1)。请调整参数。")
        raise ValueError(f"系统不稳定 (ρ={rho:.3f} ≥ 1)。请调整参数。")

    # 计算 p0
    sum_terms = sum((lam / mu) ** n / math.factorial(n) for n in range(c))
    last_term = ((lam / mu) ** c / math.factorial(c)) * (1 / (1 - rho))
    p0 = 1.0 / (sum_terms + last_term)

    # 计算 lq
    numerator = (lam / mu) ** c * rho
    denominator = math.factorial(c) * (1 - rho) ** 2
    lq = numerator / denominator * p0


    # 平均等待时间 Wq
    wq = lq / lam
    # 平均服务时间 Ws
    ws = 1.0 / mu
    # 系统总时延 W
    w = wq + ws

    return {"rho": rho, "p0": p0, "lq": lq, "wq": wq, "ws": ws, "w": w}


def calculate_system_delay(request_flows, server_list: list[Server], micros_list: list[Microservice],
                           micro_avg_mmc_delay):
    """
    计算系统的时延
    :param request_flows: 所有请求流
    :param server_list: 服务器列表
    :param micros_list: 微服务列表
    :param micro_avg_mmc_delay: 每种微服务在系统中的平均mmc时间
    :return: 系统时延
    """
    # 首先计算每个微服务的总实例数
    micro_instance_num = []
    for i in range(len(micros_list)):
        num = 0
        for server in server_list:
            num += server.deployment[i]
        micro_instance_num.append(num)



    flows_delay_list = []
    for flow in request_flows:
        # delay = calculate_one_request_delay(flow, server_list, micros_list)
        # 先计算通信时延
        flow_delay = calculate_com_delay(flow, server_list, micro_instance_num)
        for micro in flow:
            flow_delay += micro_avg_mmc_delay[micro]
        flows_delay_list.append(flow_delay)
    return flows_delay_list


def calculate_one_flow_mmc_delay():
    pass


def calculate_com_delay(flow, server_list: list[Server], micro_instance_num):
    """
    计算一条请求流的通信时延
    :param flow: 一条请求
    :param server_list: 服务器列表
    :param micro_instance_num: 每种微服务的实例数
    :return: 请求流的通信时延
    """
    com_delay = 0
    for i in range(len(flow) - 1):
        # 当前微服务可以享受到同服务器传输的概率
        p = 0
        cur_micro = flow[i]
        suc_micro = flow[i+1]
        if cur_micro == suc_micro:
            continue
        for server in server_list:
            # 获取当前微服务和当前微服务的后继微服务在当前服务器上的数量
            cur_micro_num = server.deployment[cur_micro]
            suc_micro_num = server.deployment[suc_micro]
            # 如果二者都不为0计算享受到同服务器传输的概率
            if cur_micro_num != 0 and suc_micro_num != 0:
                p1 = (cur_micro_num * 1.0) / micro_instance_num[cur_micro]
                p2 = (suc_micro_num * 1.0) / micro_instance_num[suc_micro]
                p += p1 * p2
        # 0.05是简化的服务器之间的通信固定开销
        com_delay += (1 - p) * 0.05
    return com_delay


