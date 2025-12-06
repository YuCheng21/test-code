from pathlib import Path

import yaml
from pydantic.v1 import BaseSettings, BaseModel, validator


class PostgreSQL(BaseModel):
    host: str = '172.16.0.1'  # RGV-IPC
    port: int = 5432  # PostgreSQL port
    user: str = 'user'  # PostgreSQL user
    password: str = '12345678'  # PostgreSQL password
    database: str = 'Database_RGV'  # PostgreSQL database
    timeout: int = 60  # PostgreSQL connection timeout


class WebService(BaseModel):
    ip: str = '127.0.0.1'  # Web service IP on Logger-IPC
    port: int = '5678'  # Web service port on Logger-IPC

    particle_api: str = None  # Initialize with None and set it in a validator

    @validator('particle_api', always=True)
    @classmethod
    def set_particle_api(cls, v, values):
        ip = values.get('ip')
        port = values.get('port')
        return f"http://{ip}:{port}/particle"  # Particle API on Logger-IPC

class Executable(BaseModel):
    filename: str = 'qgw2http3.exe'  # ASE executable file name
    folder: str = './static'  # ASE executable file folder
    has_cmd_window: bool = False  # whether to show the command window

    mac_addr: str = '61'  # Gateway MAC address last 2 string (Depends on the executable file)
    web_svc: WebService = WebService()


class Gateway(BaseModel):
    target_ip: str = '172.16.0.1'  # Logger-IPC IP
    target_port: int = 8081  # Logger-IPC socket start port
    self_ip: str = '172.16.31.99'  # Gateway IP
    self_http_port: int = 8088  # Gateway web port

    executable: Executable = Executable()


class RailGuidedVehicle(BaseModel):
    shuttle_id: str = '99'  # RGV ID
    gateway: Gateway = Gateway()


class Paths(BaseModel):
    ui: str = './static/app.ui'  # UI file path
    logo: str = './static/src/img/logo.png'  # Logo file path
    icon: str = './static/src/img/logo.png'  # Icon file path


class Themes(BaseModel):
    primary: str = '#1c569e'  # Primary color
    secondary: str = '#008979'  # Secondary color
    success: str = '#00ab3f'  # Success color
    info: str = '#00a5e4'  # Info color
    warning: str = '#f1c700'  # Warning color
    danger: str = '#f6003a'  # Danger color
    light: str = '#c2d2e3'  # Light color
    dark: str = '#000305'  # Dark color


class Logger(BaseModel):
    folder_path: str = './logs'  # Log file folder path
    retention_days: float = 30.0  # Log file retention days


class Settings(BaseSettings):
    args_file: str = None  # YAML file path

    mode: str = 'development'  # development or production
    version: str = '1.0.0'  # version
    short_name: str = 'EnvMS'  # short name
    full_name: str = 'Environmental Monitoring System'  # full name
    description: str = 'Environmental Monitoring System'  # description

    particle_version: str = 'socket'  # api or socket
    is_offline_test: bool = False  # offline test (only for socket version)

    paths: Paths = Paths()
    themes: Themes = Themes()
    logger: Logger = Logger()

    postgresql: PostgreSQL = PostgreSQL()
    rgv: list[RailGuidedVehicle] = [RailGuidedVehicle()]

    @validator('mode')
    @classmethod
    def mode_enum(cls, mode):
        enum = ['development', 'production']
        if mode not in enum:
            raise ValueError(f'must be in {enum}')
        return mode

    @validator('particle_version')
    @classmethod
    def particle_version_enum(cls, particle_version):
        enum = ['api', 'socket']
        if particle_version not in enum:
            raise ValueError(f'must be in {enum}')
        return particle_version

    def __init__(self, args_file='./app.yaml', *args, **kwargs):
        yaml_args = read_args(args_file)
        kwargs = {**{'args_file': args_file}, **yaml_args, **kwargs}
        super().__init__(*args, **kwargs)


def read_args(file_path=None):
    """
    Reads the arguments from a YAML file.

    Args:
        file_path (str): The path to the YAML file.

    Returns:
        dict: A dictionary containing the arguments read from the file.

    Raises:
        AssertionError: If the file_path is not provided.

    """
    assert file_path is not None
    if Path(file_path).exists() is False:
        return dict()
    with open(Path(file_path), 'r', encoding='utf-8') as f:
        args = yaml.load(f.read(), Loader=yaml.FullLoader)
    return args


if __name__ == '__main__':
    settings = Settings()
    print(settings.dict())