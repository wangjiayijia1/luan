/*
 * 单位配置表 — 新增单位时只需在这里加一条
 * dataFile / historyFile 对应仓库根目录的数据文件
 */
window.UNITS = {
  thxcl: {
    code: 'thxcl',
    name: '潞安化工集团 · 太化新材料',
    short: '太化新材料',
    subtitle: '化工产品价格看板',
    dataFile: 'data.json',
    historyFile: 'price_history.json',
    theme: '#1a3c6e',
    accent: '#c4a035',
    sources: '生意社(100ppi.com)',
    products: [
      '己内酰胺', '己二酸', '尼龙6切片', '合成氨', '硝酸', '60%硝酸',
      '双氧水', '硫酸', '液氨', '硫铵', '液氧', '液氮'
    ]
  },
  syhg: {
    code: 'syhg',
    name: '寿阳化工',
    short: '寿阳化工',
    subtitle: '化工产品价格看板',
    dataFile: 'data-syhg.json',
    historyFile: 'price_history_syhg.json',
    theme: '#2f6f4f',
    accent: '#b8862f',
    sources: '生意社(100ppi.com) / 我的钢铁网(mysteel.com)',
    products: [
      '乙二醇', '甲醇', '液氨', '液氮',
      '32%氢氧化钠', '硫酸铵', '硫磺', '液氧', '动力煤'
    ]
  },
  mjqj: {
    code: 'mjqj',
    name: '潞安化工 · 煤基清洁能源',
    short: '煤基清洁能源',
    subtitle: '煤制油产品价格看板',
    dataFile: 'data-mjqj.json',
    historyFile: 'price_history_mjqj.json',
    theme: '#1f5f8b',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: [
      '石脑油', '柴油', '液化气',
      '动力煤', '硫磺', '硫酸铵'
    ]
  },
  tcrj: {
    code: 'tcrj',
    name: '潞安化工 · 特种溶剂化学品',
    short: '特种溶剂',
    subtitle: 'NMP 产业链价格看板',
    dataFile: 'data-tcrj.json',
    historyFile: 'price_history_tcrj.json',
    theme: '#6b4a8f',
    accent: '#cfa64a',
    sources: '生意社(100ppi.com)',
    products: [
      'N-甲基吡咯烷酮', '甲醇'
    ]
  },
  lajh: {
    code: 'lajh',
    name: '潞安化工 · 潞安焦化',
    short: '潞安焦化',
    subtitle: '焦化与化产回收价格看板',
    dataFile: 'data-lajh.json',
    historyFile: 'price_history_lajh.json',
    theme: '#7a4a28',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: [
      '焦炭', '炼焦煤', '煤焦油',
      '硫酸铵', '硫磺', '甲醇'
    ]
  },
  tj: {
    code: 'tj',
    name: '潞安化工 · 天脊集团',
    short: '天脊集团',
    subtitle: '硝酸磷肥与硝基化工价格看板',
    dataFile: 'data-tj.json',
    historyFile: 'price_history_tj.json',
    theme: '#a34a2a',
    accent: '#d8b25a',
    sources: '生意社(100ppi.com)',
    products: [
      '硝酸', '硝酸铵', '尿素',
      '液氨', '硫酸', '磷酸', '磷酸一铵'
    ]
  },
  fxqj: {
    code: 'fxqj',
    name: '潞安化工 · 丰喜泉稷',
    short: '丰喜泉稷',
    subtitle: '焦炉煤气制尿素 / LNG 价格看板',
    dataFile: 'data-fxqj.json',
    historyFile: 'price_history_fxqj.json',
    theme: '#2a6f6a',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['尿素', '液化天然气', '液氨', '动力煤', '硫酸铵']
  },
  fxpl: {
    code: 'fxpl',
    name: '潞安化工 · 丰喜平陆',
    short: '丰喜平陆',
    subtitle: '三聚氰胺 / 尿素价格看板',
    dataFile: 'data-fxpl.json',
    historyFile: 'price_history_fxpl.json',
    theme: '#3f6b3a',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['三聚氰胺', '尿素', '动力煤']
  },
  fxly: {
    code: 'fxly',
    name: '潞安化工 · 丰喜临猗',
    short: '丰喜临猗',
    subtitle: '尿素 / 甲醇 / 三聚氰胺价格看板',
    dataFile: 'data-fxly.json',
    historyFile: 'price_history_fxly.json',
    theme: '#4a6d8c',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['尿素', '甲醇', '三聚氰胺', '动力煤']
  },
  zyqn: {
    code: 'zyqn',
    name: '潞安化工 · 正元氢能',
    short: '正元氢能',
    subtitle: '合成氨 / 尿素 / 氢气价格看板',
    dataFile: 'data-zyqn.json',
    historyFile: 'price_history_zyqn.json',
    theme: '#2f5f7a',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['液氨', '尿素', '动力煤', '硫磺']
  },
  hthg: {
    code: 'hthg',
    name: '潞安化工 · 恒通化工',
    short: '恒通化工',
    subtitle: '氯碱 / PVC / 双氧水价格看板',
    dataFile: 'data-hthg.json',
    historyFile: 'price_history_hthg.json',
    theme: '#8c4a5f',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['烧碱', 'PVC树脂SG5', '双氧水', '甲醇', '动力煤']
  },
  qlyh: {
    code: 'qlyh',
    name: '潞安化工 · 齐鲁一化',
    short: '齐鲁一化',
    subtitle: '尿素价格看板',
    dataFile: 'data-qlyh.json',
    historyFile: 'price_history_qlyh.json',
    theme: '#6b5f3a',
    accent: '#c9a227',
    sources: '生意社(100ppi.com)',
    products: ['尿素', '动力煤']
  }
};

/* 取当前页面单位（?u=xxx），非法或缺失时回退到 thxcl */
window.getCurrentUnit = function () {
  var code = new URLSearchParams(location.search).get('u') || 'thxcl';
  return window.UNITS[code] || window.UNITS.thxcl;
};