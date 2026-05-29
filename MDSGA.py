import random
import copy
from entity import *
from route import *
import math


# —— 参数配置 ——#
POP_SIZE = 20             # 种群规模
MAX_GEN = 30             # 最大迭代代数
CROSS_PROB = 0.5         # 交叉概率
MUTATION_PROB = 0.1      # 变异概率
DISASTER_GEN = 100         # 隔多少代做一次灾变
W_DELAY = 1.0            # 时延权重


def server_usage(deploy_row, micros_list):
    used_core = sum(deploy_row)
    used_gpu = sum(deploy_row[j] * micros_list[j].micro_gpu for j in range(len(micros_list)))
    used_comp = sum(deploy_row[j] * micros_list[j].micro_comp for j in range(len(micros_list)))
    return used_core, used_gpu, used_comp


def can_add_instance(deploy_row, server, micro, micros_list):
    used_core, used_gpu, used_comp = server_usage(deploy_row, micros_list)
    return (
        used_core < server.sum_core
        and used_gpu + micro.micro_gpu <= server.sum_gpu
        and used_comp + micro.micro_comp <= server.sum_comp
    )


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


# 个体类
class Individual:
    def __init__(self, deploy):
        self.deploy = deploy  # [server_num][micro_num]
        self.fitness = None
        self.delay = None


def init_population(micros_list: list[Microservice], server_list: list[Server]):
    server_num = len(server_list)
    micro_num = len(micros_list)
    pop = []
    for _ in range(POP_SIZE):
        # 随机构造部署，保证每种微服务至少一个实例，初始化全0部署矩阵
        deploy = [[0] * micro_num for _ in range(server_num)]
        for j in range(micro_num):
            rem = micros_list[j].instance_num
            # 随机分配剩余实例
            while rem > 0:
                candidates = [i for i in range(server_num)
                              if can_add_instance(deploy[i], server_list[i], micros_list[j], micros_list)]
                if not candidates:
                    raise ValueError(f"No feasible server for microservice {j}")
                i = random.choice(candidates)
                deploy[i][j] += 1
                rem -= 1
        pop.append(Individual(deploy))
    return pop


def select(pop):
    new = []
    for _ in range(POP_SIZE):
        a, b = random.sample(pop, 2)
        new.append(copy.deepcopy(a if a.fitness > b.fitness else b))
    return new


def crossover(p1, p2, micros_list: list[Microservice], server_list: list[Server]):
    """
    交叉操作
    :param p1: 个体1
    :param p2: 个体2
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :return:
    """
    server_num = len(server_list)
    d1 = [row[:] for row in p1.deploy]
    d2 = [row[:] for row in p2.deploy]
    if random.random() < CROSS_PROB:
        x1, x2 = sorted(random.sample(range(server_num), 2))
        for i in range(x1, x2):
            d1[i], d2[i] = d2[i], d1[i]
    # 修正两代，使每个微服务全局实例数不变
    repair(d1, micros_list, server_list)
    repair(d2, micros_list, server_list)
    return Individual(d1), Individual(d2)


def repair(deploy, micros_list: list[Microservice], server_list: list[Server]):
    """
    修正交叉后的部署矩阵
    :param deploy: 部署矩阵
    :param micros_list: 微服务列表
    :param server_list: 服务器列表
    :return:
    """
    server_num, micro_num = len(deploy), len(deploy[0])
    # 对每个微服务 j 修正
    for j in range(micro_num):
        desired = micros_list[j].instance_num
        # 计算当前总数
        total = sum(deploy[i][j] for i in range(server_num))
        diff = desired - total
        # 如果 current < desired，需要 +diff
        if diff > 0:
            # 分 diff 次，每次在有剩余 core 的服务器随机 +1
            for _ in range(diff):
                # 找出还有空间的服务器
                cand = [i for i in range(server_num)
                        if can_add_instance(deploy[i], server_list[i], micros_list[j], micros_list)]
                if not cand:
                    break  # 没有空间就退出
                i = random.choice(cand)
                deploy[i][j] += 1
        # 如果 current > desired，需要 -(-diff)
        elif diff < 0:
            # 分 -diff 次，每次在有该服务实例的服务器随机 -1
            for _ in range(-diff):
                cand = [i for i in range(server_num) if deploy[i][j] > 0]
                if not cand:
                    break
                i = random.choice(cand)
                deploy[i][j] -= 1


def mutate(ind, server_list, micros_list):
    # 先计算每台服务器已用核心数，用于检查资源约束
    server_num = len(server_list)
    micro_num = len(ind.deploy[0])
    for j in range(micro_num):
        if random.random() < MUTATION_PROB:
            # 找到可以“减1”的服务器：deploy[i][j] > 0
            dec_candidates = [i for i in range(server_num) if ind.deploy[i][j] > 0]
            # 找到可以“加1”的服务器：used_core[i] < server_list[i].sum_core
            inc_candidates = [i for i in range(server_num)
                              if can_add_instance(ind.deploy[i], server_list[i], micros_list[j], micros_list)]
            # 只有两者都有候选，才能变异
            if not dec_candidates or not inc_candidates:
                continue
            # 随机挑一台来减、一台来加
            i_dec = random.choice(dec_candidates)
            i_inc = random.choice(inc_candidates)
            # 如果恰好选到同一台，则跳过
            if i_dec == i_inc:
                continue
            # 执行“借1”操作
            ind.deploy[i_dec][j] -= 1
            ind.deploy[i_inc][j] += 1


def disaster(pop, micros_list, server_list):
    pop.sort(key=lambda x: x.fitness, reverse=True)
    best = copy.deepcopy(pop[0])
    new = [best]
    pop = init_population(micros_list, server_list)
    i = 0
    while len(new) < POP_SIZE:
        new.append(pop[i])
        i += 1
    return new


def MDSGA_deploy(micros_list: list[Microservice], server_list: list[Server], request_flows, request_flows_lamda):
    # 初始化种群
    print('开始初始化种群')
    pop: list[Individual] = init_population(micros_list, server_list)
    print('种群初始化完毕')
    # 计算每个个体的适应度
    for individual in pop:
        individual.delay = compute_e2e_delay(individual.deploy, micros_list, server_list, request_flows,
                                             request_flows_lamda)
        individual.fitness = -individual.delay
    print('初始种群适应度计算完毕')


    for gen in range(1, MAX_GEN+1):
        print(f'开始进行第{gen}轮迭代')
        # 根据原来种群产生一个新的种群
        pop = select(pop)
        nxt = []
        for i in range(0, POP_SIZE, 2):
            # 两个个体交叉
            c1, c2 = crossover(pop[i], pop[i+1], micros_list, server_list)
            # 变异
            mutate(c1, server_list, micros_list)
            mutate(c2, server_list, micros_list)
            nxt += [c1, c2]
        pop = nxt
        # 计算每个新个体的适应度
        for individual in pop:
            individual.delay = compute_e2e_delay(individual.deploy, micros_list, server_list, request_flows,
                                                 request_flows_lamda)
            individual.fitness = -individual.delay
        best = max(pop, key=lambda x: x.fitness)
        print(f'本代最优部署方案所有请求的平均端到端时延为：{best.delay}')
        if gen % DISASTER_GEN == 0:
            pop = disaster(pop, micros_list, server_list)

    best = max(pop, key=lambda x: x.fitness)
    # 将部署情况更新到服务器
    for i in range(len(server_list)):
        for j in range(len(server_list[i].deployment)):
            server_list[i].deployment[j] = best.deploy[i][j]
