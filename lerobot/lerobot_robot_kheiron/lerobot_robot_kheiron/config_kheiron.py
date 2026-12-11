# Configurazione di Kheiron per LeRobot. BOZZA: scritta sull'API di LeRobot 0.6.2, mai provata su hardware.
from dataclasses import dataclass, field

from lerobot.cameras import CameraConfig
from lerobot.robots import RobotConfig


@RobotConfig.register_subclass("kheiron")
@dataclass
class KheironConfig(RobotConfig):
    # porta seriale dell'adattatore Waveshare (ponticelli su B) o del ponte ESP32 in modalità silenziosa
    port: str
    disable_torque_on_disconnect: bool = True
    # sicurezza: al massimo 10 gradi di differenza tra posizione attuale e obiettivo in un solo comando
    max_relative_target: float | None = 10.0
    num_read_retries: int = 2
    # guadagni del controllo in posizione, come nell'SO-101
    position_p_coefficient: int = 16
    position_i_coefficient: int = 0
    position_d_coefficient: int = 32
    cameras: dict[str, CameraConfig] = field(default_factory=dict)
