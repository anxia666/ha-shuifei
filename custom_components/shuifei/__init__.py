"""家庭水费账单集成: 水务局接口直连, 每天 7:00 自动查询."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN, PLATFORMS
from .coordinator import ShuiFeiCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """YAML 兼容: shuifei: 空配置即可用. 同时自动创建 config entry."""
    hass.data.setdefault(DOMAIN, {})

    # YAML 模式下没有 config entry, 自动补一个(幂等)
    from homeassistant.config_entries import SOURCE_IMPORT
    existing = [
        e for e in hass.config_entries.async_entries(DOMAIN)
    ]
    if not existing:
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN, context={"source": SOURCE_IMPORT}, data={}
            )
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """加载集成: 建协调器, 注册传感器, 定时刷新."""
    hass.data.setdefault(DOMAIN, {})
    coordinator = ShuiFeiCoordinator(hass)
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # 实体注册后再拉数据: 1分钟后首刷, 之后每24h
    entry.async_on_unload(
        async_track_time_interval(hass, coordinator.async_tick, timedelta(hours=24))
    )
    entry.async_on_unload(
        async_track_time_interval(hass, coordinator.async_tick, timedelta(minutes=1))
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload
