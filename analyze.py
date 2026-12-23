#!/usr/bin/env python3
"""台灣一般旅館/民宿營運報表分析：月度淡旺季 + 鄉鎮比較。
來源：交通部觀光署行政資訊網 ODS（raw/ 內 2019-2026）。
需 pandas + odfpy。重跑：python analyze.py
"""
import json, math, os, re
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
IDS = {
 'hotel': {2026:43044,2025:40647,2024:36800,2023:36820,2022:28050,2021:14757,2020:14758,2019:14759},
 'homestay': {2026:42041,2025:40321,2024:36811,2023:29580,2022:28052,2021:15010,2020:15012,2019:15015},
}
COUNTIES = ['新北市','臺北市','桃園市','臺中市','臺南市','高雄市','宜蘭縣','新竹縣','苗栗縣','彰化縣','南投縣','雲林縣','嘉義縣','屏東縣','臺東縣','花蓮縣','澎湖縣','基隆市','新竹市','嘉義市','金門縣','連江縣']
TOTAL_NAMES = {'總計','合計','全臺合計','小計'}

def num(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except Exception:
        return None

def header_map(df):
    """找含平均房價的表頭列，回傳 (row_idx, {欄位名: col})"""
    for i, row in df.iterrows():
        vals = [str(v).strip() if pd.notna(v) else '' for v in row]
        if any('平均房價' in v for v in vals) and any(('縣市' in v or '地區名稱' in v or '鄉鎮' in v) for v in vals):
            return i, {v: j for j, v in enumerate(vals) if v}
    return None, {}

def pick(cols, *names):
    for n in names:
        if n in cols: return cols[n]
    for k, j in cols.items():
        if any(n in k for n in names): return j
    return None

def parse_table(df):
    """回傳 list of dicts（每列地區）"""
    hi, cols = header_map(df)
    if hi is None: return []
    name_c = pick(cols, '縣市', '地區名稱', '鄉鎮')
    # 鄉鎮表 name 欄可能是「市區\n鄉鎮」
    for k, j in cols.items():
        if '鄉鎮' in k: name_c = j
    idx = {
        'fill_rate': pick(cols, '填報率'),
        'avg_price': pick(cols, '平均房價'),
        'occupancy_rate': pick(cols, '客房住用率', '住用率'),
        'guests': pick(cols, '住宿人次', '住宿人數'),
        'room_nights_available': pick(cols, '總出租客房數', '可供住用數'),
        'room_nights_occupied': pick(cols, '客房住用數'),
        'properties': pick(cols, '總家數'),
        'operators': pick(cols, '登記經營者小計'),
        'room_revenue': pick(cols, '客房收入', '房租收入'),
    }
    out = []
    for i in range(hi + 1, len(df)):
        row = df.iloc[i]
        name = row[name_c] if name_c is not None else None
        if pd.isna(name) or not str(name).strip(): continue
        rec = {'name': re.sub(r'\(.*\)','',str(name).strip()).strip()}
        for k, j in idx.items():
            rec[k] = num(row[j]) if j is not None else None
        # 旅館新格式無總出租客房數：以住用數/住用率推算（標記 derived）
        if rec['room_nights_available'] is None and rec['room_nights_occupied'] and rec['occupancy_rate']:
            rec['room_nights_available'] = round(rec['room_nights_occupied'] / rec['occupancy_rate'])
        out.append(rec)
    return out

def month_sheets(xl):
    res = {}
    for s in xl.sheet_names:
        m = re.fullmatch(r'(\d{1,2})月?', str(s).strip())
        if m and 1 <= int(m.group(1)) <= 12:
            res[int(m.group(1))] = s
    return res

# ---------- 月度全國 + 縣市2025 ----------
monthly, county2025 = [], []
for typ in ['hotel', 'homestay']:
    for year in range(2019, 2027):
        f = os.path.join(RAW, f'{typ}_{year}.ods')
        xl = pd.ExcelFile(f, engine='odf')
        for month, sh in sorted(month_sheets(xl).items()):
            df = pd.read_excel(f, sheet_name=sh, engine='odf', header=None)
            for rec in parse_table(df):
                if rec['name'] in TOTAL_NAMES:
                    monthly.append({'year': year, 'month': month, 'type': typ,
                        'avg_price': int(round(rec['avg_price'])) if rec['avg_price'] else None,
                        'occupancy_rate': round(rec['occupancy_rate']*100, 2) if rec['occupancy_rate'] is not None else None,
                        'guests': int(rec['guests']) if rec['guests'] else None,
                        'fill_rate': round(rec['fill_rate']*100, 2) if rec['fill_rate'] is not None else None,
                        'room_nights_available': int(rec['room_nights_available']) if rec['room_nights_available'] else None,
                        'room_nights_occupied': int(rec['room_nights_occupied']) if rec['room_nights_occupied'] else None,
                        'properties': int(rec['properties']) if rec['properties'] else None})
                    break
        if year == 2025:
            sh = [s for s in xl.sheet_names if '1-12' in s and '鄉鎮' not in s][0]
            df = pd.read_excel(f, sheet_name=sh, engine='odf', header=None)
            for rec in parse_table(df):
                if rec['name'] in COUNTIES:
                    county2025.append({'type': typ, 'year': 2025, 'county': rec['name'],
                        'avg_price': int(round(rec['avg_price'])) if rec['avg_price'] else None,
                        'occupancy_rate': round(rec['occupancy_rate']*100, 2) if rec['occupancy_rate'] is not None else None,
                        'guests': int(rec['guests']) if rec['guests'] else None,
                        'fill_rate': round(rec['fill_rate']*100, 2) if rec['fill_rate'] is not None else None,
                        'room_nights_available': int(rec['room_nights_available']) if rec['room_nights_available'] else None,
                        'room_nights_occupied': int(rec['room_nights_occupied']) if rec['room_nights_occupied'] else None})

monthly_df = pd.DataFrame(monthly).sort_values(['type','year','month'])
monthly_df.to_csv(os.path.join(BASE, 'monthly_national.csv'), index=False, encoding='utf-8-sig')
county_df = pd.DataFrame(county2025)
county_df.to_csv(os.path.join(BASE, 'county_2025.csv'), index=False, encoding='utf-8-sig')

# ---------- 鄉鎮 2025（兩類皆有明細） ----------
town_rows = []
for typ in ['hotel', 'homestay']:
    f = os.path.join(RAW, f'{typ}_2025.ods')
    xl = pd.ExcelFile(f, engine='odf')
    sh = xl.sheet_names[-1]
    df = pd.read_excel(f, sheet_name=sh, engine='odf', header=None)
    # 逐列掃描：縣市標題列更新 county；表頭列更新欄位對應
    county, cols = None, None
    for i, row in df.iterrows():
        vals = [str(v).strip() if pd.notna(v) else '' for v in row]
        joined = ' '.join(vals)
        for c in COUNTIES:
            if vals and (vals[0] == c or vals[0].startswith(c + ' ') or vals[0].startswith(c + '各')):
                county = c
        if any('平均房價' in v for v in vals):
            cols = {v: j for j, v in enumerate(vals) if v}
            continue
        if cols is None or county is None: continue
        name_c = None
        for k, j in cols.items():
            if '鄉鎮' in k or k in ('縣市', '地區名稱'): name_c = j
        if name_c is None: continue
        name = vals[name_c]
        if not name or name in TOTAL_NAMES or name in COUNTIES: continue
        def g(*names):
            j = pick(cols, *names)
            return num(row[j]) if j is not None else None
        price, occ = g('平均房價'), g('客房住用率', '住用率')
        avail, occupied = g('總出租客房數', '可供住用數'), g('客房住用數')
        if avail is None and occupied and occ:
            avail = round(occupied / occ)
        town_rows.append({'type': typ, 'year': 2025, 'county': county, 'township': name,
            'avg_price': int(round(price)) if price else None,
            'occupancy_rate': round(occ*100, 2) if occ is not None else None,
            'properties': None,
            'operators': int(g('登記經營者小計')) if g('登記經營者小計') else None,
            'rooms': None,
            'room_nights_available': int(avail) if avail else None,
            'room_nights_occupied': int(occupied) if occupied else None,
            'guests': int(g('住宿人次', '住宿人數')) if g('住宿人次', '住宿人數') else None,
            'fill_rate': round(g('填報率')*100, 2) if g('填報率') is not None else None})
town_df = pd.DataFrame(town_rows)
town_df.to_csv(os.path.join(BASE, 'township.csv'), index=False, encoding='utf-8-sig')

# ---------- 統計 ----------
def desc(s):
    s = s.dropna()
    return {'n': int(len(s)), 'mean': round(float(s.mean()), 2), 'median': round(float(s.median()), 2),
            'min': round(float(s.min()), 2), 'max': round(float(s.max()), 2),
            'q1': round(float(s.quantile(.25)), 2), 'q3': round(float(s.quantile(.75)), 2),
            'std': round(float(s.std()), 2)}

stats = {'sources': [], 'monthly': {}, 'seasonality': {}, 'township': {}, 'county_2025': {}, 'eda': {}}
for typ in IDS:
    for y, i in sorted(IDS[typ].items()):
        stats['sources'].append({'type': typ, 'year': y, 'file': f'raw/{typ}_{y}.ods',
            'url': f'https://admin.taiwan.net.tw/fapi/AttFile?type=AttFile&id={i}',
            'bytes': os.path.getsize(os.path.join(RAW, f'{typ}_{y}.ods'))})
stats['source_pages'] = {
 'hotel': 'https://admin.taiwan.net.tw/businessinfo/FilePage?a=9711&P=1',
 'homestay': 'https://admin.taiwan.net.tw/businessinfo/FilePage?a=9969',
 'taiwanstay': 'https://www.taiwanstay.net.tw/TSA/web_page/TSA040400.jsp?type=5'}

NORMAL_YEARS = [2019, 2023, 2024, 2025]
for typ in ['hotel', 'homestay']:
    d = monthly_df[monthly_df.type == typ]
    stats['monthly'][typ] = {'rows': int(len(d)),
        'range': f"{int(d.year.min())}-{int(d[d.year==d.year.min()].month.min()):02d} ~ {int(d.year.max())}-{int(d[d.year==d.year.max()].month.max()):02d}",
        'missing': {c: int(d[c].isna().sum()) for c in d.columns}}
    # 年均
    stats['monthly'][typ]['annual'] = {}
    for y, g in d.groupby('year'):
        w = g.dropna(subset=['avg_price', 'room_nights_occupied'])
        stats['monthly'][typ]['annual'][str(int(y))] = {
            'months': int(len(g)),
            'avg_price_simple_mean': int(round(g.avg_price.mean())),
            'avg_price_weighted_by_occupied_room_nights': int(round((w.avg_price*w.room_nights_occupied).sum()/w.room_nights_occupied.sum())) if len(w) else None,
            'occupancy_mean_pct': round(float(g.occupancy_rate.mean()), 2),
            'fill_rate_mean_pct': round(float(g.fill_rate.mean()), 2) if g.fill_rate.notna().any() else None}
    # 季節性：正常年各曆月（先算每年的月指數=該月/年均*100，再跨年平均）
    dn = d[d.year.isin(NORMAL_YEARS)].copy()
    dn['price_index'] = dn.groupby('year').avg_price.transform(lambda s: s / s.mean() * 100)
    cal = dn.groupby('month').agg(avg_price=('avg_price','mean'), price_index=('price_index','mean'),
                                  occupancy=('occupancy_rate','mean')).round(2)
    hi, lo = int(cal.price_index.idxmax()), int(cal.price_index.idxmin())
    stats['seasonality'][typ] = {
        'normal_years': NORMAL_YEARS,
        'calendar_month': {str(int(m)): {'avg_price': int(round(r.avg_price)), 'price_index': float(r.price_index),
                                         'occupancy_rate': float(r.occupancy)} for m, r in cal.iterrows()},
        'peak_month': hi, 'trough_month': lo,
        'peak_trough_price_gap_twd': int(round(cal.loc[hi,'avg_price'] - cal.loc[lo,'avg_price'])),
        'peak_trough_price_gap_pct_vs_trough': round(float((cal.loc[hi,'avg_price']/cal.loc[lo,'avg_price']-1)*100), 2),
        'peak_trough_index_gap_points': round(float(cal.loc[hi,'price_index']-cal.loc[lo,'price_index']), 2),
        'occupancy_peak_month': int(cal.occupancy.idxmax()), 'occupancy_trough_month': int(cal.occupancy.idxmin()),
        'occupancy_peak_pct': float(cal.occupancy.max()), 'occupancy_trough_pct': float(cal.occupancy.min())}
    # 疫情期
    dp = d[d.year.isin([2020,2021,2022])]
    stats['seasonality'][typ]['pandemic_2020_2022'] = {
        'avg_price_mean': int(round(dp.avg_price.mean())), 'occupancy_mean_pct': round(float(dp.occupancy_rate.mean()), 2),
        'lowest_month': dp.loc[dp.occupancy_rate.idxmin(), ['year','month','avg_price','occupancy_rate']].to_dict()}
    # EDA
    dd = d.dropna(subset=['avg_price','occupancy_rate'])
    stats['eda'][typ] = {'monthly_price': desc(d.avg_price), 'monthly_occupancy': desc(d.occupancy_rate),
        'price_occupancy_pearson_all': round(float(dd.avg_price.corr(dd.occupancy_rate)), 3),
        'price_occupancy_spearman_all': round(float(dd.avg_price.rank().corr(dd.occupancy_rate.rank())), 3),
        'price_occupancy_pearson_normal_years': round(float(dn.avg_price.corr(dn.occupancy_rate)), 3),
        'price_occupancy_spearman_normal_years': round(float(dn.avg_price.rank().corr(dn.occupancy_rate.rank())), 3)}

for typ in ['hotel', 'homestay']:
    t = town_df[(town_df.type == typ) & town_df.avg_price.notna() & (town_df.avg_price > 0)].copy()
    # 小樣本標註：住用客房數（房晚）< 1000 視為小樣本
    t['small_sample'] = t.room_nights_occupied.fillna(0) < 1000
    cols = ['county','township','avg_price','occupancy_rate','room_nights_occupied','room_nights_available','operators','fill_rate','small_sample']
    stats['township'][typ] = {'year': 2025, 'townships_with_price': int(len(t)),
        'townships_total_rows': int(len(town_df[town_df.type == typ])),
        'price_distribution': desc(t.avg_price),
        'top15': t.nlargest(15, 'avg_price')[cols].to_dict('records'),
        'bottom15': t.nsmallest(15, 'avg_price')[cols].to_dict('records'),
        'top15_excl_small_sample': t[~t.small_sample].nlargest(15, 'avg_price')[cols].to_dict('records'),
        'bottom15_excl_small_sample': t[~t.small_sample].nsmallest(15, 'avg_price')[cols].to_dict('records')}
    c = county_df[county_df.type == typ].sort_values('avg_price', ascending=False)
    stats['county_2025'][typ] = c.to_dict('records')

stats['limitations'] = [
 '平均房價為業者填報之客房收入/客房住用數（每售出房晚均價），非牌價、非訂房平台報價。',
 '填報率多數月份接近100%，但2019民宿約90%、部分縣市/鄉鎮未報；未填報者不計入。',
 '鄉鎮表無家數與房間數欄位（properties/rooms 留空）；規模以客房住用數（房晚）與民宿登記經營者數呈現，小樣本鄉鎮均價易被單一業者左右，已標註 small_sample（住用房晚<1000）。',
 '民宿鄉鎮表縣市小計列誤標「全臺合計」，已排除；旅館2022-2025新格式無住宿人次與總出租客房數，後者以住用數/住用率推算。',
 '2020-2022疫情期住用率與價格受邊境管制與防疫旅館影響，與正常年分開呈現。',
 '2026為部分年度（旅館1-9月、民宿1-6月），年均不可與全年直接比較。',
]
with open(os.path.join(BASE, 'stats.json'), 'w', encoding='utf-8') as fh:
    json.dump(stats, fh, ensure_ascii=False, indent=1, default=str)
print(monthly_df.groupby('type').size().to_dict(), len(town_df), len(county_df))
print(json.dumps({k: stats['seasonality'][k] for k in stats['seasonality']}, ensure_ascii=False)[:1500])
