# 家庭水费账单 Home Assistant 集成

水务局月度账单接口直连，每天自动查询一次，无需 token、不依赖 MQTT / Node-RED。

## 功能
- 账户余额 / 水费总待缴金额 / 欠费月份
- 欠费分项: 水费一阶、污水处理费、水资源税、垃圾处理费、欠费用水量
- 上次查询时间(带时间戳, 可看历史)

## 安装
1. 拷贝 custom_components/shuifei 到 HA config/custom_components/
2. configuration.yaml 加一行: shuifei:
3. 重启 HA, 自动出现「家庭水费账单」设备

## 修改户号
编辑 const.py 里的 QUERY_VALUE。

## 接口协议
POST http://<水务IP>/adsWeChat/pt.action, body 见 coordinator.py (servCode 200005, queryValue=户号, bgnYm/endYm 起止年月)。响应 data.body.reclist[]: rlpaidflag N=未缴, rlje=金额, recdetail[].piname=费用名, misaving=余额。
