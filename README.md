# 中证银行 × 中证1000 相关性与涨跌关系分析

一个基于 GitHub Pages 的静态分析网页，观察中证银行指数（399986）与中证1000（000852）的日收益相关性、涨跌同步率、条件概率、风格轮动与年度表现。

## 文件说明

- `index.html`：分析页面，包含 7 组图表与动态结论；净值走势与相对强弱支持鼠标滚轮缩放、底部滑块自由选取区间，缩放后自动以当前区间起点重新归一化为 100；滚动相关性窗口切换会实时显示当前窗口天数
- `data.js`：由更新脚本生成的指数日收盘数据（页面直接读取）
- `echarts.min.js`：本地图表库，页面可离线运行
- `update_data.py`：数据抓取与对齐脚本
- `.github/workflows/daily-update.yml`：每日自动更新工作流

## 数据口径

- 指数：中证银行 399986、中证1000 000852
- 频率：日线收盘价，不复权
- 主数据源：东方财富行情接口（对应 `https://quote.eastmoney.com/zs399986.html`、`https://quote.eastmoney.com/zs000852.html`）
- 备用源：新浪财经同指数日线；主源失败时两个品种统一回退，避免口径混用
- 对齐方式：取两个指数共同交易日期的交集
- 收益率：`r_t = C_t / C_{t-1} - 1`

## 每日自动更新

GitHub Actions 每天 UTC 08:30（北京时间 16:30）运行 `update_data.py`，若 `data.js` 有变化则自动提交推送。也可在 Actions 页面手动触发 `workflow_dispatch`。

## 本地更新

```bash
python update_data.py
```

若本机无法访问东方财富接口，可强制使用备用源：

```bash
PREFER_SINA=1 python update_data.py
```

然后用浏览器打开 `index.html` 即可查看。

## 发布到 GitHub Pages

1. 新建仓库（例如 `bank-corr-monitor`），把本目录文件推送到 `main` 分支
2. 仓库 Settings → Pages → Source 选择 `Deploy from a branch` → `main` / `/root`
3. 访问 `https://<用户名>.github.io/<仓库名>/`

> 页面仅用于数据观察，不构成投资建议。
