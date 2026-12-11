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
      '乙二醇优级品', '乙二醇合格品', '甲醇', '液氨', '液氮',
      '32%氢氧化钠', '硫酸铵', '硫磺', '液氧', '动力煤'
    ]
  }
};

/* 取当前页面单位（?u=xxx），非法或缺失时回退到 thxcl */
window.getCurrentUnit = function () {
  var code = new URLSearchParams(location.search).get('u') || 'thxcl';
  return window.UNITS[code] || window.UNITS.thxcl;
};