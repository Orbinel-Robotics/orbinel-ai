# Kheiron per LeRobot. BOZZA: segue lo schema di SOFollower in LeRobot 0.6.2 ma non è mai stata eseguita.
#
# Differenze rispetto all'SO-101:
# - 6 giunti + pinza invece di 5 + pinza;
# - la spalla ha due servo a specchio (ID 2 e 3): verso LeRobot c'è un solo giunto «spalla», il plugin
#   manda lo stesso obiettivo anche al servo 3, che ha drive_mode = 1 (verso invertito in software);
# - angoli in gradi (MotorNormMode.DEGREES), come in Orbinel Motion; pinza da 0 (chiusa) a 100 (aperta).
import logging
import time
from functools import cached_property

from lerobot.cameras import make_cameras_from_configs
from lerobot.motors import Motor, MotorNormMode, SerialMotorsBus
from lerobot.robots import Robot
from lerobot.robots.utils import ensure_safe_goal_position

from .config_kheiron import KheironConfig

logger = logging.getLogger(__name__)

SPECCHIO = "spalla_specchio"          # secondo servo della spalla: mai esposto a LeRobot
GIRO_COMPLETO = ["rollio_avambraccio", "rollio_utensile"]

POSA_DI_RIPOSO = r"""
  Posa di riposo di Kheiron per la calibrazione:
     braccio verticale, avambraccio orizzontale in avanti, polso dritto, pinza orizzontale chiusa.
        ┌──────────────┬──┬─╮
        │  avambraccio │▓▓│═╡  ← pinza
        └─┬──────────┬─┴──┴─╯
          │ braccio  │
          │          │
        ╭─┴──────────┴─╮
        │     base     │
        ╰──────────────╯
"""


class Kheiron(Robot):
    config_class = KheironConfig
    name = "kheiron"
    supports_position_hold = True

    def __init__(self, config: KheironConfig):
        super().__init__(config)
        self.config = config
        gradi = MotorNormMode.DEGREES
        self.bus = SerialMotorsBus(
            port=config.port,
            motors={
                "base": Motor(1, "sts3215", gradi),
                "spalla": Motor(2, "sts3215", gradi),
                SPECCHIO: Motor(3, "sts3215", gradi),
                "gomito": Motor(4, "sts3215", gradi),
                "rollio_avambraccio": Motor(5, "sts3215", gradi),
                "polso": Motor(6, "sts3215", gradi),
                "rollio_utensile": Motor(7, "sts3215", gradi),
                "pinza": Motor(8, "sts3215", MotorNormMode.RANGE_0_100),
            },
            calibration=self.calibration,
        )
        self.cameras = make_cameras_from_configs(config.cameras)

    # --- interfaccia verso LeRobot: il servo a specchio non compare ---
    @property
    def _motors_ft(self) -> dict[str, type]:
        return {f"{m}.pos": float for m in self.bus.motors if m != SPECCHIO}

    @property
    def _cameras_ft(self) -> dict[str, tuple]:
        return {cam: (self.cameras[cam].height, self.cameras[cam].width, 3) for cam in self.cameras}

    @cached_property
    def observation_features(self) -> dict:
        return {**self._motors_ft, **self._cameras_ft}

    @cached_property
    def action_features(self) -> dict:
        return self._motors_ft

    @property
    def is_connected(self) -> bool:
        return self.bus.is_connected and all(cam.is_connected for cam in self.cameras.values())

    @property
    def is_calibrated(self) -> bool:
        return self.bus.is_calibrated

    def connect(self, calibrate: bool = True) -> None:
        self.bus.connect()
        if not self.is_calibrated and calibrate:
            self.calibrate()
        for cam in self.cameras.values():
            cam.connect()
        self.configure()
        logger.info(f"{self} connected.")

    def calibrate(self) -> None:
        if self._keep_calibration_file(self.bus):
            return
        print(POSA_DI_RIPOSO)
        print("Con la coppia spenta porta Kheiron in posa di riposo, poi ogni giunto da un estremo all'altro.")
        self.calibration = self.bus.record_calibration("position", full_turn_motors=GIRO_COMPLETO)
        # il secondo servo della spalla è montato a specchio: stesso zero, verso opposto
        self.calibration[SPECCHIO].drive_mode = 1
        self.bus.write_calibration(self.calibration)
        self._save_calibration()
        print("Calibrazione salvata in", self.calibration_fpath)

    def configure(self) -> None:
        with self.bus.torque_disabled():
            self.bus.configure_motors()
            for motor in self.bus.motors:
                self.bus.set_operating_mode("position", motor)
                self.bus.write("P_Coefficient", motor, self.config.position_p_coefficient)
                self.bus.write("I_Coefficient", motor, self.config.position_i_coefficient)
                self.bus.write("D_Coefficient", motor, self.config.position_d_coefficient)
            # la pinza non deve stringere a piena coppia
            self.bus.write("Max_Torque_Limit", "pinza", 500)
            self.bus.write("Protection_Current", "pinza", 250)
            self.bus.write("Overload_Torque", "pinza", 25)

    def get_observation(self) -> dict:
        if not self.is_connected:
            raise ConnectionError(f"{self} is not connected.")
        inizio = time.perf_counter()
        letti = self.bus.sync_read("Present_Position", num_retry=self.config.num_read_retries)
        oss = {f"{m}.pos": v for m, v in letti.items() if m != SPECCHIO}
        logger.debug(f"{self} read state: {(time.perf_counter() - inizio) * 1e3:.1f}ms")
        for chiave, cam in self.cameras.items():
            oss[chiave] = cam.read_latest()
        return oss

    def send_action(self, action: dict) -> dict:
        if not self.is_connected:
            raise ConnectionError(f"{self} is not connected.")
        obiettivi = {k.removesuffix(".pos"): v for k, v in action.items() if k.endswith(".pos")}
        if self.config.max_relative_target is not None:
            attuali = self.bus.sync_read("Present_Position", num_retry=self.config.num_read_retries)
            obiettivi = ensure_safe_goal_position({k: (v, attuali[k]) for k, v in obiettivi.items()},
                                                  self.config.max_relative_target)
        if "spalla" in obiettivi:
            obiettivi[SPECCHIO] = obiettivi["spalla"]      # stesso angolo: il drive_mode lo inverte
        self.bus.sync_write("Goal_Position", obiettivi)
        return {f"{m}.pos": v for m, v in obiettivi.items() if m != SPECCHIO}

    def disconnect(self) -> None:
        self.bus.disconnect(self.config.disable_torque_on_disconnect)
        for cam in self.cameras.values():
            cam.disconnect()
        logger.info(f"{self} disconnected.")
