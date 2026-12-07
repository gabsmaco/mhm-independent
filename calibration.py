"""Raw sensor output -> engineering units, from an explicit, auditable calibration record.

Formula (public, linear sensor chain):  eng = (raw - offset) / gain / sensitivity
  raw         sensor output in sensor_unit ('V', 'mV' or 'counts')
  offset      DC bias removed before scaling (default 0)
  gain        amplifier/conditioner gain applied after the sensor (default 1)
  sensitivity sensor_unit per engineering unit (e.g. 100 'mV' per 'g')
For 'counts', raw is first multiplied by volts_per_count (explicit, never assumed); offset and sensitivity
are then in VOLTS (e.g. 0.1 V per 'g'). For 'V' and 'mV' they are in that same unit.
Nothing here is validated physically: no model, sensor or instrument is assumed, and every result carries
CAL_LABEL. Units are checked against unit_conversion_lab.UNITS.
"""
import hashlib, json, math
from dataclasses import dataclass, asdict
import numpy as np
from unit_conversion_lab import UNITS, convert_linear

FORMAT = 1
SENSOR_UNITS = ('V', 'mV', 'counts')
ORIGINS = ('declarada', 'folha_de_dados', 'certificado_de_calibracao')
CAL_LABEL = 'Calibracao informada pelo operador; NAO VALIDADO FISICAMENTE'

def _finite(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x): raise ValueError(f'{name} deve ser numero finito')
    return float(x)

@dataclass(frozen=True)
class Calibration:
    sensitivity: float
    sensor_unit: str
    eng_unit: str
    origin: str
    offset: float = 0.0
    gain: float = 1.0
    volts_per_count: float | None = None
    note: str = ''

    def __post_init__(self):
        s = _finite(self.sensitivity, 'sensitivity'); g = _finite(self.gain, 'gain'); _finite(self.offset, 'offset')
        if s <= 0: raise ValueError('sensitivity deve ser positiva')
        if g <= 0: raise ValueError('gain deve ser positivo')
        if self.sensor_unit not in SENSOR_UNITS: raise ValueError(f'sensor_unit deve ser um de {SENSOR_UNITS}')
        if self.eng_unit not in UNITS: raise ValueError('eng_unit fora da tabela de unidades')
        if self.origin not in ORIGINS: raise ValueError(f'origin deve ser um de {ORIGINS}')
        if self.sensor_unit == 'counts':
            if self.volts_per_count is None or _finite(self.volts_per_count, 'volts_per_count') <= 0: raise ValueError('counts exige volts_per_count positivo e explicito')
        elif self.volts_per_count is not None: raise ValueError('volts_per_count so se aplica a counts')
        if not isinstance(self.note, str) or len(self.note) > 200: raise ValueError('note deve ser texto de ate 200 caracteres')

    def to_dict(self):
        return {'format': FORMAT, **asdict(self)}

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict) or d.get('format') != FORMAT: raise ValueError('formato de calibracao desconhecido')
        fields = {k: v for k, v in d.items() if k != 'format'}
        if set(fields) - set(cls.__dataclass_fields__): raise ValueError('campos desconhecidos na calibracao')
        return cls(**fields)

    def fingerprint(self):
        """SHA-256 of the canonical record: an audit reference, not a signature or proof of origin."""
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class Calibrated:
    values: np.ndarray
    unit: str
    metadata: dict

def apply_calibration(raw, cal, target_unit=None):
    a = np.asarray(raw)
    if np.iscomplexobj(a) or a.ndim != 1 or a.size == 0: raise ValueError('vetor real unidimensional nao vazio exigido')
    a = np.asarray(a, dtype=float)
    if not np.isfinite(a).all(): raise ValueError('entrada nao finita')
    with np.errstate(over='raise', invalid='raise'):
        try:
            x = a * cal.volts_per_count if cal.sensor_unit == 'counts' else a
            x = (x - cal.offset) / cal.gain / cal.sensitivity
        except FloatingPointError as exc: raise ValueError('resultado fora da faixa numerica') from exc
    unit = cal.eng_unit
    if target_unit is not None and target_unit != unit: x = convert_linear(x, unit, target_unit); unit = target_unit
    if not np.isfinite(x).all(): raise ValueError('resultado nao finito')
    return Calibrated(values=x, unit=unit, metadata={'calibration': cal.to_dict(), 'calibration_sha256': cal.fingerprint(), 'validated_physically': False, 'label': CAL_LABEL})
