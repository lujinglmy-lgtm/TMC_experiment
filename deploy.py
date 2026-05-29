import copy
import math
import util
import networkx as nx
from entity import Server, Microservice
from route import *
import copy
import random


def deployable_count(server: Server, micro: Microservice):
    max_by_cpu = server.remainder_core
    max_by_gpu = math.floor(server.remainder_gpu / micro.micro_gpu) if micro.micro_gpu else max_by_cpu
    max_by_comp = math.floor(server.remainder_comp / micro.micro_comp) if micro.micro_comp else max_by_cpu
    return min(max_by_cpu, max_by_gpu, max_by_comp)


def allocate_instances(server: Server, micro: Microservice, count):
    server.remainder_core -= count
    server.remainder_gpu -= count * micro.micro_gpu
    server.remainder_comp -= count * micro.micro_comp
    server.deployment[micro.micro_type] += count


def get_feasible_server_index(server_list: list[Server], micro: Microservice, prefer_min_core=False):
    candidates = [
        (i, server) for i, server in enumerate(server_list)
        if deployable_count(server, micro) > 0
    ]
    if not candidates:
        return -1
    key = lambda item: item[1].remainder_core
    return min(candidates, key=key)[0] if prefer_min_core else max(candidates, key=key)[0]


def JCQDA_deploy(micros_list: list[Microservice], server_list: list[Server]):
    """
    集中部署，考虑 CPU 核心数和 GPU 显存双重约束
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    """
    # 先按实例数降序，优先部署“大实例”服务
    micros_list.sort(key=lambda x: x.instance_num, reverse=True)

    for micro in micros_list:
        # 微服务种类
        micro_type = micro.micro_type
        # 部署数量
        deploy_num = micro.instance_num
        while deploy_num > 0:
            # 选出当前对该微服务亲和度最高的服务器
            server = get_max_affinity_server(micro, server_list)

            # 本次在该服务器部署的实例数
            count = min(deploy_num, deployable_count(server, micro))
            if count <= 0:
                raise ValueError(f"No feasible server for microservice {micro_type}")

            # 扣减资源
            allocate_instances(server, micro, count)
            # 更新部署数量
            deploy_num -= count


def get_max_affinity_server(micro: Microservice, server_list: list[Server]):
    # 先获取剩余核心数不为0的服务器
    avail_server = []
    for server in server_list:
        if server.remainder_core != 0:
            avail_server.append(server)
    # 计算每个可用服务器的亲合度
    affinity_list = []
    for server in avail_server:
        affinity = 0
        # 首先计算剩余核心的亲合度（更严谨一点的应该计算可部署数量的亲合度）
        # affinity += 0.4 * server.remainder_core
        deploy_num = deployable_count(server, micro)
        # 如果可部署数量为0，则将亲合度置为0
        if deploy_num == 0:
            affinity_list.append(0)
            continue
        # 部署数量亲合度
        affinity += 0.4 * deploy_num

        # 然后计算前驱后继微服务的亲合度
        # pre_suc_list = micro.pre_suc
        # for m in pre_suc_list:
        #     affinity += 0.6 * server.deployment[m]
        affinity_list.append(affinity)
    index = affinity_list.index(max(affinity_list))
    return avail_server[index]


def CDS_deploy(micros_list: list[Microservice], server_list: list[Server], request_flows, request_flows_lamda):
    """
    链式部署
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的强度
    :return:
    """
    micro_instance_num = [micro.instance_num for micro in micros_list]
    print(sum(micro_instance_num))
    # 获取排序后的索引
    index_list = get_order_index(request_flows_lamda)
    # 完备性部署
    for index in index_list:
        # 获取要部署的请求流
        flow = request_flows[index]
        flow_gpu_req = sum(micros_list[m].micro_gpu for m in flow)
        flow_comp_req = sum(micros_list[m].micro_comp for m in flow)
        # 获取当前请求流的最大部署数量
        max_num = get_max_deploy_num(flow, micros_list)
        if max_num == 0:
            continue
        while max_num != 0:
            server_candidates = [
                (i, server) for i, server in enumerate(server_list)
                if server.remainder_core >= len(flow)
                and server.remainder_gpu >= flow_gpu_req
                and server.remainder_comp >= flow_comp_req
            ]
            if not server_candidates:
                break
            server_index = max(server_candidates, key=lambda item: item[1].remainder_core)[0]
            server = server_list[server_index]
            re_core = server.remainder_core
            # 如果最大剩余核心不能部署一条链则退出循环
            if re_core < len(flow):
                break
            # 获取服务器可以部署的链数
            deploy_num = math.floor(server.remainder_core / len(flow))
            if flow_gpu_req:
                deploy_num = min(deploy_num, math.floor(server.remainder_gpu / flow_gpu_req))
            if flow_comp_req:
                deploy_num = min(deploy_num, math.floor(server.remainder_comp / flow_comp_req))
            # 如果可部署数大于最大部署数
            if deploy_num >= max_num:
                deploy_num = max_num
            # 更新服务器的剩余核心数量
            server.remainder_core = re_core - deploy_num * len(flow)
            server.remainder_gpu -= deploy_num * flow_gpu_req
            server.remainder_comp -= deploy_num * flow_comp_req
            # 更新服务器和微服务
            for m in flow:
                # 首先更新每个微服务的实例数
                micros_list[m].instance_num = micros_list[m].instance_num - deploy_num
                # 更新服务器上部署列表
                server.deployment[m] += deploy_num
            # 更新 max_num
            max_num = max_num - deploy_num
    # 集中部署
    JCQDA_deploy(micros_list, server_list)
    # 将微服务列表恢复至原来的顺序
    micros_list.sort(key=lambda x: x.micro_type)
    # 恢复每个微服务的实例数
    for i in range(len(micros_list)):
        micros_list[i].instance_num = micro_instance_num[i]


def get_order_index(request_flows_lamda):
    """
    获得排序后的索引
    :param request_flows_lamda:
    :return: 排序后的索引
    """
    # # 临时存储+降序排序
    # temp = copy.copy(request_flows_lamda)
    # temp.sort(reverse=True)
    # index_list = []
    # # 获取排序后的索引
    # for i in range(len(request_flows_lamda)):
    #     index = request_flows_lamda.index(temp[i])
    #     index_list.append(index)
    # return index_list
    return sorted(range(len(request_flows_lamda)), key=lambda i: request_flows_lamda[i], reverse=True)


def get_max_deploy_num(flow, micros_list: list[Microservice]):
    """
    计算当前请求流的最大部署数量
    :param flow: 请求流
    :param micros_list: 微服务列表
    :return: 最小部署数量
    """
    max_num = float('inf')
    for m in flow:
        if int(micros_list[m].instance_num / flow.count(m)) < max_num:
            max_num = int(micros_list[m].instance_num / flow.count(m))
    return max_num


def get_max_core_server_index(server_list: list[Server]):
    """
    获取剩余核心数最大的服务器索引
    :param server_list: 服务器列表
    :return: 剩余核心数最大的服务器索引
    """
    index = -1
    max_core_num = float('-inf')
    for i in range(len(server_list)):
        if server_list[i].remainder_core > max_core_num:
            max_core_num = server_list[i].remainder_core
            index = i
    return index


def get_min_core_server_index(server_list: list[Server]):
    """
        获取剩余核心数最小的服务器索引
        :param server_list: 服务器列表
        :return: 剩余核心数最小的服务器索引
        """
    index = -1
    min_core_num = float('inf')
    for i in range(len(server_list)):
        remainder_core = server_list[i].remainder_core
        if 0 < remainder_core < min_core_num:
            min_core_num = server_list[i].remainder_core
            index = i
    return index


def GMDA_deploy(micros_list: list[Microservice], server_list: list[Server]):
    """
    胡博论文算法
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :return:
    """
    # 先按实例数降序，优先部署“大实例”服务
    micros_list.sort(key=lambda x: x.instance_num, reverse=True)
    for micro in micros_list:
        # 微服务种类
        micro_type = micro.micro_type
        # 部署数量
        deploy_num = micro.instance_num
        while deploy_num > 0:
            # 选出剩余核心最小的服务器
            min_core_server_index = get_feasible_server_index(server_list, micro, prefer_min_core=True)
            if min_core_server_index == -1:
                raise ValueError(f"No feasible server for microservice {micro_type}")
            server = server_list[min_core_server_index]

            # 本次在该服务器部署的实例数
            count = min(deploy_num, deployable_count(server, micro))
            if count <= 0:
                raise ValueError(f"No feasible server for microservice {micro_type}")

            # 扣减资源
            allocate_instances(server, micro, count)
            # 更新部署数量
            deploy_num -= count


def GRLS_deploy(micros_list: list[Microservice], server_list: list[Server], request_flows, request_flows_lamda):
    """
    随机局部搜索部署
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    """
    server_num = len(server_list)
    micro_num = len(micros_list)
    deploy_matrix = [[0 for _ in range(micro_num)] for _ in range(server_num)]

    topo_sorted = get_topo_order(request_flows)
    for micro_type in topo_sorted:
        micro = micros_list[micro_type]
        deploy_num = micros_list[micro_type].instance_num

        # 筛选并排序服务器（剩余核心升序）
        candidates = sorted(
            [(i, s) for i, s in enumerate(server_list) if deployable_count(s, micro) > 0],
            key=lambda x: x[1].remainder_core
        )

        # 选取足够部署当前微服务的服务器
        selected = []
        total_core = 0
        for i, s in candidates:
            selected.append((i, s))
            total_core += s.remainder_core
            if total_core >= deploy_num:
                break

        # 部署当前微服务
        idx = 0
        while deploy_num > 0:
            if not selected:
                raise ValueError(f"No feasible server for microservice {micro_type}")
            i, s = selected[idx % len(selected)]
            if deployable_count(s, micro) > 0:
                s.remainder_core -= 1
                s.remainder_gpu -= micro.micro_gpu
                s.remainder_comp -= micro.micro_comp
                deploy_matrix[i][micro_type] += 1
                deploy_num -= 1
            idx += 1
    # 随机局部搜索
    deploy_matrix = random_local_search(deploy_matrix, micros_list, server_list, request_flows, request_flows_lamda,
                                        1000)
    # 首先根据部署矩阵修改服务器的部署情况
    for i in range(len(server_list)):
        for j in range(len(server_list[i].deployment)):
            server_list[i].deployment[j] = deploy_matrix[i][j]


def get_topo_order(requests):
    """
    对请求调用图进行拓扑排序
    :param requests:
    :return: 排序后的微服务编号
    """
    graph = nx.DiGraph()
    for chain in requests:
        for i in range(len(chain) - 1):
            if chain[i] != chain[i + 1]:
                graph.add_edge(chain[i], chain[i + 1])
    topo_sorted = list(nx.topological_sort(graph))
    return topo_sorted


def compute_e2e_delay(deploy_matrix, micros_list, server_list, request_flows, request_flows_lamda):
    """
    计算当前部署方案的时延
    :param deploy_matrix: 部署矩阵
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :param request_flows: 请求流
    :param request_flows_lamda: 请求流的到达率
    :return: 所有请求的平均端到端时延
    """
    # 首先根据部署矩阵修改服务器的部署情况
    for i in range(len(server_list)):
        for j in range(len(server_list[i].deployment)):
            server_list[i].deployment[j] = deploy_matrix[i][j]
    # 请求路由
    micro_avg_mmc_delay = calculate_server_lamda(request_flows, request_flows_lamda, micros_list, server_list)
    # 计算每个请求流的时延
    flows_delay = calculate_system_delay(request_flows, server_list, micros_list, micro_avg_mmc_delay)
    # 计算所有请求的平均端到端时延
    sum_e2e_delay = 0
    for i in range(len(flows_delay)):
        sum_e2e_delay += flows_delay[i] * request_flows_lamda[i]
    avg_e2e_delay = sum_e2e_delay / sum(request_flows_lamda)
    # 清空服务器状态
    for server in server_list:
        for i in range(len(server.deployment)):
            server.deployment[i] = 0
            server.micros_lam[i] = 0
    # 返回当前部署方案的端到端时延
    return avg_e2e_delay


def random_local_search(deploy_matrix, micros_list: list[Microservice], server_list: list[Server], request_flows,
                        request_flows_lamda, iterations: int = 10000):
    """
    随机局部搜索部署优化
    :param deploy_matrix: 当前部署矩阵，shape = [server_num][micro_num]
    :param micros_list: 微服务列表
    :param server_list: 服务器对象列表（属性 remainder_core, remainder_gpu）
    :param request_flows: 请求流拓扑（未在此函数中使用，仅备 future extension）
    :param request_flows_lamda: 请求流到达率（同上）
    :param iterations: 搜索次数
    :return: 优化后的部署矩阵
    """
    best_latency = compute_e2e_delay(deploy_matrix, micros_list, server_list, request_flows, request_flows_lamda)

    server_num = len(server_list)
    micro_num = len(micros_list)

    for iteration in range(iterations):
        # 1. 选目标服务器
        target_servers = [i for i, s in enumerate(server_list) if s.remainder_core > 0]
        # 2. 选源服务器
        source_servers = [i for i in range(server_num) if i not in target_servers]
        if not target_servers or not source_servers:
            # 无法继续迁移
            break

        dst = random.choice(target_servers)
        src = random.choice(source_servers)

        # 3. 从 src 上随机选一个已有的实例类型
        deployed = [j for j in range(micro_num) if deploy_matrix[src][j] > 0]
        if not deployed:
            continue
        micro_type = random.choice(deployed)
        micro = micros_list[micro_type]

        # 4. 检查 dst 是否满足资源要求
        if deployable_count(server_list[dst], micro) <= 0:
            continue

        # 5. 执行迁移：修改 deploy_matrix 和 server_list
        deploy_matrix[src][micro_type] -= 1
        server_list[src].remainder_core += 1
        server_list[src].remainder_gpu += micro.micro_gpu
        server_list[src].remainder_comp += micro.micro_comp

        deploy_matrix[dst][micro_type] += 1
        server_list[dst].remainder_core -= 1
        server_list[dst].remainder_gpu -= micro.micro_gpu
        server_list[dst].remainder_comp -= micro.micro_comp

        # 6. 评估新方案
        new_latency = compute_e2e_delay(deploy_matrix, micros_list, server_list, request_flows, request_flows_lamda)
        if new_latency < best_latency:
            best_latency = new_latency
            print(f'第{iteration+1}代进行了优化，端到端时延为：{best_latency}')
            # 保留这次改动
        else:
            # 回滚
            deploy_matrix[src][micro_type] += 1
            server_list[src].remainder_core -= 1
            server_list[src].remainder_gpu -= micro.micro_gpu
            server_list[src].remainder_comp -= micro.micro_comp

            deploy_matrix[dst][micro_type] -= 1
            server_list[dst].remainder_core += 1
            server_list[dst].remainder_gpu += micro.micro_gpu
            server_list[dst].remainder_comp += micro.micro_comp

    return deploy_matrix


def CDRA_deploy(micros_list: list[Microservice], server_list: list[Server], request_flows, request_flows_lamda):
    """
    CDRA算法 郭志勇学长
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :param request_flows: 请求
    :param request_flows_lamda: 每种请求的到达率
    """
    # 首先记录每个微服务的实例数
    micro_instance_num = [micro.instance_num for micro in micros_list]
    # 获取排序后的索引
    index_list = get_order_index(request_flows_lamda)
    # 按流部署
    for index in index_list:
        # 获取要部署的请求流
        flow = request_flows[index]
        for m in flow:
            # 微服务种类
            micro_type = m
            micro = micros_list[micro_type]
            # 部署数量
            deploy_num = math.floor(request_flows_lamda[index] / micros_list[micro_type].micro_mu)
            while deploy_num > 0:
                # 获取剩余核心最大的服务器
                server_index = get_feasible_server_index(server_list, micro)
                if server_index == -1:
                    raise ValueError(f"No feasible server for microservice {micro_type}")
                server = server_list[server_index]

                # 本次在该服务器部署的实例数
                count = min(deploy_num, deployable_count(server, micro))
                if count <= 0:
                    raise ValueError(f"No feasible server for microservice {micro_type}")

                # 扣减资源
                allocate_instances(server, micro, count)
                # 更新部署数量
                deploy_num -= count
                # 更新微服务的剩余实例数
                micros_list[micro_type].instance_num -= count
    JCQDA_deploy(micros_list, server_list)
    # 将微服务列表恢复至原来的顺序
    micros_list.sort(key=lambda x: x.micro_type)
    # 恢复每个微服务的实例数
    for i in range(len(micros_list)):
        micros_list[i].instance_num = micro_instance_num[i]











