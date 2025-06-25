import pandas as pd

from classes import LMGateProject
from utils import read_json_config


XIF_PATH = 'to_parse/DMS.xif'
SNVT_TABLE_PATH = 'to_parse/SNVT.csv'
DEVICES_JSON_PATH = 'to_parse/system.json'

base_config = read_json_config(DEVICES_JSON_PATH)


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

    system_config = base_config["system"]
    devices_config = base_config["devices"]
    req_vars = system_config["req_vars"]

    project = LMGateProject(
        name=system_config["project_name"],
        xif_path=XIF_PATH,
        devices=devices_config,
        snvt_table=snvt_table,
        required_vars=req_vars['DMS'],
        baud_rate=system_config["baud_rate"],
        slave_address=system_config["slave_address"]
    )
    project.generate()
    project.dump()


if __name__ == "__main__":
    main()
