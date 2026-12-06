"""数据协调器: 调水务接口解析账单."""
from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta

import aiohttp

from homeassistant.core import HomeAssistant, callback

from .const import WATER_API_URL, QUERY_VALUE, SCAN_INTERVAL_HOURS

_LOGGER = logging.getLogger(__name__)


def _ym_range() -> tuple[str, str]:
    """结束当月, 往前推 12 个月."""
    now = date.today()
    end = f"{now.year}.{now.month:02d}"
    start_d = date(now.year, now.month, 1) - timedelta(days=366)
    start = f"{start_d.year}.{start_d.month:02d}"
    return start, end


class ShuiFeiCoordinator:
    """拉取并解析水务账单."""

    def __init__(self, hass: HomeAssistant):
        self.hass = hass
        self.data: dict = {
            "balance": None, "total_owe": None, "owe_month": None,
            "water": None, "sewage": None, "tax": None,
            "rubbish": None, "water_tons": None,
            "update_time": None, "online": False,
        }
        self._session = aiohttp.ClientSession()

    async def async_tick(self, now=None):
        await self.async_refresh()

    async def async_refresh(self):
        try:
            await self._fetch()
            self.data["online"] = True
        except Exception as err:
            _LOGGER.error("水费采集失败: %s", err)
            self.data["online"] = False
        # 通知传感器更新
        for update in getattr(self, "_listeners", []):
            try:
                update()
            except Exception:
                pass

    def add_listener(self, cb):
        if not hasattr(self, "_listeners"):
            self._listeners = []
        self._listeners.append(cb)

    async def _fetch(self):
        start, end = _ym_range()
        payload = {
            "id": "4YA45Q",
            "param": {"in_json": {
                "body": {
                    "queryType": "0",
                    "queryValue": QUERY_VALUE,
                    "endYm": end,
                    "bgnYm": start,
                },
                "head": {"servCode": "200005", "version": "1.0.1"},
            }},
        }
        headers = {
            "Content-Type": "application/json",
            "Origin": "http://wechat2.0.ruiscloud.com",
            "Referer": "http://wechat2.0.ruiscloud.com",
            "User-Agent": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) "
                           "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
                           "MicroMessenger/8.0.75(0x18004b57) NetType/WIFI"),
        }
        async with self._session.post(
                WATER_API_URL, data=json.dumps(payload), headers=headers,
                timeout=aiohttp.ClientTimeout(total=20)) as resp:
            raw = await resp.json(content_type=None)

        body = (raw.get("data") or {}).get("body") or {}
        bill_list = body.get("reclist") or []

        def fix(n):
            return round(float(n or 0), 2)

        balance = fix(body.get("misaving", 0))
        owe = 0.0
        owe_month = "无欠费"
        water = sewage = tax = rubbish = tons = 0.0
        for item in bill_list:
            if item.get("rlpaidflag") == "N":
                owe += fix(item.get("rlje"))
                if owe_month == "无欠费":
                    owe_month = item.get("rlmonth", "")
                for det in item.get("recdetail") or []:
                    name = det.get("piname", "")
                    v = fix(det.get("rdje"))
                    if name == "水费一阶":
                        water += v
                        tons += fix(det.get("rdsl"))
                    elif name == "污水处理费":
                        sewage += v
                    elif name == "水资源税":
                        tax += v
                    elif name == "垃圾处理费":
                        rubbish += v

        self.data.update({
            "balance": balance,
            "total_owe": round(owe, 2),
            "owe_month": owe_month,
            "water": round(water, 2),
            "sewage": round(sewage, 2),
            "tax": round(tax, 2),
            "rubbish": round(rubbish, 2),
            "water_tons": round(tons, 2),
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        _LOGGER.info("水费采集成功: 余额=%s 待缴=%s", balance, self.data["total_owe"])
