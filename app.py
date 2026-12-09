import streamlit as st
import pandas as pd
from collections import defaultdict
import random

st.set_page_config(page_title="物流オペレーション試作", layout="wide")
st.title("宅配ネットワーク・オペレーション試作")
st.caption("一般的な宅配モデルの合成データです。佐川急便の実運用・実システムではありません。")
st.markdown("**集荷 → 発営業所 → 中継センター → 着営業所 → 配達**")
with st.sidebar:
    st.header("シナリオ設定")
    volume=st.slider("荷物数", 20, 1000, 300, 20)
    origin_capacity=st.slider("発営業所の仕分け能力（個/時）", 20, 500, 200, 20)
    hub_capacity=st.slider("中継センターの仕分け能力（個/時）", 20, 500, 120, 20)
    destination_capacity=st.slider("着営業所の仕分け能力（個/時）", 20, 500, 180, 20)
    truck_capacity=st.slider("幹線便の積載上限（個/便）", 20, 500, 200, 20)
    truck_count=st.slider("幹線便数", 1, 10, 2)
    disruption=st.checkbox("中継センターの設備障害（処理能力50%減）")
    seed=st.number_input("乱数シード", value=42, min_value=0, max_value=99999)
    run=st.button("シミュレーション実行", type="primary")

if run or 'result' not in st.session_state:
    rng=random.Random(seed)
    destinations=['東京東','東京西','神奈川','埼玉','千葉']
    parcels=[{'荷物ID':f'P{i:05d}','配送先':rng.choice(destinations),'状態':'集荷済'} for i in range(1,volume+1)]
    steps=[('発営業所',origin_capacity),('中継センター',hub_capacity//2 if disruption else hub_capacity),('着営業所',destination_capacity)]
    records=[]
    backlog=0
    for stage,cap in steps:
        incoming=volume
        processed=min(incoming,cap)
        records.append({'工程':stage,'流入個数':incoming,'処理能力（個/時）':cap,'1時間内処理数':processed,'未処理数':incoming-processed,'全件処理時間（時）':round(incoming/cap,2)})
    trucks_needed=(volume+truck_capacity-1)//truck_capacity
    transport_limit=truck_capacity*truck_count
    transported=min(volume,transport_limit)
    status={'荷物数':volume,'幹線便必要数':trucks_needed,'幹線便設定数':truck_count,'幹線輸送可能数':transported,'幹線積み残し':volume-transported}
    for i,p in enumerate(parcels):
        if i >= origin_capacity: p['状態']='発営業所で滞留'
        elif i >= (hub_capacity//2 if disruption else hub_capacity): p['状態']='中継センターで滞留'
        elif i >= transport_limit: p['状態']='幹線輸送待ち'
        elif i >= destination_capacity: p['状態']='着営業所で滞留'
        else: p['状態']='配達工程へ'
    st.session_state['result']=(pd.DataFrame(records),pd.DataFrame(parcels),status)

stage_df,parcel_df,status=st.session_state['result']
a,b,c,d=st.columns(4)
a.metric('荷物数',status['荷物数'])
b.metric('必要幹線便数',status['幹線便必要数'])
c.metric('設定幹線便数',status['幹線便設定数'])
d.metric('幹線積み残し',status['幹線積み残し'])
st.subheader('工程別の処理能力・滞留（各工程に同時に全荷物が到着した場合の独立評価）')
st.dataframe(stage_df,use_container_width=True,hide_index=True)
st.bar_chart(stage_df.set_index('工程')[['1時間内処理数','未処理数']])
st.subheader('荷物追跡イベントの簡易ビュー')
st.dataframe(parcel_df.head(100),use_container_width=True,hide_index=True)
st.download_button('荷物状態CSVを保存',parcel_df.to_csv(index=False).encode('utf-8-sig'),'parcel_status.csv','text/csv')
st.info('注意：工程ごとの滞留は独立評価です。荷物状態は優先順位に基づく簡易分類であり、時刻・搬送・輸送を逐次再現する離散イベントシミュレーションではありません。')
