/* 潞安化工集团 · 22 家单位全量配置（按《潞安化工-产能表》整理）
 * 字段：products=价格监测品种；items=产品/产能(万吨/年)/工艺；raws=主要原料；aux=辅料与催化剂
 * index.html 与 unit.html 引用后会合并进 window.UNITS（同 code 的字段以本文件为准）
 */
window.LUAN_UNITS = {
  "thxcl": {
    "code": "thxcl", "name": "潞安化工集团 · 太化新材料", "short": "太化新材料",
    "subtitle": "化工产品价格看板", "group": "新材料",
    "dataFile": "data.json", "historyFile": "price_history.json",
    "theme": "#1a3c6e", "accent": "#c4a035", "sources": "生意社(100ppi.com)",
    "products": ["己内酰胺", "己二酸", "尼龙6切片", "合成氨", "硝酸", "60%硝酸", "双氧水", "硫酸", "液氨", "硫铵", "液氧", "液氮"],
    "items": [
      { "n": "合成氨", "cap": 40, "p": "卡萨利-煤制合成氨" },
      { "n": "聚酰胺6", "cap": 10, "p": "己内酰胺开环聚合" },
      { "n": "己内酰胺", "cap": 20, "p": "双氧水氨肟化法(HPO法)" },
      { "n": "硫铵", "cap": 32, "p": "中和结晶法" },
      { "n": "己二酸", "cap": 14, "p": "环己烯水合法" },
      { "n": "硫酸", "cap": 24, "p": "硫磺制酸法" },
      { "n": "双氧水", "cap": 24, "p": "蒽醌加氢法" },
      { "n": "硝酸", "cap": 45, "p": "双加压法" }
    ],
    "raws": ["煤", "硫磺", "纯苯", "液氨", "环己烷", "硝酸"],
    "aux": ["蒽醌工作液", "钯催化剂", "脱硫剂", "结晶助剂"]
  },
  "syhg": {
    "code": "syhg", "name": "潞安化工 · 寿阳化工", "short": "寿阳化工",
    "subtitle": "乙二醇价格看板", "group": "煤化工与油品",
    "dataFile": "data-syhg.json", "historyFile": "price_history_syhg.json",
    "theme": "#2f6f4f", "accent": "#b8862f",
    "sources": "生意社(100ppi.com) / 我的钢铁网(mysteel.com)",
    "products": ["乙二醇", "甲醇", "液氨", "液氮", "32%氢氧化钠", "硫酸铵", "硫磺", "液氧", "动力煤"],
    "items": [{ "n": "乙二醇", "cap": 20, "p": "高化学-草酸酯法" }],
    "raws": ["煤", "甲醇", "一氧化碳", "氢气"],
    "aux": ["Pd 催化剂", "亚硝酸甲酯"]
  },
  "mjqj": {
    "code": "mjqj", "name": "潞安化工 · 煤基清洁能源", "short": "煤基清洁能源",
    "subtitle": "煤制油产品价格看板", "group": "煤化工与油品",
    "dataFile": "data-mjqj.json", "historyFile": "price_history_mjqj.json",
    "theme": "#1f5f8b", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["石脑油", "柴油", "液化气", "动力煤", "硫磺", "硫酸铵"],
    "items": [
      { "n": "煤制油品", "cap": 100, "p": "铁基浆态床费托合成(F-T合成)" },
      { "n": "基础油系列", "cap": 35, "p": "费托合成加氢异构化" },
      { "n": "烯烃", "cap": 30, "p": "费托合成分离" }
    ],
    "raws": ["煤", "氧气", "蒸汽", "氢气"],
    "aux": ["铁基催化剂", "分子筛"]
  },
  "tcrj": {
    "code": "tcrj", "name": "潞安化工 · 特种溶剂化学品", "short": "特种溶剂",
    "subtitle": "溶剂油 / NMP 产业链价格看板", "group": "煤化工与油品",
    "dataFile": "data-tcrj.json", "historyFile": "price_history_tcrj.json",
    "theme": "#6b4a8f", "accent": "#cfa64a", "sources": "生意社(100ppi.com)",
    "products": ["N-甲基吡咯烷酮", "甲醇"],
    "items": [{ "n": "溶剂油", "cap": 20, "p": "费托合成(F-T合成)分馏" }],
    "raws": ["费托油", "甲醇", "γ-丁内酯", "甲胺"],
    "aux": ["加氢催化剂"]
  },
  "lajh": {
    "code": "lajh", "name": "潞安化工 · 潞安焦化", "short": "潞安焦化",
    "subtitle": "焦化与化产回收价格看板", "group": "焦化",
    "dataFile": "data-lajh.json", "historyFile": "price_history_lajh.json",
    "theme": "#7a4a28", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["焦炭", "炼焦煤", "煤焦油", "硫酸铵", "硫磺", "甲醇"],
    "items": [{ "n": "焦炭", "cap": 140, "p": "6.25米2×60孔捣固焦炉炼焦工艺" }],
    "raws": ["炼焦煤", "动力煤"],
    "aux": ["脱硫剂", "焦油渣处理剂"]
  },
  "tj": {
    "code": "tj", "name": "潞安化工 · 天脊集团", "short": "天脊集团",
    "subtitle": "硝酸磷肥与硝基化工价格看板", "group": "化肥",
    "dataFile": "data-tj.json", "historyFile": "price_history_tj.json",
    "theme": "#a34a2a", "accent": "#d8b25a", "sources": "生意社(100ppi.com)",
    "products": ["硝酸", "硝酸铵", "尿素", "液氨", "硫酸", "磷酸", "磷酸一铵"],
    "items": [
      { "n": "合成氨", "cap": 45, "p": "卡萨利-煤制合成氨" },
      { "n": "硝酸", "cap": 108, "p": "双加压法" },
      { "n": "硝酸磷肥", "cap": 90, "p": "冷冻结晶硝酸钙法" },
      { "n": "硝铵", "cap": 40, "p": "中和法造粒工艺" },
      { "n": "苯胺", "cap": 26, "p": "硝基苯催化加氢法" }
    ],
    "raws": ["煤", "磷矿", "纯苯", "液氨", "硝酸"],
    "aux": ["硝酸铵催化剂", "硫酸", "脱硫剂"]
  },
  "fxqj": {
    "code": "fxqj", "name": "潞安化工 · 丰喜泉稷", "short": "丰喜泉稷",
    "subtitle": "焦炉煤气制尿素价格看板", "group": "化肥",
    "dataFile": "data-fxqj.json", "historyFile": "price_history_fxqj.json",
    "theme": "#2a6f6a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["尿素", "液化天然气", "液氨", "动力煤", "硫酸铵"],
    "items": [
      { "n": "合成氨", "cap": 30, "p": "河北正元煤/焦炉煤气制合成氨" },
      { "n": "尿素", "cap": 52, "p": "卡邦二氧化碳汽提法" }
    ],
    "raws": ["煤", "焦炉煤气", "二氧化碳"],
    "aux": ["合成氨催化剂", "尿素助剂"]
  },
  "fxpl": {
    "code": "fxpl", "name": "潞安化工 · 丰喜平陆", "short": "丰喜平陆",
    "subtitle": "碳铵 / 三聚氰胺价格看板", "group": "化肥",
    "dataFile": "data-fxpl.json", "historyFile": "price_history_fxpl.json",
    "theme": "#3f6b3a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["三聚氰胺", "尿素", "动力煤"],
    "items": [
      { "n": "合成氨", "cap": 8, "p": "南京国昌/湖南安淳煤制合成氨" },
      { "n": "碳铵", "cap": 30, "p": "三氨联产工艺" },
      { "n": "三聚氰胺", "cap": 6.8, "p": "加压气相淬冷法" },
      { "n": "乌洛托品", "cap": 3, "p": "甲醛氨化气相法" }
    ],
    "raws": ["煤", "液氨", "二氧化碳", "甲醛"],
    "aux": ["合成氨催化剂", "三聚氰胺催化剂"]
  },
  "fxly": {
    "code": "fxly", "name": "潞安化工 · 丰喜临猗", "short": "丰喜临猗",
    "subtitle": "尿素 / 甲醇 / 三聚氰胺价格看板", "group": "化肥",
    "dataFile": "data-fxly.json", "historyFile": "price_history_fxly.json",
    "theme": "#4a6d8c", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["尿素", "甲醇", "三聚氰胺", "动力煤"],
    "items": [
      { "n": "合成氨", "cap": 54, "p": "湖南安淳煤制合成氨" },
      { "n": "尿素", "cap": 72, "p": "二氧化碳汽提法/水溶液全循环法" },
      { "n": "甲醇", "cap": 20, "p": "湖南安淳煤制甲醇" },
      { "n": "三聚氰胺", "cap": 10, "p": "加压气相淬冷法" }
    ],
    "raws": ["煤", "二氧化碳", "甲醇"],
    "aux": ["合成氨催化剂", "甲醇催化剂", "三聚氰胺催化剂"]
  },
  "zyqn": {
    "code": "zyqn", "name": "潞安化工 · 正元氢能", "short": "正元氢能",
    "subtitle": "合成氨 / 尿素 / 氢气价格看板", "group": "化肥",
    "dataFile": "data-zyqn.json", "historyFile": "price_history_zyqn.json",
    "theme": "#2f5f7a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["液氨", "尿素", "动力煤", "硫磺"],
    "items": [
      { "n": "合成氨", "cap": 60, "p": "正元煤制合成氨法" },
      { "n": "尿素", "cap": 80, "p": "二氧化碳汽提法" }
    ],
    "raws": ["煤", "二氧化碳"],
    "aux": ["合成氨催化剂", "尿素助剂"]
  },
  "hthg": {
    "code": "hthg", "name": "潞安化工 · 恒通化工", "short": "恒通化工",
    "subtitle": "氯碱 / PVC / 双氧水价格看板", "group": "氯碱",
    "dataFile": "data-hthg.json", "historyFile": "price_history_hthg.json",
    "theme": "#8c4a5f", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["烧碱", "PVC树脂SG5", "双氧水", "甲醇", "动力煤"],
    "items": [
      { "n": "烧碱", "cap": 40, "p": "离子膜电解法" },
      { "n": "聚氯乙烯", "cap": 30, "p": "乙烯氧氯化法" },
      { "n": "烯烃", "cap": 30, "p": "甲醇制烯烃(MTO)" },
      { "n": "双氧水", "cap": 20, "p": "蒽醌法" },
      { "n": "三氯化磷", "cap": 8, "p": "黄磷氯化法" }
    ],
    "raws": ["原盐", "乙烯", "甲醇", "黄磷", "氯气", "氢气"],
    "aux": ["离子膜", "氧氯化催化剂", "蒽醌工作液"]
  },
  "qlyh": {
    "code": "qlyh", "name": "潞安化工 · 齐鲁一化", "short": "齐鲁一化",
    "subtitle": "辛醇 / 异丁醛价格看板", "group": "精细化工",
    "dataFile": "data-qlyh.json", "historyFile": "price_history_qlyh.json",
    "theme": "#6b5f3a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["尿素", "动力煤"],
    "items": [
      { "n": "辛醇", "cap": 21, "p": "丙烯羰基合成法" },
      { "n": "异丁醛", "cap": 3.5, "p": "丙烯羰基合成法" }
    ],
    "raws": ["丙烯", "合成气", "氢气"],
    "aux": ["铑催化剂", "三苯基膦配体"]
  },
  "ty": {
    "code": "ty", "name": "潞安化工 · 碳一公司", "short": "碳一公司",
    "subtitle": "费托烷烃 / 聚α烯烃产能看板", "group": "煤化工与油品",
    "dataFile": "data-ty.json", "historyFile": "price_history_ty.json",
    "theme": "#37527a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": [],
    "items": [
      { "n": "费托合成烷烃", "cap": 3, "p": "费托合成(F-T合成)" },
      { "n": "聚α烯烃", "cap": 2.3, "p": "α-烯烃齐聚（三氯化铝/茂金属）" }
    ],
    "raws": ["费托油", "α-烯烃", "氢气"],
    "aux": ["三氯化铝", "茂金属催化剂"]
  },
  "jl": {
    "code": "jl", "name": "潞安化工 · 精蜡公司", "short": "精蜡公司",
    "subtitle": "费托蜡 / 氯化石蜡产能看板", "group": "煤化工与油品",
    "dataFile": "data-jl.json", "historyFile": "price_history_jl.json",
    "theme": "#5a6b3a", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": [],
    "items": [
      { "n": "费托蜡", "cap": 12, "p": "分子蒸馏" },
      { "n": "氯化石蜡", "cap": 3, "p": "光氯化法连续生产工艺" },
      { "n": "氧化蜡", "cap": 0.8, "p": "费托蜡催化氧化法" }
    ],
    "raws": ["费托蜡", "液氯", "空气"],
    "aux": ["光氯化引发剂", "氧化催化剂"]
  },
  "td": {
    "code": "td", "name": "潞安化工 · 天达公司", "short": "天达公司",
    "subtitle": "航空煤油 / 高密油产能看板", "group": "煤化工与油品",
    "dataFile": "data-td.json", "historyFile": "price_history_td.json",
    "theme": "#33596b", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": [],
    "items": [
      { "n": "高密油", "cap": 2, "p": "双环戊二烯两步合成挂式四氢双环戊二烯" },
      { "n": "航空煤油", "cap": 20, "p": "费托油品调和" }
    ],
    "raws": ["双环戊二烯", "费托油", "氢气"],
    "aux": ["加氢催化剂", "抗氧剂"]
  },
  "thl": {
    "code": "thl", "name": "潞安化工 · 太行润滑油", "short": "太行润滑油",
    "subtitle": "润滑油调和产能看板", "group": "煤化工与油品",
    "dataFile": "data-thl.json", "historyFile": "price_history_thl.json",
    "theme": "#4b5a70", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": [],
    "items": [{ "n": "润滑油", "cap": 5, "p": "费托合成基础油自动调和" }],
    "raws": ["基础油", "添加剂"],
    "aux": ["抗磨剂", "黏度指数改进剂", "抗氧剂"]
  },
  "ys": {
    "code": "ys", "name": "潞安化工 · 羿神能源", "short": "羿神能源",
    "subtitle": "焦炭与化产价格看板", "group": "焦化",
    "dataFile": "data-ys.json", "historyFile": "price_history_ys.json",
    "theme": "#7d4a28", "accent": "#d8b25a", "sources": "生意社(100ppi.com)",
    "products": ["焦炭", "炼焦煤", "煤焦油", "硫酸铵"],
    "items": [{ "n": "焦炭", "cap": 150, "p": "5.5米2×75孔捣固焦炉炼焦工艺" }],
    "raws": ["炼焦煤", "动力煤"],
    "aux": ["脱硫剂", "焦油渣处理剂"]
  },
  "mjjx": {
    "code": "mjjx", "name": "潞安化工 · 煤基精细化学品", "short": "煤基精细化学品",
    "subtitle": "焦炉气制合成氨产能看板", "group": "化肥",
    "dataFile": "data-mjjx.json", "historyFile": "price_history_mjjx.json",
    "theme": "#3d6b5c", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["液氨"],
    "items": [{ "n": "合成氨", "cap": 12, "p": "湖南安淳-焦炉气制合成氨" }],
    "raws": ["焦炉气", "煤"],
    "aux": ["合成氨催化剂", "脱硫剂"]
  },
  "mjhy": {
    "code": "mjhy", "name": "潞安化工 · 煤基合成油", "short": "煤基合成油",
    "subtitle": "合成氨 / 尿素价格看板", "group": "化肥",
    "dataFile": "data-mjhy.json", "historyFile": "price_history_mjhy.json",
    "theme": "#2b5f75", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["液氨", "尿素", "动力煤"],
    "items": [
      { "n": "合成氨", "cap": 18, "p": "卡萨利-煤制合成氨" },
      { "n": "尿素", "cap": 30, "p": "卡邦二氧化碳汽提法" }
    ],
    "raws": ["煤", "二氧化碳"],
    "aux": ["合成氨催化剂", "尿素助剂"]
  },
  "fxff": {
    "code": "fxff", "name": "潞安化工 · 丰喜复肥", "short": "丰喜复肥",
    "subtitle": "复合肥产能看板", "group": "化肥",
    "dataFile": "data-fxff.json", "historyFile": "price_history_fxff.json",
    "theme": "#4a6d45", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": [],
    "items": [{ "n": "复合肥", "cap": 30, "p": "高塔造粒" }],
    "raws": ["尿素", "磷酸一铵", "氯化钾", "硫酸钾"],
    "aux": ["包膜剂", "防结块剂"]
  },
  "fxhg": {
    "code": "fxhg", "name": "潞安化工 · 丰喜化工", "short": "丰喜化工",
    "subtitle": "环己酮 / 己二酸 / 硝酸价格看板", "group": "精细化工",
    "dataFile": "data-fxhg.json", "historyFile": "price_history_fxhg.json",
    "theme": "#6b5470", "accent": "#c9a227", "sources": "生意社(100ppi.com)",
    "products": ["硝酸"],
    "items": [
      { "n": "环己酮", "cap": 6.5, "p": "环己烷氧化脱氢法" },
      { "n": "己二酸", "cap": 7, "p": "环己烷硝酸氧化法" },
      { "n": "硝酸", "cap": 15, "p": "双加压法" }
    ],
    "raws": ["纯苯", "氢气", "环己烷", "硝酸"],
    "aux": ["钯催化剂", "脱氢催化剂"]
  },
  "xjgt": {
    "code": "xjgt", "name": "潞安化工 · 新疆国泰新华", "short": "国泰新华",
    "subtitle": "电石 / BDO / PTMEG 产能看板", "group": "精细化工",
    "dataFile": "data-xjgt.json", "historyFile": "price_history_xjgt.json",
    "theme": "#8c5a2a", "accent": "#d8b25a", "sources": "生意社(100ppi.com)",
    "products": ["甲醇"],
    "items": [
      { "n": "电石", "cap": 40, "p": "电热法工艺" },
      { "n": "甲醇", "cap": 20, "p": "南京南昌煤制甲醇" },
      { "n": "BDO", "cap": 20, "p": "炔醛法(Reppe法)" },
      { "n": "PTMEG", "cap": 6, "p": "醋酐醇解法" }
    ],
    "raws": ["石灰石", "兰炭", "煤", "乙炔", "甲醛", "醋酐"],
    "aux": ["电极糊", "炔化催化剂"]
  }
};