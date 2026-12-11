# 潞安化工集团 · 化工产品价格看板

潞安化工集团旗下 12 家单位的主要产品、原料与副产品价格看板，每日自动更新，支持每张卡片查看历史趋势、按月回看，以及同行业厂区运行情况对照。

## 访问地址

**当前地址**

```
https://wangjiayijia1.github.io/luan/index.html
```

末尾的 `index.html` 可以省略，效果一样：

```
https://wangjiayijia1.github.io/luan/
```

**说明**：GitHub Pages 的地址由「账号名 + 仓库名」决定，形如 `https://账号名.github.io/仓库名/`。想缩短地址，见文末「缩短访问地址」。

## 页面结构

```
https://wangjiayijia1.github.io/luan/          → 入口页（单位卡片列表）
https://wangjiayijia1.github.io/luan/unit.html?u=thxcl   → 太化新材料看板
https://wangjiayijia1.github.io/luan/unit.html?u=syhg    → 寿阳化工看板
```

每个单位看板包含两块：**价格总览**（产品 / 原料 / 中间体分区卡片、涨跌概览、同行厂区对照）与**公告 / 市场要闻**（装置检修、安全事故、市场动态、政策法规，可按分类筛选）。

## 已接入单位

| 单位 | 参数 | 主要监测品种 |
|---|---|---|
| 太化新材料 | `thxcl` | 己内酰胺、己二酸、尼龙6切片、合成氨、硝酸、60%硝酸、双氧水、硫酸、液氨、硫铵、液氧、液氮 |
| 寿阳化工 | `syhg` | 乙二醇、甲醇、液氨、液氮、32%氢氧化钠、硫酸铵、硫磺、液氧、动力煤 |
| 煤基清洁能源 | `mjqj` | 石脑油、柴油、液化气、动力煤、硫磺、硫酸铵 |
| 特种溶剂化学品 | `tcrj` | 甲基吡咯烷酮（NMP）、甲醇 |
| 潞安焦化 | `lajh` | 焦炭、炼焦煤、煤焦油、硫酸铵、硫磺、甲醇 |
| 天脊集团 | `tj` | 硝酸、硝酸铵、尿素、液氨、硫酸、磷酸、磷酸一铵 |
| 丰喜泉稷 | `fxqj` | 尿素、液化天然气、液氨、动力煤、硫酸铵 |
| 丰喜平陆 | `fxpl` | 三聚氰胺、尿素、动力煤 |
| 丰喜临猗 | `fxly` | 尿素、甲醇、三聚氰胺、动力煤 |
| 正元氢能 | `zyqn` | 液氨、尿素、动力煤、硫磺 |
| 恒通化工 | `hthg` | 烧碱、PVC（SG5）、双氧水、甲醇、动力煤 |
| 齐鲁一化 | `qlyh` | 尿素、动力煤 |

## 数据来源

- 化工品基准价：生意社（100ppi.com）
- 工业气体区域价（液氧 / 液氮）：我的钢铁网（mysteel.com），按省报价
- 新闻资讯：生意社化工频道与各品种新闻页，按当前单位品种做相关性过滤

价格仅供参考，不构成交易依据。基准价为全国综合口径，除工业气体外不区分地区成交价。

## 自动更新

- GitHub Actions 每天**北京时间 08:00** 运行一次（`.github/workflows/update-prices.yml`）
- 依次抓取 12 家单位，生成各自的数据文件与历史文件后统一提交
- 也可手动触发：仓库 **Actions → Update Prices → Run workflow**
- 需要仓库 **Settings → Actions → Workflow permissions** 设为 **Read and write permissions**，否则无法自动提交

## 目录结构

```
├── index.html                 # 入口页（单位卡片；单位配置已内联）
├── unit.html                  # 通用看板（?u=参数切换单位）
├── fetch_prices.py            # 抓取与生成脚本（支持 --unit）
├── data.json                  # 太化新材料数据
├── data-<单位>.json           # 其余 11 家单位数据
├── price_history*.json        # 各单位每日历史价格
├── assets/
│   ├── huagonglogo.png        # 集团 logo（透明底）
│   ├── favicon.ico / *.png    # 站点图标
│   ├── bg/                    # 首页轮播背景图（webp）
│   └── units.js               # 旧版单位配置（已内联进 HTML，保留兼容）
├── manifest.json / sw.js      # PWA 清单与离线缓存
├── test_mysteel.py            # mysteel 连通性测试脚本
└── .github/workflows/update-prices.yml
```

## 本地预览

```bash
python -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765/index.html
```

本地抓取数据：

```bash
python fetch_prices.py --unit thxcl     # 太化新材料
python fetch_prices.py --unit syhg      # 寿阳化工
```

（不带 `--unit` 时默认抓取太化新材料。）

## 访问地址的由来

GitHub Pages 地址固定为 `https://账号名.github.io/仓库名/`。仓库名已从中改短为 `luan`，因此地址是：

```
https://wangjiayijia1.github.io/luan/
```

还可以更短的两条路：

1. **仓库改名为 `wangjiayijia1.github.io`**（免费、最短）
   仓库 **Settings → Repository name** 改成 `wangjiayijia1.github.io`，等 1–2 分钟 Pages 重新发布，地址变成 `https://wangjiayijia1.github.io/`。
2. **自定义域名**（最好记，需购买域名）
   买好域名后在 Pages 里填 Custom domain，并在 DNS 加 CNAME 指向 `wangjiayijia1.github.io`，仓库根目录放一个 `CNAME` 文件，地址即为 `https://你的域名/`。

账号名 `wangjiayijia1` 无法单独缩短（除非改 GitHub 用户名，会影响所有仓库）。改仓库名后，上面的访问地址请同步替换；页面内均为相对路径，代码不需要改动。