"""家庭水费传感器."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorEntity, SensorDeviceClass, SensorStateClass,
)
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN, SCAN_INTERVAL_HOURS

SENSORS = [
    ("shui_fei_zong_dai_jiao_jin_e", "水费总待缴金额", "total_owe", "¥", None),
    ("qian_fei_yue_fen", "欠费月份", "owe_month", None, None),
    ("zhang_hu_yu_e", "账户余额", "balance", "¥", None),
    ("qian_fei_shui_fei_yi_jie", "欠费-水费一阶", "water", "¥", None),
    ("qian_fei_wu_shui_chu_li_fei", "欠费-污水处理费", "sewage", "¥", None),
    ("qian_fei_shui_zi_yuan_shui", "欠费-水资源税", "tax", "¥", None),
    ("qian_fei_la_ji_chu_li_fei", "欠费-垃圾处理费", "rubbish", "¥", None),
    ("qian_fei_yong_shui_liang", "欠费用水量", "water_tons", "吨", None),
    ("geng_xin_shi_jian", "上次查询时间", "update_time", None, None),
]


class ShuiFeiBase(SensorEntity):
    """共用基类: 设备信息与可用性."""
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry_id):
        self.coordinator = coordinator
        self._entry_id = entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "jia_ting_shui_fei_zhang_dan")},
            name="家庭水费账单",
            manufacturer="水务局",
            model="月度账单查询",
        )

    @property
    def available(self) -> bool:
        return bool(self.coordinator.data.get("online"))

    def _add_listener(self):
        if not hasattr(self.coordinator, "_listeners"):
            self.coordinator._listeners = []
        self.coordinator._listeners.append(self.schedule_update_ha_state)


class ShuiFeiSensor(ShuiFeiBase):
    """普通字段传感器."""

    def __init__(self, coordinator, entry_id, unique, name, key, unit):
        ShuiFeiBase.__init__(self, coordinator, entry_id)
        self._attr_unique_id = f"shuifei_{unique}"
        self._attr_name = name
        if unit:
            self._attr_native_unit_of_measurement = unit
        self._key = key
        self._add_listener()

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)


class ShuiFeiUpdateSensor(ShuiFeiBase):
    """上次查询时间(带时间戳)."""
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, entry_id):
        ShuiFeiBase.__init__(self, coordinator, entry_id)
        self._attr_unique_id = "shuifei_geng_xin_shi_jian"
        self._attr_name = "上次查询时间"
        self._add_listener()

    @property
    def native_value(self):
        from datetime import datetime
        from homeassistant.util import dt as dt_util
        raw = self.coordinator.data.get("update_time")
        if raw:
            dt = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S")
            return dt_util.as_local(dt.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE))
        return None


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entry_id = entry.entry_id
    entities = [ShuiFeiUpdateSensor(coordinator, entry_id)]
    for unique, name, key, unit, _cls in SENSORS:
        entities.append(ShuiFeiSensor(coordinator, entry_id, unique, name, key, unit))
    async_add_entities(entities)
