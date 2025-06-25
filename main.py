import pandas as pd

from classes import LMGateProject
from utils import read_devices_json


XIF_PATH = 'to_parse/DMS.xif'
SNVT_TABLE_PATH = 'to_parse/SNVT.csv'
DEVICES_JSON_PATH = 'to_parse/system.json'
PROJECT_NAME = 'beta_fl3'           # Укажи название проекта

# Укажи переменные, которые нужно читать с LON устройства
req_vars = {
    'DMS': [
        'nvoOnOff', 'nvoHeatCool', 'nvoFailure', 'nvoErrStatus', 'nvoFanSpeed', 
        'nvoSpaceTemp', 'nvoSetpoint', 'nviOnOff', 'nviHeatCool', 'nviSetpoint'
    ]
}


def main():
    snvt_table_cols = ['snvt_name', 'nv_format', 'nv_size', 'scale_a', 'scale_b', 'scale_c', 'none']
    snvt_table = (
        pd
        .read_csv(
            SNVT_TABLE_PATH,
            sep=';',
            names=snvt_table_cols
        )
        .drop(columns=['none'])
        .iloc[1:]
    )

    devices_list = read_devices_json(DEVICES_JSON_PATH)

    project = LMGateProject(
        name=PROJECT_NAME,
        xif_path=XIF_PATH,
        devices=devices_list,
        snvt_table=snvt_table,
        required_vars=req_vars['DMS'],
        baud_rate=9600,             # Укажи Baud Rate LM-Gate
        slave_address=100           # Укажи Modbus адрес LM-Gate
    )
    project.generate()
    project.dump()


if __name__ == "__main__":
    main()
