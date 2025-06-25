import re
import os
import json
import pandas as pd

from classes import NetworkVariable, ItemSG3, ItemSG2


def read_json_config(json_path: str) -> list[dict]:
    '''Читаем json конфигурацию системы с общими настройками проекта, 
    названиями опрашиваемых устройств и их адресами'''
    with open(json_path, "r") as fp:
        data = json.load(fp)
    return data


def eval_reg_count(nv_size: int):
    '''Вычисляет количество Modbus регистров в зависимости от размера Lon переменной'''
    return (nv_size + 1) // 2


def extract_nv_from_xif(
    xif_path: str,
    var_name: str,
    address: str
) -> NetworkVariable | None:
    if not os.path.exists(xif_path):
        print(f"File '{xif_path}' not found")
        return None

    with open(xif_path, 'r') as xif:
        content = xif.read()

    pattern = re.compile(
        rf'VAR\s{var_name}_{address}\s[\d\s]+\n".*?\n[\d\s\*]+\n[\d\s]+',
        re.MULTILINE
    )
    nv_block = pattern.findall(content)[0]
    nv = create_nv_from_str(nv_block=nv_block)

    return nv


def create_nv_from_str(nv_block: str):
    nv_block_lines = nv_block.split("\n")
    for line in nv_block_lines:
        line_parts = line.split(' ')
        if line.startswith('VAR'):   # first line
            var_name_parts = line_parts[1].split('_')
            index = int(line_parts[2])
            array_size = int(line_parts[5])
        elif re.match(r'^[01]\s1\s63(\s\d){10}', line):  # second line
            direction_flag = bool(int(line_parts[3]))
        elif re.match(r'\d+\s\*\s1', line):  # fourth line
            snvt_index = int(line_parts[0])
            elem_count = int(line_parts[2])
    nv = NetworkVariable(
        name=var_name_parts[0],
        unit=var_name_parts[1],
        index=index,
        array_size=array_size,
        direction_flag=direction_flag,
        snvt_index=snvt_index,
        elem_count=elem_count
    )
    return nv


def generate_sg3_file_items_list(
    devices_list: list[dict],
    req_vars: dict,
    xif_path: str,
    snvt_table: pd.DataFrame
) -> list[ItemSG3]:
    '''Генерирует список экземпляров класса ItemSG3 на основе заданного списка 
    устройств, их адресов и переменных'''

    items_list = []
    reg_address = 0
    for device in devices_list:
        device_name = device["device_name"]
        for address in device["fans"]:
            for var_name in req_vars['DMS']:
                nv = extract_nv_from_xif(
                    xif_path=xif_path, var_name=var_name, address=address
                )
                snvt_info = snvt_table.loc[nv.snvt_index]
                nv_size = int(snvt_info['nv_size'])
                reg_count = eval_reg_count(nv_size)
                items_list.append(
                    ItemSG3(
                        device_name=device_name,
                        nv_name=nv.var_name,
                        idx=nv.index,
                        access=nv.direction,
                        snvt_name=snvt_info['snvt_name'],
                        snvt_id=nv.snvt_index,
                        nv_format=snvt_info['nv_format'],
                        nv_size=nv_size,
                        scale_a=int(snvt_info['scale_a']),
                        scale_b=int(snvt_info['scale_b']),
                        scale_c=int(snvt_info['scale_c']),
                        address=reg_address,
                        reg_count=reg_count
                    )
                )
                reg_address += reg_count

    return items_list


def generate_sg2_file_items_list(
    devices_list: list[dict],
    req_vars: dict,
    xif_path: str,
    snvt_table: pd.DataFrame
) -> list[ItemSG2]:
    '''Генерирует список экземпляров класса ItemSG2 на основе заданного списка 
    устройств, их адресов и переменных'''

    items_list = []
    for device in devices_list:
        device_name = device["device_name"]
        for address in device["fans"]:
            for var_name in req_vars['DMS']:
                nv = extract_nv_from_xif(
                    xif_path=xif_path, var_name=var_name, address=address
                )
                snvt_info = snvt_table.loc[nv.snvt_index]
                active_flag = True
                items_list.append(
                    ItemSG2(
                        active_flag=active_flag,
                        device_name=device_name,
                        nv_name=nv.var_name,
                        idx=nv.index,
                        access=nv.direction,
                        snvt_name=snvt_info['snvt_name'],
                        snvt_id=nv.snvt_index,
                        nv_format=snvt_info['nv_format'],
                        nv_size=int(snvt_info['nv_size']),
                        scale_a=int(snvt_info['scale_a']),
                        scale_b=int(snvt_info['scale_b']),
                        scale_c=int(snvt_info['scale_c'])
                    )
                )
    return items_list


def extract_selected_variables_from_xif(
    xif_path: str,
    var_names: list[str],
    addresses: list[str]
) -> list[str]:
    if not os.path.exists(xif_path):
        print(f"File '{xif_path}' not found")
        return []

    with open(xif_path, 'r') as xif:
        content = xif.read()

    pattern = re.compile(
        rf'VAR\s+({"|".join(map(re.escape, var_names))})_\d+\s[\d\s]+\n".*?\n[\d\s\*]+\n[\d\s]+',
        re.MULTILINE
    )
    nv_list = []
    for match in pattern.finditer(content):
        block = match.group(0)
        address_match = re.search(r'\d{2}\b', block)
        if address_match and address_match.group() in addresses:
            nv = create_nv_from_str(nv_block=block)
            nv_list.append(nv)

    return nv_list











# def extract_variable_from_xif(
#     xif_path: str, 
#     var_name: str, 
#     address: str
# ) -> str | None:
#     if not os.path.exists(xif_path):
#         print(f"File '{xif_path}' not found")
#         return None
    
#     with open(xif_path, 'r') as xif:
#         content = xif.read()

#     pattern = re.compile(
#         rf'VAR\s{var_name}_{address}\s[\d\s]+\n".*?\n[\d\s\*]+\n[\d\s]+',
#         re.MULTILINE
#     )

#     nv_block = pattern.findall(content)[0]
#     return nv_block


# def get_nv_from_str(var_block: str) -> NetworkVariable:
#     var_block_rows = var_block.split("\n")
#     for row in var_block_rows:
#         row_parts = row.split(' ')
#         if row.startswith('VAR'):
#             var_name_parts = row_parts[1].split('_')
#             index = int(row_parts[2])
#             array_size = int(row_parts[5])
#         elif re.match(r'^[01]\s1\s63(\s\d){10}', row):
#             direction_flag = bool(int(row_parts[3]))
#         elif re.match(r'\d+\s\*\s1', row):
#             snvt_index = int(row_parts[0])
#             elem_count = int(row_parts[2])    
#     nv = NetworkVariable(
#         name=var_name_parts[0],
#         unit=var_name_parts[1],
#         index=index,
#         array_size=array_size,
#         direction_flag=direction_flag,
#         snvt_index=snvt_index,
#         elem_count=elem_count
#     )
#     return nv
