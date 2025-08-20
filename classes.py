import re
import os
import pandas as pd

from typing import Optional
from enum import Enum


class ScalingType(Enum):
    LINEAR = 'Linear'
    SQUARE_ROOT = 'Square Root'


class ScaledDataType(Enum):
    CHAR = 'Char'
    BYTE = 'Byte'
    SHORT = 'Short'
    WORD = 'Word'
    LONG = 'Long'
    DWORD = 'DWord'
    FLOAT = 'Float'
    DOUBLE = 'Double'


opc_scaling_map = {
    'nviOnOff': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 513.0,
        'scaled_low': 0.0,
        'scaled_high': 1.0
    },
    'nvoOnOff': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 51201.0,
        'scaled_low': 0.0,
        'scaled_high': 1.0
    },
    'nvoFailure': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 51201.0,
        'scaled_low': 0.0,
        'scaled_high': 1.0
    },
    'nvoFanSpeed': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 51201.0,
        'scaled_low': 0.0,
        'scaled_high': 200.0
    },
    'nviFanSpeed': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 51201.0,
        'scaled_low': 0.0,
        'scaled_high': 200.0
    },
    'nvoHvacExist': {
        'scaling_type': ScalingType.LINEAR,
        'scaled_data_type': ScaledDataType.WORD,
        'raw_low': 0.0,
        'raw_high': 512.0,
        'scaled_low': 0.0,
        'scaled_high': 2.0
    }
}


class ScalingOPC:
    def __init__(
        self,
        scaling_type: ScalingType,
        scaled_data_type: ScaledDataType,
        raw_low: float,
        raw_high: float,
        scaled_low: float,
        scaled_high: float,
        clamp_low: bool = True,
        clamp_high: bool = True,
        eng_units: Optional[str] = None,
        negate_value: Optional[bool] = False
    ):
        self.scaling_type = scaling_type.value
        self.scaled_data_type = scaled_data_type.value
        self.raw_low = f'{raw_low:.6f}'
        self.raw_high = f'{raw_high:.6f}'
        self.scaled_low = f'{scaled_low:.6f}'
        self.scaled_high = f'{scaled_high:.6f}'
        self.clamp_low = int(clamp_low)
        self.clamp_high = int(clamp_high)
        self.eng_units = eng_units
        self.negate_value = int(negate_value)


class NetworkVariable:
    def __init__(
        self, name: str, unit: str, index: int, array_size: int,
        direction_flag: bool, snvt_index: int, elem_count: int
    ):
        self.name = name
        self.unit = unit
        self.index = index
        self.array_size = array_size
        self.var_name = name + '_' + unit
        self.direction_flag = direction_flag
        self.direction = 'R' if self.direction_flag == True else 'WR'
        self.snvt_index = snvt_index
        self.elem_count = elem_count

    def is_array(self) -> bool:
        return False if self.array_size == 0 else True

    def is_input(self) -> bool:
        return not self.direction_flag

    def is_output(self) -> bool:
        return self.direction_flag

    def __repr__(self):
        descr = f"NetworkVariable (var_name: {self.var_name}, snvt_index: {self.snvt_index})"
        return descr


class Item:
    def __init__(
        self,
        device_name: str,
        description: str = ''
    ):
        self.device_name = device_name
        self.description = description


class ItemSG1(Item):
    def __init__(
        self, device_name: str, program_id: str, neuron_id: str = '', domain_id: str = '',
        subnet: str = '', node: str = '', description: str = ''
    ):
        super().__init__(
            device_name=device_name,
            description=description
        )
        self.program_id = program_id
        self.neuron_id = neuron_id
        self.domain_id = domain_id
        self.subnet = subnet
        self.node = node
        self._all_fields = [
            self.device_name, self.program_id, self.neuron_id, self.domain_id,
            self.subnet, self.node, self.description
        ]
        self._all_fields_str = [str(field) for field in self._all_fields]

    def __str__(self):
        return '\n'.join(self._all_fields_str) + '\n\n'


class ItemSG2(Item):
    def __init__(
        self, device_name: str, nv_name: str, idx: int, access: str,
        snvt_name: str, snvt_id: int, nv_format: str, nv_size: int, scale_a: int,
        scale_b: int, scale_c: int, description: str = '', active_flag: bool = False
    ):
        super().__init__(device_name=device_name, description=description)
        self.active = 'G' if active_flag == True else '\n'
        self.nv_name = nv_name
        self.idx = idx
        self.access = access
        self.snvt_name = snvt_name
        self.snvt_id = snvt_id
        self.nv_format = nv_format
        self.nv_size = nv_size
        self.scale_a = scale_a
        self.scale_b = scale_b
        self.scale_c = scale_c
        self.__all_fields = [
            self.active, self.device_name, self.nv_name, self.idx, self.access, self.snvt_name,
            self.snvt_id, self.nv_format, self.nv_size, self.scale_a, self.scale_b, self.scale_c,
            self.description
        ]
        self._all_fields_str = [str(field) for field in self.__all_fields]

    def __str__(self):
        return '\n'.join(self._all_fields_str) + '\n'


class ItemSG3(ItemSG2):
    def __init__(
        self, device_name: str, nv_name: str, idx: int, access: str, snvt_name: str,
        snvt_id: int, nv_format: str, nv_size: int, scale_a: int, scale_b: int,
        scale_c: int, address: int, reg_count: int, slave: int = 1, mb_format: str = 'RAW',
        reg_type: str = 'HOLDING', mul_coef: str = 'x1', div_coef: str = '/1', 
        description: str = '', scaling_opc: Optional[ScalingOPC] = None
    ):
        super().__init__(
            device_name=device_name, nv_name=nv_name, idx=idx, access=access,
            snvt_name=snvt_name, snvt_id=snvt_id, nv_format=nv_format,
            nv_size=nv_size, scale_a=scale_a, scale_b=scale_b, scale_c=scale_c,
            description=description
        )
        self.slave = slave
        self.mb_format = mb_format
        self.reg_type = reg_type
        self.address = address
        self.reg_count = reg_count
        self.mul_coef = mul_coef
        self.div_coef = div_coef
        self.scaling_opc = scaling_opc
        self._all_fields = [
            self.device_name, self.nv_name, self.idx, self.access, self.snvt_name, self.snvt_id,
            self.nv_format, self.nv_size, self.scale_a, self.scale_b, self.scale_c, self.slave,
            self.mb_format, self.reg_type, self.address, self.reg_count, self.mul_coef,
            self.div_coef, self.description
        ]
        self._all_fields_str = [str(field) for field in self._all_fields]

    def __str__(self):
        return '\n'.join(self._all_fields_str) + '\n\n'


class LMGateProjectFile():
    ext: str
    header: str
    content: str

    def __init__(self, name: str):
        if name.endswith(self.ext):
            self.name = name
        else:
            self.name = name + self.ext

    def dump(self):
        with open(f'result/{self.name}', 'w') as f:
            f.write(self.content)


class FileSG1(LMGateProjectFile):
    ext = '.sg1'
    header = (
        '\n'
        'Device Name\n'
        'Program ID\n'
        'Neuron ID\n'
        'Domain ID\n'
        'Subnet\n'
        'Node\n'
        'Description\n'
        '\n'
    )
    content = header

    def create_line(self, device_name: str, program_id: str) -> str:
        item = ItemSG1(
            device_name=device_name,
            program_id=program_id
        )
        item_str = str(item)
        return item_str

    def add_line(self, device_name: str, program_id: str = '90:00:87:48:50:04:04:03'):
        line = self.create_line(
            device_name=device_name, 
            program_id=program_id
        )
        self.content += line

    
class FileSG2(LMGateProjectFile):
    ext = '.sg2'
    header = (
        '\n'
        'Device Name\n'
        'NV Name\n'
        'Idx\n'
        'Access\n'
        'SNVT\n'
        'SNVT Id\n'
        'Format\n'
        'Size\n'
        'Scale A\n'
        'Scale B\n'
        'Scale C\n'
        'Description\n'
    )
    content = header

    def create_line(
        self,
        device_name: str,
        nv: NetworkVariable,
        snvt_info: pd.Series
    ) -> str:
        active_flag = True
        item = ItemSG2(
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
        item_str = str(item)
        return item_str

    def add_line(
        self,
        device_name: str,
        nv: NetworkVariable,
        snvt_info: pd.Series
    ):
        line = self.create_line(
            device_name=device_name, 
            nv = nv,
            snvt_info=snvt_info
        )
        self.content += line

    def generate_from_list(self, items: list[str]) -> str | None:
        self.content += ''.join(items)
        return self.content

    def update(self, devices: list[dict], req_vars: dict) -> None:
        '''
        Обновляет уже существующий .sg2 файл с учетом заданного списка устройств 
        и переменных добавляя литеру "G" перед блоком строк описания переменной 
        (литера "G" - переменная выбрана)
        '''

        with open(f"to_parse/{self.name}", 'r') as f:
            sg2_text = f.read()

        sg2_text_new = sg2_text
        for device_type, var_names in req_vars.items():
            for var_name in var_names:
                for device in devices:
                    device_name = device["device_name"]
                    for fan_address in device["fans"]:
                        pattern = rf"\n(?={device_name}\n{var_name}_{fan_address})"
                        sg2_text_new = re.sub(pattern, "G\n", sg2_text_new, count=1)

        with open(f"result/{self.name}", 'w') as f:
            f.write(sg2_text_new)


class FileSG3(LMGateProjectFile):
    ext = '.sg3'
    header = (
        '\n'
        'Device Name\n'
        'NV Name\n'
        'Idx\n'
        'Access\n'
        'SNVT\n'
        'SNVT Id\n'
        'NV Format\n'
        'NV Size\n'
        'Scale A\n'
        'Scale B\n'
        'Scale C\n'
        'Slave#\n'
        'MB Format\n'
        'Type Reg\n'
        'Address\n'
        'Registers\n'
        'Mul\n'
        'Div\n'
        'Description\n'
        '\n'
    )
    content = header
    last_reg_address = 0
    items: list[ItemSG3] = []

    def eval_reg_count(self, nv_size: int):
        '''Вычисляет количество Modbus регистров в зависимости от размера Lon переменной'''
        return (nv_size + 1) // 2

    def create_line(
        self,
        device_name: str,
        nv: NetworkVariable,
        snvt_info: pd.Series,
        scaling_opc: Optional[dict] = None
    ) -> str:
        nv_size = int(snvt_info['nv_size'])
        reg_count = self.eval_reg_count(nv_size)
        
        scaling_opc_dto = None
        if scaling_opc and isinstance(scaling_opc, dict):
            try:
                scaling_opc_dto = ScalingOPC(**scaling_opc)
            except TypeError as e:
                raise ValueError(f"Invalid scaling_opc: {e}")
        
        item = ItemSG3(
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
            address=self.last_reg_address,
            reg_count=reg_count,
            scaling_opc=scaling_opc_dto
        )
        self.items.append(item)
        self.last_reg_address += reg_count
        return str(item)

    def add_line(
        self,
        device_name: str,
        nv: NetworkVariable,
        snvt_info: pd.Series,
        scaling_opc: Optional[dict] = None
    ):
        line = self.create_line(
            device_name=device_name,
            nv = nv,
            snvt_info=snvt_info,
            scaling_opc=scaling_opc
        )
        self.content += line

    def generate_from_list(self, items: list[str]) -> str:
        self.content += ''.join(items)
        return self.content


class LMGateProject:
    ext = ".prj"
    baud_rate_map = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]
    master_timeout_map = [10, 25, 50, 100, 250, 500, 1000]
    lon_length_domain_map = [1, 3, 6]
    opc_config_cols = [
        'Tag Name', 'Address', 'Data Type', 'Respect Data Type', 'Client Access', 'Scan Rate', 
        'Scaling', 'Raw Low', 'Raw High', 'Scaled Low', 'Scaled High', 'Scaled Data Type', 
        'Clamp Low', 'Clamp High', 'Eng Units', 'Description', 'Negate Value'
    ]
    opc_config = pd.DataFrame(columns=opc_config_cols)

    def __init__(
        self,
        name: str,
        xif_path: str,
        devices: list[dict],
        snvt_table: pd.DataFrame,
        required_vars: list,
        serial_port: str = 'COM3',
        baud_rate: int = 9600,
        slave_address: int = 1,
        master_timeout: int = 1000,
        master_pooling: int = 60,
        is_master: bool = False,
        msb: int = 1,   # what is this?
        lon_subnet: int = 127,
        lon_node: int = 127,
        lon_length_domain: int = 1,
        lon_domain_id: str = '2C',
        lon_addressing_nid: bool = True,
        lon_buf: bool = True,
        lon_poolung: int = 50
    ):
        if name.endswith(self.ext):
            self.name = name
        else:
            self.name = name + self.ext
        self.devices = devices
        self.snvt_table = snvt_table
        self.required_vars = required_vars
        self.xif_path = xif_path
        self.file_sg1 = FileSG1(name=name)
        self.file_sg2 = FileSG2(name=name)
        self.file_sg3 = FileSG3(name=name)
        self.serial_port = serial_port
        self.baud_rate_idx = self.baud_rate_map.index(baud_rate)
        self.slave_address = slave_address
        self.master_timeout_idx = self.master_timeout_map.index(master_timeout)
        self.master_pooling = master_pooling
        self.is_master = int(is_master)
        self.msb = msb
        self.lon_subnet = lon_subnet
        self.lon_node = lon_node
        self.lon_length_domain_idx = self.lon_length_domain_map.index(lon_length_domain)
        self.lon_domain_id = lon_domain_id
        self.lon_addressing_nid = int(lon_addressing_nid)
        self.lon_buf = int(lon_buf)
        self.lon_poolung = lon_poolung

    def create_nv_from_str(self, nv_block: str) -> NetworkVariable:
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

    def extract_nv_from_xif(self, var_name: str, address: str) -> NetworkVariable | None:
        if not os.path.exists(self.xif_path):
            print(f"File '{self.xif_path}' not found")
            return None

        with open(self.xif_path, 'r') as xif:
            content = xif.read()

        pattern = re.compile(
            rf'VAR\s{var_name}_{address}\s[\d\s]+\n".*?\n[\d\s\*]+\n[\d\s]+',
            re.MULTILINE
        )
        nv_block = pattern.findall(content)[0]
        nv = self.create_nv_from_str(nv_block=nv_block)
        return nv

    def generate_opc_config(self, num_of_devices):
        for item in self.file_sg3.items:
            name, unit = item.nv_name.split('_')
            tag_name = f'AC_{unit}.{name}'
            if num_of_devices > 1:
                tag_name = f'{item.device_name}.AC_{unit}_{name}'
            row = {
                'Tag Name': tag_name, 
                'Address': str(400001 + item.address), 
                'Data Type': 'Word', 
                'Respect Data Type': 1, 
                'Client Access': 'R/W', 
                'Scan Rate': 100, 
                'Description': item.description, 
                'Scaling': None, 
                'Raw Low': None, 
                'Raw High': None, 
                'Scaled Low': None, 
                'Scaled High': None, 
                'Scaled Data Type': None, 
                'Clamp Low': None, 
                'Clamp High': None, 
                'Eng Units': None, 
                'Negate Value': None
            }
            if item.scaling_opc is not None:
                scaling_settings = {
                    'Scaling': item.scaling_opc.scaling_type, 
                    'Raw Low': item.scaling_opc.raw_low, 
                    'Raw High': item.scaling_opc.raw_high, 
                    'Scaled Low': item.scaling_opc.scaled_low, 
                    'Scaled High': item.scaling_opc.scaled_high, 
                    'Scaled Data Type': item.scaling_opc.scaled_data_type, 
                    'Clamp Low': item.scaling_opc.clamp_low, 
                    'Clamp High': item.scaling_opc.clamp_high, 
                    'Eng Units': item.scaling_opc.eng_units, 
                    'Negate Value': item.scaling_opc.negate_value
                }
                row.update(scaling_settings)
            new_row_idx = len(self.opc_config)
            self.opc_config.loc[new_row_idx] = row

    def generate_prj(self):
        text = (
            f"[COMMUNICATION]\n"
            f"Serial port={self.serial_port}\n"
            f"[MODBUS SETTINGS]\n"
            f"Baud rate={self.baud_rate_idx}\n"
            f"Slave address={self.slave_address}\n"
            f"Master timeout={self.master_timeout_idx}\n"
            f"Master pooling={self.master_pooling}\n"
            f"Is master={self.is_master}\n"
            f"msb={self.msb}\n"
            f"[LON SETTINGS]\n"
            f"Subnet={self.lon_subnet}\n"
            f"Node={self.lon_node}\n"
            f"Length domain={self.lon_length_domain_idx}\n"
            f"Domain id={self.lon_domain_id}\n"
            f"Addressing nid={self.lon_addressing_nid}\n"
            f"buf={self.lon_buf}\n"
            f"Lon poolung={self.lon_poolung}\n"
        )
        return text

    def generate(self):
        num_of_devices = len(self.devices)
        for device in self.devices:
            device_name = device["device_name"]
            self.file_sg1.add_line(device_name=device_name)
            for address in device["fans"]:
                for var_name in self.required_vars:
                    nv = self.extract_nv_from_xif(var_name=var_name, address=address)
                    snvt_info = self.snvt_table.loc[nv.snvt_index]
                    var_opc_scaling = opc_scaling_map.get(var_name)
                    self.file_sg2.add_line(
                        device_name=device_name,
                        nv=nv,
                        snvt_info=snvt_info
                    )
                    self.file_sg3.add_line(
                        device_name=device_name,
                        nv=nv,
                        snvt_info=snvt_info,
                        scaling_opc=var_opc_scaling
                    )
        self.generate_opc_config(num_of_devices)

    def dump_prj(self):
        content = self.generate_prj()
        with open(f'result/{self.name}', 'w') as f:
            f.write(content)

    def dump_opc_csv(self):
        self.opc_config.to_csv(f'result/{self.name.split('.')[0]}_opc_device.csv', index=False)

    def dump_telegraf_nodes(self):
        DIV_256 = ['nviFanSpeed']
        DIV_100 = ['nviSetpoint', 'nvoSetpoint', 'nvoSpaceTemp']
        DIV_10 = []

        TELEGRAF_SCALING_MAP = {
            0.00390625: [],
            0.01: [],
            0.1: [],
            1.0: []
        }
        
        proj_name = self.name.split('.')[0]
        filepath = f'result/{proj_name}_telegraf_nodes.txt'

        self.opc_config["Tag Name"] = f"{proj_name}." + self.opc_config["Tag Name"]
        tags = self.opc_config["Tag Name"].to_list()
        tags_count = len(tags)
        
        for i in range(tags_count):
            var_name = tags[i].split('.')[-1]
            if var_name in DIV_256:
                TELEGRAF_SCALING_MAP[0.00390625].append(tags[i])
            elif var_name in DIV_100:
                TELEGRAF_SCALING_MAP[0.01].append(tags[i])
            elif var_name in DIV_10:
                TELEGRAF_SCALING_MAP[0.1].append(tags[i])
            else:
                TELEGRAF_SCALING_MAP[1.0].append(tags[i])

        scaling_blocks_str = ''
        for factor, vars in TELEGRAF_SCALING_MAP.items():
            if vars:
                scaling_block = (
                    f"[[processors.scale]]\n"
                    f"[[processors.scale.scaling]]\n"
                    f"factor = {factor}\n"
                    f"offset = 0.0\n"
                    f"fields = [\"{'", "'.join(vars)}\"]\n\n"
                )
                scaling_blocks_str += scaling_block

        nodes_list = []
        for tag in self.opc_config["Tag Name"]:
            node = f'{{name = "{tag}", namespace = "2", identifier_type = "s", identifier = "LMGate.{tag}"}}'
            nodes_list.append(node)
        nodes_block = f"nodes = [\n{',\n'.join(nodes_list)}\n]"

        with open(filepath, "w") as f:
            f.write(scaling_blocks_str)
            f.write(nodes_block)

    def dump(self):
        self.file_sg1.dump()
        self.file_sg2.dump()
        self.file_sg3.dump()
        self.dump_prj()
        self.dump_opc_csv()
        self.dump_telegraf_nodes()
