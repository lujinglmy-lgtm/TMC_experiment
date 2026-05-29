# 实体类

# 服务器类
class Server:
    def __init__(self, sum_core, sum_gpu, deployment, sum_comp):
        # 服务器的cpu总核心数
        self.sum_core = sum_core
        # 服务器的剩余cpu核心数量
        self.remainder_core = sum_core
        # 总显存
        self.sum_gpu = sum_gpu
        # 剩余显存
        self.remainder_gpu = sum_gpu
        self.sum_comp = sum_comp
        self.remainder_comp = sum_comp
        # 部署情况 每种微服务部署的数量
        self.deployment = deployment
        # 每种微服务的请求到达率（这是部署完成后按照概率路由计算出来的到达率）
        self.micros_lam = [0 for i in range(len(deployment))]


# 微服务类
class Microservice:
    def __init__(self, micro_type, pre_suc, micro_mu, micro_gpu, micro_comp=0):
        # 微服务的种类
        self.micro_type = micro_type
        # 当前微服务的前驱微服务和后继微服务集
        self.pre_suc = pre_suc
        # 每个核心对微服务的处理能力
        self.micro_mu = micro_mu
        # 每个微服务为显存的需求
        self.micro_gpu = micro_gpu
        self.micro_comp = micro_comp
        # 微服务所需要的实例数
        self.instance_num = 0
        # 微服务的总到达率
        self.sum_lamda = 0


# 路径类
class Path:
    def __init__(self, path, probability):
        # 路径经过的服务器索引列表
        self.path = path
        # 该路径的概率
        self.probability = probability


# 路由表类
class NextHop:
    def __init__(self, server_index_list, probability_list):
        # 下一跳的服务器索引列表
        self.server_index_list = server_index_list
        # 下一跳的概率列表
        self.probability_list = probability_list


# 输入数据和结果类
class InputData:
    def __init__(self, rank_combination, micro_mu, micros_gpu, std_performance, micros_comp=None):
        # 架构组合
        self.rank_combination = rank_combination
        # 微服务的服务速率
        self.micro_mu = micro_mu
        # 微服务的显存需求
        self.micros_gpu = micros_gpu
        self.micros_comp = micros_comp if micros_comp is not None else [0 for _ in micros_gpu]
        # 组合表现
        self.std_performance = std_performance


# 模型类
class Model:
    def __init__(self, rank, gstc_value, model_params, inference_time, performance, std_performance, model_flops=0):
        # 模型rank
        self.rank = rank
        # 模型评分
        self.gstc_value = gstc_value
        # 模型参数
        self.model_params = model_params
        self.model_flops = model_flops
        # 推理速度
        self.inference_time = inference_time
        # 模型表现
        self.performance = performance
        # 标准化后的模型表现
        self.std_performance = std_performance

