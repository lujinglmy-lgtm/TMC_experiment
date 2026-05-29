# 工具类
from entity import *
from openpyxl import load_workbook
import sys
import pandas as pd
import os


def get_value_index(target_list, value):
    """
    找到值在列表中的索引，没有返回-1
    :param target_list: 目标列表
    :param value: 值
    :return: 索引
    """
    index = -1
    for i in range(len(target_list)):
        if target_list[i] == value:
            index = i
            break
    return index


def show_deploy_mat(server_list: list[Server]):
    """
    打印部署矩阵
    :param server_list: 服务器列表
    :return:
    """
    for server in server_list:
        print(server.deployment)
        print(server.micros_lam)


def show_result(input_data: InputData, micros_list: list[Microservice], avg_delay, server_num):
    print(f'当前部署方案架构rank组合：{input_data.rank_combination}')
    print(f'当前部署方案所需服务器数量：{server_num}')
    print(f'当前部署方案平均响应时延：{avg_delay}')
    sum_service_quality = 0
    sum_instance_num = 0
    for i in range(len(micros_list)):
        sum_service_quality += micros_list[i].instance_num * input_data.std_performance[i]
        sum_instance_num += micros_list[i].instance_num

    service_quality = sum_service_quality / sum_instance_num
    print(f'当前部署方案服务质量：{service_quality}')
    sum_gpu = 0
    sum_comp = 0
    for micro in micros_list:
        sum_gpu += micro.micro_gpu * micro.instance_num
        sum_comp += micro.micro_comp * micro.instance_num
    sum_gpu_gb = sum_gpu / 1024
    print(f'当前部署方案消耗总显存为：{sum_gpu_gb}GB')
    print(f'当前部署方案消耗总浮点运算量为：{sum_comp}GFLOPS')
    return {'avg_delay': avg_delay, 'service_quality': service_quality, 'sum_gpu': sum_gpu_gb, 'sum_comp': sum_comp}


def remove_header_spaces(input_file, output_file=None):
    """
    移除Excel文件第一行表头中的所有空格
    :param input_file: 输入Excel文件路径
    :param output_file: 输出Excel文件路径（默认覆盖原文件）
    """
    try:
        # 默认覆盖原文件
        if output_file is None:
            output_file = input_file

        # 加载工作簿
        wb = load_workbook(filename=input_file)
        sheet = wb.active

        # 处理第一行表头
        for cell in sheet[1]:
            if cell.value and isinstance(cell.value, str):
                # 移除所有空格（包括中间空格）
                new_value = cell.value.replace(" ", "")
                cell.value = new_value

        # 保存文件
        wb.save(output_file)
        print(f"成功处理并保存文件: {output_file}")

    except Exception as e:
        print(f"处理失败: {str(e)}")
        sys.exit(1)


def min_max_normalize(series: pd.Series) -> pd.Series:
    """
    对 pandas Series 进行最小-最大规范化，将数据缩放到 [0, 1]，如果最大值等于最小值，则返回全 0 的 Series。
    :param series: 要标准化的数据
    :return: 标准化后的数据
    """
    min_val = series.min()
    max_val = series.max()
    if max_val == min_val:
        return pd.Series([0.0] * len(series), index=series.index)
    return (series - min_val) / (max_val - min_val)


def normalize_excel_column(file_path: str, column: str, is_benefit: bool) -> pd.DataFrame:
    """
    对 Excel 文件中指定列进行最大-最小规范化，并在返回的 DataFrame 中添加新列。
    :param file_path: Excel 文件路径
    :param column: 需要规范化的列名
    :param is_benefit: True 表示该列越大越好（直接规范化），False 表示该列越小越好（先 1-x 再规范化）
    """
    # 读取 Excel 数据
    df = pd.read_excel(file_path)
    if column not in df.columns:
        raise KeyError(f"未找到列 '{column}'")

    # 取出需要规范化的列
    series = df[column]
    if not is_benefit:
        # 对越小越好型数据先进行反向转换
        series = 1 - series

    # 执行规范化并添加新列
    df[f"{column}_std"] = min_max_normalize(series)
    # 保存标准化的数据
    df.to_excel(file_path, index=False)


def append_list_to_excel(list_data, file_path='output.xlsx'):
    """
    将一个 Python 列表追加写入已有的 Excel 文件（追加到末尾一行）。
    :param list_data: 要追加写入的一维列表
    :param file_path: 目标 Excel 文件路径
    """
    # 读取现有数据（如果文件不存在则创建空 DataFrame）
    if os.path.exists(file_path):
        df_existing = pd.read_excel(file_path, header=None)
    else:
        df_existing = pd.DataFrame()
    # 新行构造
    df_new = pd.DataFrame([list_data])
    # 合并
    df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    # 写回 Excel，不保留索引和表头
    df_combined.to_excel(file_path, index=False, header=False)


def list_2_excel(data, filename):
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False, header=False)


def append_list_2_excel(data, filename, sheet_name="Sheet1"):
    df = pd.DataFrame(data)

    if not os.path.exists(filename):
        # 文件不存在，直接新建
        df.to_excel(filename, sheet_name=sheet_name, index=False, header=False)
        return

    try:
        # 用 openpyxl 打开，统计已有行数
        book = load_workbook(filename)
        if sheet_name in book.sheetnames:
            sheet = book[sheet_name]
            startrow = sheet.max_row
        else:
            startrow = 0

        # 用 ExcelWriter 续写
        with pd.ExcelWriter(filename, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False, header=False, startrow=startrow)

    except Exception as e:
        print(f"⚠️ 打开 {filename} 出错: {e}")
        print("建议：1) 确认 result.xlsx 是 Excel 格式；2) 如果文件损坏，请删掉后重新生成。")



def filter_excel_rows(input_file, column_name, threshold, output_file):
    """
    删除数据中指定列小于指定值的数据，保存为新文件
    :param input_file: 输入文件
    :param column_name: 指定的列
    :param threshold: 界限值
    :param output_file: 输出文件
    :return:
    """
    df = pd.read_excel(input_file)
    # 过滤数据，保留指定列中值大于或等于界限值的行
    filtered_df = df[df[column_name] >= threshold]
    # 保存新数据
    filtered_df.to_excel(output_file, index=False)



if __name__ == "__main__":
    files = ['data/01_class_scene.xlsx', 'data/02_class_object.xlsx', 'data/03_room_layout.xlsx', 'data/04_jigsaw.xlsx',
             'data/05_segmentsemantic.xlsx', 'data/06_normal.xlsx', 'data/07_autoencoder.xlsx']
    for file in files:
        filter_excel_rows(file, 'std_performance', 0.8, 'data//filter//' + file.split('/')[1])


